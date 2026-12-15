"""Unit tests for PolicyEngine and AuditLogger."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from src.audit import AuditLogger
from src.policy import PolicyEngine


class FakeClock:
    def __init__(self, now: float = 1000.0) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


class PolicyEngineTest(unittest.TestCase):
    def test_gate_requires_enabled_webchat_admin_and_lease(self) -> None:
        clock = FakeClock()
        engine = PolicyEngine({"enabled": False}, clock=clock)
        self.assertEqual(
            engine.check_gate(
                platform_name="webchat", is_admin=True, umo="u1"
            ).reason_key,
            "plugin_disabled",
        )

        engine.update_config({"enabled": True})
        self.assertEqual(
            engine.check_gate(
                platform_name="aiocqhttp", is_admin=True, umo="u1"
            ).reason_key,
            "only_webchat",
        )
        self.assertEqual(
            engine.check_gate(
                platform_name="webchat", is_admin=False, umo="u1"
            ).reason_key,
            "admin_only",
        )
        self.assertEqual(
            engine.check_gate(
                platform_name="webchat", is_admin=True, umo="u1"
            ).reason_key,
            "lease_inactive",
        )

        engine.grant_lease("u1", minutes=10, actor="astrbot")
        self.assertTrue(
            engine.check_gate(platform_name="webchat", is_admin=True, umo="u1").allowed
        )

        clock.advance(601)
        self.assertEqual(
            engine.check_gate(
                platform_name="webchat", is_admin=True, umo="u1"
            ).reason_key,
            "lease_inactive",
        )

    def test_per_app_consent_and_blocklist(self) -> None:
        clock = FakeClock()
        engine = PolicyEngine(
            {
                "enabled": True,
                "require_app_approval": True,
                "blocked_apps": ["1Password", "System Settings"],
                "preapproved_apps": ["Calculator"],
            },
            clock=clock,
        )
        engine.grant_lease("u1", minutes=5, actor="astrbot")

        self.assertEqual(engine.check_app("u1", "1Password.app"), "deny_blocked")
        self.assertEqual(engine.check_app("u1", "System Settings"), "deny_blocked")
        self.assertEqual(engine.check_app("u1", "Calculator"), "allow")
        self.assertEqual(engine.check_app("u1", "Notes"), "need_approval")
        self.assertEqual(
            engine.check_app("u1", "Notes", is_desktop_wide=True),
            "need_approval",
        )

        self.assertFalse(engine.trust_app("u1", "1Password"))
        self.assertTrue(engine.trust_app("u1", "Notes.app"))
        self.assertEqual(engine.check_app("u1", "Notes"), "allow")
        self.assertTrue(engine.untrust_app("u1", "Notes"))
        self.assertEqual(engine.check_app("u1", "Notes"), "need_approval")

        self.assertEqual(engine.revoke_all(), 1)
        self.assertIsNone(engine.get_active_lease("u1"))

    def test_audit_logger_redacts_text_and_ignores_images(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "audit.jsonl"
            audit = AuditLogger(log_path)
            audit.record(
                phase="submit",
                umo="webchat:FriendMessage:webchat!astrbot!s1",
                actor="astrbot",
                tool="cu_type",
                app="Notes",
                args_summary={"text": "super secret", "base64": "AAAA"},
                ok=True,
            )
            entries = audit.recent(10)
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0]["args"], {"text": "<12 chars>"})
