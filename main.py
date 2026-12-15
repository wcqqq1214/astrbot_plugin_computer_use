"""AstrBot entry point for the local desktop Computer Use plugin."""

from __future__ import annotations

from copy import copy
from datetime import datetime
from pathlib import Path
from typing import Any

from astrbot.api import AstrBotConfig, logger
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.interactive_ui import ViewResult
from astrbot.api.provider import ProviderRequest
from astrbot.api.star import Context, Star, register
from astrbot.core.utils.astrbot_path import get_astrbot_plugin_data_path

from .src.approval import ApprovalManager
from .src.audit import AuditLogger
from .src.driver.base import DriverError
from .src.driver.cua_driver import CuaDriver
from .src.messages import resolve_language, t, use_language
from .src.model_profile import resolve_profile
from .src.policy import PolicyEngine
from .src.tools import (
    COMPUTER_USE_TOOL_NAMES,
    CuClickTool,
    CuListWindowsTool,
    CuObserveTool,
    CuScrollDragTool,
    CuTypeTool,
    CuWindowActionTool,
    DesktopToolState,
)
from .src.web_api import register_routes

__all__ = ["ComputerUsePlugin"]


@register(
    "astrbot_plugin_computer_use",
    "wcqqq1214",
    "通过 cua-driver 在 WebChat 中安全操控本机桌面。",
    "0.1.0",
)
class ComputerUsePlugin(Star):
    """Bridge local desktop Computer Use via cua-driver with per-app WebChat approval."""

    def __init__(
        self,
        context: Context,
        config: AstrBotConfig | None = None,
    ) -> None:
        super().__init__(context)
        self.config = config if config is not None else AstrBotConfig()
        self.policy = PolicyEngine(dict(self.config))
        self.approval = ApprovalManager()
        data_dir = Path(get_astrbot_plugin_data_path()) / "astrbot_plugin_computer_use"
        self.audit = AuditLogger(data_dir / "audit.jsonl")
        self.driver = CuaDriver(
            command_getter=lambda: (
                str(self.config.get("cua_driver_command") or "").strip() or None
            )
        )
        self.tool_state = DesktopToolState(
            policy=self.policy,
            approval=self.approval,
            audit=self.audit,
            driver=self.driver,
            module_name=self.__class__.__module__,
            config_getter=lambda: dict(self.config),
            context_getter=lambda: self.context,
        )
        self._tools = [
            CuListWindowsTool(state=self.tool_state),
            CuObserveTool(state=self.tool_state),
            CuClickTool(state=self.tool_state),
            CuTypeTool(state=self.tool_state),
            CuScrollDragTool(state=self.tool_state),
            CuWindowActionTool(state=self.tool_state),
        ]
        self.context.add_llm_tools(*self._tools)
        register_routes(
            self.context,
            policy=self.policy,
            approval=self.approval,
            audit=self.audit,
            driver=self.driver,
        )

    async def _reply_lang(self, event: AstrMessageEvent) -> str:
        return await resolve_language(
            self.context,
            getattr(event, "unified_msg_origin", None),
            str(self.config.get("chat_language", "auto")),
        )

    def _sync_policy(self) -> None:
        self.policy.update_config(dict(self.config))

    def _is_turn_eligible(self, event: AstrMessageEvent) -> bool:
        self._sync_policy()
        return self.policy.check_gate(
            platform_name=event.get_platform_name(),
            is_admin=getattr(event, "role", "member") == "admin",
            umo=event.unified_msg_origin,
        ).allowed

    @filter.on_llm_request()
    async def filter_tools_and_inject_prompt(
        self, event: AstrMessageEvent, request: ProviderRequest
    ) -> None:
        """Strip Computer Use tools outside active WebChat admin leases and inject guidance."""
        eligible = self._is_turn_eligible(event)
        if not eligible:
            if request.func_tool:
                request.func_tool = copy(request.func_tool)
                for tool_name in COMPUTER_USE_TOOL_NAMES:
                    request.func_tool.remove_tool(tool_name)
            return

        profile, coord_mode = resolve_profile(
            str(self.config.get("model_profile", "deepseek")),
            str(self.config.get("coordinate_mode", "auto")),
        )
        lease = self.policy.get_active_lease(event.unified_msg_origin)
        trusted = sorted(lease.trusted_apps) if lease else []
        blocked = sorted(self.policy.blocked_apps())
        request.system_prompt = (
            (request.system_prompt or "")
            + "\n<local_computer_use>\n"
            + profile.system_instructions
            + f"\nActive coordinate mode: `{coord_mode}`.\n"
            + f"Session trusted apps: {', '.join(trusted) if trusted else '(none yet; approval card will prompt on first access)'}.\n"
            + f"Blocked apps: {', '.join(blocked) if blocked else '(none)'}.\n"
            + "</local_computer_use>\n"
        )

    @filter.ui_action()
    async def handle_approval_action(self, event: AstrMessageEvent) -> Any:
        """Handle clicks from the WebChat ``approval_card`` InteractiveView."""
        interaction = event.get_ui_interaction()
        if interaction is None:
            return
        if (
            event.get_platform_name() != "webchat"
            or getattr(event, "role", "member") != "admin"
        ):
            event.set_extra(
                "ui_action_error",
                {
                    "code": "FORBIDDEN",
                    "message": "Only WebChat administrators can approve.",
                },
            )
            return

        payload_data = interaction.data if isinstance(interaction.data, dict) else {}
        view_data = (
            interaction.view.data if isinstance(interaction.view.data, dict) else {}
        )
        approval_id = str(
            payload_data.get("approval_id") or view_data.get("approval_id") or ""
        )
        ok, updated_data = self.approval.resolve(
            approval_id=approval_id,
            action_id=interaction.action_id,
            umo=event.unified_msg_origin,
            actor=str(event.get_sender_id() or "admin"),
            existing_data=view_data,
        )
        if not ok and updated_data.get("status") != "expired":
            event.set_extra(
                "ui_action_error",
                {
                    "code": "APPROVAL_EXPIRED",
                    "message": "Approval request is no longer active.",
                },
            )
            return
        yield ViewResult(data=updated_data)

    @filter.command_group("cu")
    def cu_group(self) -> None:
        """Local desktop Computer Use commands."""

    @cu_group.command("on")
    async def cu_on(self, event: AstrMessageEvent, minutes: str = "") -> Any:
        """Enable a time-bounded desktop lease for the current WebChat session."""
        self._sync_policy()
        lang = await self._reply_lang(event)
        with use_language(lang):
            if not self.policy.enabled:
                yield event.plain_result(t("plugin_disabled"))
                return
            if event.get_platform_name() != "webchat":
                yield event.plain_result(t("only_webchat"))
                return
            if getattr(event, "role", "member") != "admin":
                yield event.plain_result(t("admin_only"))
                return

            parsed_minutes: int | None = None
            if minutes.strip():
                try:
                    parsed_minutes = int(minutes.strip())
                except ValueError:
                    yield event.plain_result(t("bad_minutes"))
                    return
                if parsed_minutes < 1 or parsed_minutes > 240:
                    yield event.plain_result(t("bad_minutes"))
                    return

            lease = self.policy.grant_lease(
                event.unified_msg_origin,
                minutes=parsed_minutes,
                actor=str(event.get_sender_id() or "admin"),
            )
            effective_min = parsed_minutes or self.policy.default_lease_minutes
            expires_at = datetime.fromtimestamp(lease.expires_at).strftime("%H:%M:%S")
            profile, coord_mode = resolve_profile(
                str(self.config.get("model_profile", "deepseek")),
                str(self.config.get("coordinate_mode", "auto")),
            )
            msg = t(
                "lease_enabled",
                minutes=effective_min,
                expires_at=expires_at,
                profile=profile.name,
                coord_mode=coord_mode,
            )
            try:
                health = await self.driver.health_check()
                if not health.get("installed"):
                    msg += "\n\n" + t("driver_missing")
                elif not (
                    health.get("accessibility") and health.get("screen_recording")
                ):
                    detail = (
                        f"accessibility={health.get('accessibility')}, "
                        f"screen_recording={health.get('screen_recording')}"
                    )
                    msg += "\n\n" + t("permissions_missing", detail=detail)
            except (DriverError, OSError, RuntimeError, ValueError) as exc:
                msg += f"\n\nDriver warning: {exc}"
            yield event.plain_result(msg)

    @cu_group.command("off")
    async def cu_off(self, event: AstrMessageEvent) -> Any:
        """Disable the current session's desktop lease."""
        lang = await self._reply_lang(event)
        with use_language(lang):
            if (
                event.get_platform_name() != "webchat"
                or getattr(event, "role", "member") != "admin"
            ):
                yield event.plain_result(t("admin_only"))
                return
            self.policy.revoke_lease(event.unified_msg_origin)
            cancelled = self.approval.cancel_umo(event.unified_msg_origin)
            yield event.plain_result(t("lease_disabled", cancelled=cancelled))

    @cu_group.command("stop")
    async def cu_stop(self, event: AstrMessageEvent) -> Any:
        """Emergency stop: revoke all leases, cancel approvals, and stop cua-driver."""
        lang = await self._reply_lang(event)
        with use_language(lang):
            if (
                event.get_platform_name() != "webchat"
                or getattr(event, "role", "member") != "admin"
            ):
                yield event.plain_result(t("admin_only"))
                return
            leases = self.policy.revoke_all()
            cancelled = self.approval.cancel_all()
            await self.driver.close()
            yield event.plain_result(
                t("lease_revoked_all", leases=leases, cancelled=cancelled)
            )

    @cu_group.command("trust")
    async def cu_trust(self, event: AstrMessageEvent, app_name: str = "") -> Any:
        """Trust an app for the current active session lease."""
        lang = await self._reply_lang(event)
        with use_language(lang):
            if (
                event.get_platform_name() != "webchat"
                or getattr(event, "role", "member") != "admin"
            ):
                yield event.plain_result(t("admin_only"))
                return
            if not app_name.strip():
                yield event.plain_result(t("app_name_required"))
                return
            if self.policy.get_active_lease(event.unified_msg_origin) is None:
                yield event.plain_result(t("lease_inactive"))
                return
            if not self.policy.trust_app(event.unified_msg_origin, app_name):
                yield event.plain_result(t("blocked_app", app=app_name.strip()))
                return
            yield event.plain_result(t("trusted_added", app=app_name.strip()))

    @cu_group.command("untrust")
    async def cu_untrust(self, event: AstrMessageEvent, app_name: str = "") -> Any:
        """Remove an app from the current session's trusted list."""
        lang = await self._reply_lang(event)
        with use_language(lang):
            if (
                event.get_platform_name() != "webchat"
                or getattr(event, "role", "member") != "admin"
            ):
                yield event.plain_result(t("admin_only"))
                return
            if not app_name.strip():
                yield event.plain_result(t("app_name_required"))
                return
            if self.policy.untrust_app(event.unified_msg_origin, app_name):
                yield event.plain_result(t("trusted_removed", app=app_name.strip()))
            else:
                yield event.plain_result(t("trusted_missing", app=app_name.strip()))

    @cu_group.command("status")
    async def cu_status(self, event: AstrMessageEvent) -> Any:
        """Show policy, session lease, trusted apps, and cua-driver health."""
        self._sync_policy()
        lang = await self._reply_lang(event)
        with use_language(lang):
            if (
                event.get_platform_name() != "webchat"
                or getattr(event, "role", "member") != "admin"
            ):
                yield event.plain_result(t("admin_only"))
                return
            snap = self.policy.status_snapshot(event.unified_msg_origin)
            try:
                health = await self.driver.health_check()
            except (DriverError, OSError, RuntimeError, ValueError) as exc:
                health = {"installed": True, "overall": "error", "error": str(exc)}
            lease_info = snap["active_lease"]
            lines = [
                f"## {t('status_header')}",
                f"- enabled: `{snap['enabled']}`",
                f"- active_lease: `{lease_info}`",
                f"- driver_installed: `{health.get('installed')}` (overall=`{health.get('overall')}`)",
                f"- permissions: accessibility=`{health.get('accessibility')}`, screen_recording=`{health.get('screen_recording')}`",
                f"- model_profile: `{self.config.get('model_profile', 'deepseek')}` / coordinate_mode=`{self.config.get('coordinate_mode', 'auto')}`",
                f"- blocked_apps: {', '.join(snap['blocked_apps']) or '(none)'}",
                "",
                t("usage_hint"),
            ]
            yield event.plain_result("\n".join(lines))

    async def terminate(self) -> None:
        """Clean up approvals, driver subprocess, and registered tools on unload."""
        self.approval.cancel_all()
        self.policy.revoke_all()
        await self.driver.close()
        for tool_name in COMPUTER_USE_TOOL_NAMES:
            try:
                self.context.unregister_llm_tool(tool_name)
            except (KeyError, AttributeError, RuntimeError) as exc:
                logger.debug("Skipping tool unregister for %s: %s", tool_name, exc)
