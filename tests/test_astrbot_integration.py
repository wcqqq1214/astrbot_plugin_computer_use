"""Integration tests running against the real AstrBot codebase."""

from __future__ import annotations

import asyncio
import base64
import io
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import yaml
from PIL import Image

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT.parent) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT.parent))

from astrbot.api import AstrBotConfig
from astrbot.api.interactive_ui import ViewSpec
from astrbot.api.star import Context
from astrbot.core.agent.run_context import ContextWrapper
from astrbot.core.agent.tool import ToolSet
from astrbot.core.astr_agent_runtime.context import AstrAgentContext
from astrbot.core.message.components import UIInteraction, ViewContext
from astrbot.core.platform.astr_message_event import AstrMessageEvent
from astrbot.core.platform.astrbot_message import AstrBotMessage, MessageMember
from astrbot.core.platform.message_type import MessageType
from astrbot.core.platform.platform_metadata import PlatformMetadata
from astrbot.core.provider import Provider
from astrbot.core.provider.entities import ProviderRequest
from astrbot.core.provider.func_tool_manager import FunctionToolManager
from astrbot_plugin_computer_use.main import ComputerUsePlugin
from astrbot_plugin_computer_use.src.tools import COMPUTER_USE_TOOL_NAMES


class _StubDriver:
    def __init__(self) -> None:
        self.clicks: list[dict] = []
        self.snapshot_id = 0
        self.stopped = False

    async def start(self) -> None:
        return None

    async def stop(self) -> None:
        self.stopped = True

    async def health_check(self) -> dict:
        return {
            "installed": True,
            "overall": "ok",
            "accessibility": True,
            "screen_recording": True,
        }

    async def list_windows(self, **kwargs) -> dict:
        _ = kwargs
        return {
            "ok": True,
            "structured": {
                "windows": [
                    {
                        "app_name": "Notes",
                        "pid": 123,
                        "window_id": 456,
                        "title": "Notes",
                        "bounds": {"x": 0, "y": 0, "width": 800, "height": 600},
                        "is_on_screen": True,
                        "z_index": 1,
                    },
                    {"app_name": "Finder", "pid": 999, "window_id": 888},
                    {"app_name": "Passwords", "pid": 321, "window_id": 654},
                ]
            },
        }

    async def observe(self, **kwargs) -> dict:
        _ = kwargs
        self.snapshot_id += 1
        buf = io.BytesIO()
        Image.new("RGB", (800, 600), color=(30, 60, 90)).save(buf, format="PNG")
        return {
            "ok": True,
            "text": "[1] Button 'Save'",
            "images": [
                {
                    "base64": base64.b64encode(buf.getvalue()).decode("ascii"),
                    "mime_type": "image/png",
                }
            ],
            "structured": {
                "app_name": "Notes",
                "pid": 123,
                "window_id": 456,
                "snapshot_id": f"s{self.snapshot_id:08d}",
                "invalidated_snapshot_ids": [f"s{self.snapshot_id - 1:08d}"]
                if self.snapshot_id > 1
                else [],
                "capture_id": "cap_1",
                "tree_markdown": "[1] Button 'Save'",
            },
        }

    async def click(self, **kwargs) -> dict:
        self.clicks.append(kwargs)
        return {"ok": True, "structured": {"clicked": True}}

    async def type_text(self, **kwargs) -> dict:
        _ = kwargs
        return {"ok": True, "structured": {"typed": True}}

    async def press_key(self, **kwargs) -> dict:
        _ = kwargs
        return {"ok": True, "structured": {"pressed": True}}

    async def scroll(self, **kwargs) -> dict:
        _ = kwargs
        return {"ok": True, "structured": {"scrolled": True}}

    async def drag(self, **kwargs) -> dict:
        _ = kwargs
        return {"ok": True, "structured": {"dragged": True}}

    async def launch_app(self, **kwargs) -> dict:
        _ = kwargs
        return {"ok": True, "structured": {"pid": 123}}


class _DummyContext(Context):
    def __init__(self, tmp_dir: Path) -> None:
        self._tool_mgr = FunctionToolManager()
        self._web_apis: list[tuple] = []
        self._config = {"language": "zh-CN"}
        self._tmp_dir = tmp_dir
        self.provider_manager = SimpleNamespace(llm_tools=self._tool_mgr, inst_map={})
        self.current_provider = None

    async def get_using_provider_async(self, umo):
        return self.current_provider

    def add_llm_tools(self, *tools) -> None:
        for tool in tools:
            self._tool_mgr.func_list.append(tool)

    def unregister_llm_tool(self, name: str) -> None:
        self._tool_mgr.remove_func(name)

    def register_web_api(self, route, handler, methods, desc) -> None:
        self._web_apis.append((route, handler, methods, desc))

    def get_config(self, umo: str | None = None) -> dict:
        _ = umo
        return self._config


class _DummyEvent(AstrMessageEvent):
    def __init__(
        self,
        *,
        platform_name: str = "webchat",
        role: str = "admin",
        sender_id: str = "astrbot",
        session_id: str = "webchat!astrbot!sess1",
    ) -> None:
        abm = AstrBotMessage()
        abm.sender = MessageMember(sender_id, sender_id)
        abm.type = MessageType.FRIEND_MESSAGE
        abm.message = []
        abm.message_id = "msg1"
        abm.self_id = platform_name
        abm.session_id = session_id
        meta = PlatformMetadata(
            name=platform_name,
            description=platform_name,
            id=platform_name,
            support_ui_interaction=(platform_name == "webchat"),
        )
        super().__init__(
            message_str="",
            message_obj=abm,
            platform_meta=meta,
            session_id=session_id,
        )
        self.role = role
        self.sent: list = []

    async def send(self, message) -> None:
        self.sent.append(message)


class AstrBotIntegrationTest(unittest.IsolatedAsyncioTestCase):
    def test_metadata_view_specs_are_valid(self) -> None:
        raw = yaml.safe_load(
            (PLUGIN_ROOT / "metadata.yaml").read_text(encoding="utf-8")
        )
        self.assertEqual(raw["name"], "astrbot_plugin_computer_use")
        specs = [ViewSpec.model_validate(item) for item in raw["views"]]
        by_name = {spec.name: spec for spec in specs}
        self.assertEqual(by_name["control"].target, "plugin_page")
        self.assertEqual(by_name["approval_card"].target, "chat_message")
        self.assertEqual(by_name["error_card"].target, "chat_message")
        self.assertEqual(
            by_name["approval_card"].actions,
            ["approve_once", "approve_app", "confirm_full_access", "deny"],
        )
        for spec in specs:
            self.assertTrue((PLUGIN_ROOT / spec.entry).is_file())

    async def test_approval_and_full_access_mode_switching(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _DummyContext(Path(tmp))
            schema = json.loads(
                (PLUGIN_ROOT / "_conf_schema.json").read_text(encoding="utf-8")
            )
            cfg = AstrBotConfig(
                config_path=str(Path(tmp) / "plugin_config.json"),
                schema=schema,
            )
            cfg.update(
                {
                    "enabled": True,
                    "permission_mode": "approval",
                    "approval_timeout_seconds": 10,
                    "send_screenshot_to_chat": False,
                    "model_profile": "deepseek",
                    "coordinate_mode": "auto",
                }
            )
            plugin = ComputerUsePlugin(ctx, cfg)
            stub_driver = _StubDriver()
            plugin.tool_state.driver = stub_driver  # type: ignore[assignment]

            emitted_cards: list[tuple[str, object]] = []

            async def fake_emit(event, module_name, view_result):
                _ = event
                emitted_cards.append((module_name, view_result))

            plugin.approval._emit_view_fn = fake_emit

            async def approve_latest_card(action_id: str, expected_status: str) -> None:
                card = emitted_cards[-1][1]
                ui_event = _DummyEvent(platform_name="webchat", role="admin")
                ui_event.message_obj.message = [
                    UIInteraction(
                        action_id=action_id,
                        interaction_id=f"int_{len(emitted_cards)}",
                        view=ViewContext(
                            id="view_1",
                            name="approval_card",
                            version=1,
                            revision=1,
                            data=card.data,  # type: ignore[attr-defined]
                        ),
                    )
                ]
                updates = []
                async for res in plugin.handle_approval_action(ui_event):
                    updates.append(res)
                self.assertEqual(len(updates), 1)
                self.assertEqual(updates[0].data["status"], expected_status)

            try:
                # 1. All 7 tools and 4 Web API routes registered
                registered = {t.name for t in ctx._tool_mgr.func_list}
                self.assertEqual(registered, set(COMPUTER_USE_TOOL_NAMES))
                routes = {r[0] for r in ctx._web_apis}
                self.assertEqual(
                    routes,
                    {
                        "/astrbot_plugin_computer_use/status",
                        "/astrbot_plugin_computer_use/mode",
                        "/astrbot_plugin_computer_use/stop",
                        "/astrbot_plugin_computer_use/resume",
                    },
                )

                # 2. Non-webchat strips all tools; WebChat member keeps cu_control with setup hint
                toolset = ToolSet()
                for t in ctx._tool_mgr.func_list:
                    toolset.add_tool(t)

                qq_req = ProviderRequest(prompt="hi", func_tool=toolset)
                await plugin.filter_tools_and_inject_prompt(
                    _DummyEvent(platform_name="aiocqhttp"), qq_req
                )
                self.assertTrue(qq_req.func_tool.empty())

                member_req = ProviderRequest(prompt="hi", func_tool=toolset)
                await plugin.filter_tools_and_inject_prompt(
                    _DummyEvent(platform_name="webchat", role="member"), member_req
                )
                self.assertEqual(
                    [t.name for t in member_req.func_tool.func_list],
                    ["cu_control"],
                )
                self.assertIn(
                    "<local_computer_use_unavailable>", member_req.system_prompt
                )

                # 3. WebChat admin gets tools & prompt immediately without any slash command
                web_event = _DummyEvent(platform_name="webchat", role="admin")
                web_req = ProviderRequest(prompt="open notes", func_tool=toolset)
                await plugin.filter_tools_and_inject_prompt(web_event, web_req)
                self.assertIn("<local_computer_use>", web_req.system_prompt)
                self.assertIn("Permission mode: `approval`.", web_req.system_prompt)
                self.assertFalse(web_req.func_tool.empty())

                # 4. Approval Mode: cu_click on untrusted Notes prompts card -> approve_app
                click_tool = next(t for t in plugin._tools if t.name == "cu_click")
                run_ctx = ContextWrapper(
                    context=AstrAgentContext(context=ctx, event=web_event)
                )
                click_task = asyncio.create_task(
                    click_tool.call(
                        run_ctx,
                        pid=123,
                        window_id=456,
                        app_name="Notes",
                        x=100,
                        y=200,
                        modifiers=["cmd"],
                    )
                )
                await asyncio.sleep(0)
                self.assertEqual(len(emitted_cards), 1)
                card_data = emitted_cards[-1][1].data
                self.assertGreater(card_data["expires_at_ms"], time.time() * 1000)
                summary = json.loads(card_data["args_summary"])
                self.assertEqual(summary["modifiers"], ["cmd"])
                await approve_latest_card("approve_app", "approved_app")

                click_result = await click_task
                self.assertIn('"ok": true', str(click_result))
                self.assertEqual(len(stub_driver.clicks), 1)

                # 5. Observe + element_token click reuse trusted Notes without prompting
                observe_tool = next(t for t in plugin._tools if t.name == "cu_observe")
                obs_result = await observe_tool.call(run_ctx, pid=123, window_id=456)
                self.assertEqual(len(emitted_cards), 1)
                self.assertEqual(len(obs_result.content), 2)
                mismatch = await click_tool.call(
                    run_ctx, element_token="s00000001:1", pid=999, window_id=888
                )
                self.assertTrue(mismatch.startswith("error:"))
                token_click_result = await click_tool.call(
                    run_ctx, element_token="s00000001:1"
                )
                self.assertIn('"ok": true', str(token_click_result))
                self.assertEqual(len(emitted_cards), 1)

                await observe_tool.call(run_ctx, pid=123, window_id=456, since="latest")
                stale = await click_tool.call(run_ctx, element_token="s00000001:1")
                self.assertTrue(stale.startswith("error:"))

                # 6. Elevating approval -> full_access via cu_control prompts confirmation card
                control_tool = next(t for t in plugin._tools if t.name == "cu_control")
                elevate_task = asyncio.create_task(
                    control_tool.call(run_ctx, action="set_mode", mode="full_access")
                )
                await asyncio.sleep(0)
                self.assertEqual(len(emitted_cards), 2)
                card = emitted_cards[-1][1]
                ok, _ = plugin.approval.resolve(
                    approval_id=card.data["approval_id"], action_id="approve_once"
                )
                self.assertFalse(ok)
                await approve_latest_card(
                    "confirm_full_access", "confirmed_full_access"
                )
                elevate_res = json.loads(str(await elevate_task))
                self.assertEqual(elevate_res["permission_mode"], "full_access")
                self.assertEqual(cfg["permission_mode"], "full_access")

                # 7. In Full Access mode, clicking a brand-new untrusted app (Finder) needs NO card
                finder_click = await click_tool.call(
                    run_ctx, pid=999, window_id=888, app_name="Finder", x=10, y=20
                )
                self.assertIn('"ok": true', str(finder_click))
                self.assertEqual(len(emitted_cards), 2)

                self.assertIsNone(stub_driver.clicks[-1]["capture_id"])
                cfg["coordinate_mode"] = "normalized_1000"
                await plugin.filter_tools_and_inject_prompt(
                    web_event, ProviderRequest()
                )
                unobserved = await click_tool.call(
                    run_ctx, pid=999, window_id=888, x=500, y=500
                )
                self.assertIn("cu_observe", unobserved)
                cfg["coordinate_mode"] = "auto"
                await plugin.filter_tools_and_inject_prompt(
                    web_event, ProviderRequest()
                )
                blocked = await click_tool.call(
                    run_ctx, pid=321, window_id=654, app_name="Notes", x=10, y=20
                )
                self.assertTrue(blocked.startswith("error:"))
                self.assertEqual(len(stub_driver.clicks), 3)

                typing = next(t for t in plugin._tools if t.name == "cu_type")
                result = await typing.call(run_ctx, app_name="Notes", text="example")
                self.assertTrue(result.startswith("error:"))

                for x in (10, 20):
                    await click_tool.call(run_ctx, pid=123, window_id=456, x=x, y=20)
                self.assertEqual(
                    [call["capture_id"] for call in stub_driver.clicks[-2:]],
                    ["cap_1", None],
                )

                # 8. Downshifting full_access -> approval applies immediately without card
                down_res = json.loads(
                    str(
                        await control_tool.call(
                            run_ctx, action="set_mode", mode="approval"
                        )
                    )
                )
                self.assertEqual(down_res["permission_mode"], "approval")
                self.assertEqual(cfg["permission_mode"], "approval")
                self.assertEqual(len(emitted_cards), 2)

                pending = asyncio.create_task(
                    typing.call(run_ctx, pid=999, window_id=888, text="private message")
                )
                await asyncio.sleep(0)
                card = emitted_cards[-1][1]
                self.assertNotIn(
                    "private message", card.data["args_summary"] + card.text
                )
                await approve_latest_card("approve_once", "approved_once")
                self.assertTrue(json.loads(await pending)["ok"])

                # 9. Stop resets session and closes driver
                stop_res = json.loads(
                    str(await control_tool.call(run_ctx, action="stop"))
                )
                self.assertTrue(stop_res["ok"])
                self.assertTrue(stub_driver.stopped)
            finally:
                await plugin.terminate()

    async def test_webchat_model_switch_keeps_gpt_and_deepseek_turns_separate(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _DummyContext(Path(tmp))
            ctx.current_provider = SimpleNamespace(
                provider_config={"type": "OpenAI Subscribe"},
                get_model=lambda: "gpt-5.4-mini",
            )
            ctx.provider_manager.inst_map["work"] = SimpleNamespace(
                provider_config={"type": "openai_chat_completion"},
                get_model=lambda: "deepseek-flash",
            )
            cfg = AstrBotConfig(
                config_path=str(Path(tmp) / "plugin.json"),
                schema=json.loads((PLUGIN_ROOT / "_conf_schema.json").read_text()),
            )
            cfg.update(
                enabled=True,
                permission_mode="full_access",
                send_screenshot_to_chat=False,
            )
            plugin = ComputerUsePlugin(ctx, cfg)
            self.addAsyncCleanup(plugin.terminate)
            driver = _StubDriver()
            plugin.tool_state.driver = driver
            tools = {tool.name: tool for tool in plugin._tools}
            gpt = _DummyEvent()
            other = _DummyEvent()
            other.set_extra("selected_provider", "work")
            await plugin.filter_tools_and_inject_prompt(gpt, ProviderRequest())
            await plugin.filter_tools_and_inject_prompt(other, ProviderRequest())
            for event, expected in ((gpt, "gpt"), (other, "deepseek")):
                run = ContextWrapper(context=AstrAgentContext(context=ctx, event=event))
                status = json.loads(await tools["cu_control"].call(run))
                self.assertEqual(status["model_profile"], expected)
            ctx.provider_manager.inst_map["subscription"] = ctx.current_provider
            ctx.current_provider = ctx.provider_manager.inst_map["work"]
            gpt.set_extra("selected_provider", "subscription")
            cfg["coordinate_mode"] = "normalized_1000"
            ctx._config["provider_settings"] = {
                "image_compress_options": {"max_size": 640}
            }
            req = ProviderRequest(model="gpt-5.4")
            await plugin.filter_tools_and_inject_prompt(gpt, req)
            self.assertIn("normalized_1000", req.system_prompt)
            cfg["coordinate_mode"] = "auto"
            run = ContextWrapper(context=AstrAgentContext(context=ctx, event=gpt))
            status = json.loads(await tools["cu_control"].call(run))
            self.assertEqual(status["model_profile"], "gpt")
            result = await tools["cu_observe"].call(run, pid=123, window_id=456)
            observation = json.loads(result.content[0].text)
            self.assertEqual(observation["coordinate_mode"], "normalized_1000")
            self.assertEqual(observation["image_size"], {"width": 640, "height": 480})
            await tools["cu_click"].call(run, pid=123, window_id=456, x=500, y=500)
            self.assertEqual(
                (driver.clicks[-1]["x"], driver.clicks[-1]["y"]), (400, 300)
            )

    async def test_failed_mode_save_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _DummyContext(Path(tmp))
            cfg = AstrBotConfig(
                config_path=str(Path(tmp) / "plugin.json"),
                schema=json.loads((PLUGIN_ROOT / "_conf_schema.json").read_text()),
            )
            cfg.update(enabled=True, permission_mode="full_access")
            plugin = ComputerUsePlugin(ctx, cfg)
            control = next(t for t in plugin._tools if t.name == "cu_control")
            run = ContextWrapper(
                context=AstrAgentContext(context=ctx, event=_DummyEvent())
            )
            with patch.object(
                AstrBotConfig, "save_config", side_effect=OSError("disk full")
            ):
                result = await control.call(run, action="set_mode", mode="approval")
            self.assertTrue(result.startswith("error:"))
            self.assertFalse(plugin.policy.is_full_access)
            await plugin.terminate()

    async def test_webchat_setup_error_card_emitted_when_prerequisites_missing(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ctx = _DummyContext(Path(tmp))
            schema = json.loads(
                (PLUGIN_ROOT / "_conf_schema.json").read_text(encoding="utf-8")
            )
            cfg = AstrBotConfig(
                config_path=str(Path(tmp) / "plugin_config.json"),
                schema=schema,
            )
            cfg.update({"enabled": False, "permission_mode": "approval"})
            plugin = ComputerUsePlugin(ctx, cfg)
            emitted_cards: list[tuple[str, object]] = []

            async def fake_emit(event, module_name, view_result):
                _ = event
                emitted_cards.append((module_name, view_result))

            plugin.approval._emit_view_fn = fake_emit
            try:
                member_event = _DummyEvent(
                    platform_name="webchat", role="member", sender_id="astrbot"
                )
                run_ctx = ContextWrapper(
                    context=AstrAgentContext(context=ctx, event=member_event)
                )
                control_tool = next(t for t in plugin._tools if t.name == "cu_control")

                status_out = str(await control_tool.call(run_ctx, action="status"))
                self.assertTrue(status_out.startswith("error:"))
                self.assertEqual(len(emitted_cards), 1)
                card = emitted_cards[0][1]
                self.assertEqual(card.name, "error_card")  # type: ignore[attr-defined]
                steps_joined = "\n".join(card.data["steps"])  # type: ignore[attr-defined]
                self.assertIn("astrbot", steps_joined)
                self.assertIn("enabled", steps_joined)

                deny_mode = str(
                    await control_tool.call(
                        run_ctx, action="set_mode", mode="full_access"
                    )
                )
                self.assertTrue(deny_mode.startswith("error:"))
                self.assertEqual(cfg["permission_mode"], "approval")
            finally:
                await plugin.terminate()


class DesktopTurnTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.ctx = _DummyContext(root)
        cfg = AstrBotConfig(
            config_path=str(root / "plugin.json"),
            schema=json.loads((PLUGIN_ROOT / "_conf_schema.json").read_text()),
        )
        cfg.update(
            enabled=True, permission_mode="full_access", send_screenshot_to_chat=False
        )
        self.plugin = ComputerUsePlugin(self.ctx, cfg)
        self.addAsyncCleanup(self.plugin.terminate)
        self.tools = {tool.name: tool for tool in self.plugin._tools}
        self.event = _DummyEvent()
        self.run_ctx = ContextWrapper(
            context=AstrAgentContext(context=self.ctx, event=self.event)
        )

    async def test_interleaved_observations_keep_each_chats_diff_and_click_target(
        self,
    ) -> None:
        other = _DummyEvent(session_id="webchat!astrbot!second")
        second = ContextWrapper(context=AstrAgentContext(context=self.ctx, event=other))
        requests = []

        async def call_tool(name, arguments, **kwargs):
            if name == "list_windows":
                return await _StubDriver().list_windows()
            requests.append(arguments)
            return {"structured": {"snapshot_id": f"s{len(requests)}"}}

        with patch.object(self.plugin.driver, "_call_tool", call_tool):
            for run in (self.run_ctx, second, self.run_ctx):
                await self.tools["cu_observe"].call(
                    run,
                    pid=123,
                    window_id=456,
                    include_screenshot=False,
                    since="latest",
                )
            await self.tools["cu_click"].call(second, element_token="s2:1")
        a, b, diff, click = requests
        self.assertNotEqual(a["session"], b["session"])
        self.assertIsNone(b["since"])
        self.assertEqual(diff["since"], "s1")
        self.assertEqual(click["session"], b["session"])

    async def test_image_fallback_uses_gpt_despite_selected_text_model(self) -> None:
        self.ctx.current_provider = SimpleNamespace(
            provider_config={
                "id": "text",
                "type": "openai_chat_completion",
                "modalities": ["text"],
            }
        )
        vision = Mock(
            spec=Provider,
            provider_config={
                "id": "vision",
                "type": "OpenAI Subscribe",
                "modalities": ["image", "tool_use"],
            },
        )
        vision.get_model.return_value = "gpt-5.4-mini"
        self.ctx.provider_manager.inst_map["vision"] = vision
        self.ctx._config["agent"] = {
            "config": {"model": {"fallback_provider_ids": ["vision"]}}
        }
        self.event.set_extra("selected_model", "deepseek-flash")
        await self.plugin.filter_tools_and_inject_prompt(
            self.event, ProviderRequest(image_urls=["test.png"])
        )
        self.plugin.tool_state.driver = _StubDriver()
        status = json.loads(await self.tools["cu_control"].call(self.run_ctx))
        self.assertEqual(status["model_profile"], "gpt")

    async def test_key_failure_preserves_text_result(self) -> None:
        driver = _StubDriver()
        self.plugin.tool_state.driver = driver
        with patch.object(driver, "press_key", side_effect=RuntimeError("key failed")):
            partial = await self.tools["cu_type"].call(
                self.run_ctx, pid=123, window_id=456, text="example", key="return"
            )
        result = json.loads(partial)
        self.assertFalse(result["ok"])
        self.assertEqual(result["results"], [{"typed": True}])
        self.assertEqual(result["failed_step"], "press_key")
        self.assertIn("key failed", result["error"])
