"""WebUI endpoints for Computer Use status, mode toggle, and emergency stop."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from astrbot.api.star import Context
from astrbot.api.web import json_response, request
from astrbot.core.workspace import API_KEY_USERNAME_PREFIX

from .approval import ApprovalManager
from .audit import AuditLogger
from .driver.base import DesktopDriver, DriverError
from .policy import PolicyEngine


def _unauthorized_error() -> str | None:
    username = str(request.username or "")
    if not username:
        return "unauthorized"
    if username.startswith(API_KEY_USERNAME_PREFIX):
        return "api_key_not_allowed"
    return None


def register_routes(
    context: Context,
    *,
    policy: PolicyEngine,
    approval: ApprovalManager,
    audit: AuditLogger,
    driver: DesktopDriver,
    config_getter: Callable[[], dict[str, Any]] | None = None,
    mode_setter: Callable[[str], str] | None = None,
) -> None:
    """Register status, mode toggle, and emergency-stop Web API endpoints."""

    async def handle_status() -> Any:
        if err := _unauthorized_error():
            return json_response({"status": "error", "message": err}, status_code=403)
        if config_getter is not None:
            policy.update_config(config_getter())
        try:
            driver_health = await driver.health_check()
        except (DriverError, OSError, RuntimeError, ValueError) as exc:
            driver_health = {"installed": True, "overall": "error", "error": str(exc)}
        return json_response(
            {
                "status": "ok",
                "policy": policy.status_snapshot(),
                "pending_approvals": approval.pending_count,
                "driver": driver_health,
                "recent_audit": audit.recent(20),
            }
        )

    async def handle_mode() -> Any:
        if err := _unauthorized_error():
            return json_response({"status": "error", "message": err}, status_code=403)
        body = await request.json(default={}) or {}
        if not isinstance(body, dict):
            return json_response(
                {"status": "error", "message": "invalid_request"}, status_code=400
            )
        mode = body.get("mode")
        if not isinstance(mode, str):
            return json_response(
                {"status": "error", "message": "invalid_mode"}, status_code=400
            )
        try:
            resolved = (
                mode_setter(mode)
                if mode_setter is not None
                else policy.set_permission_mode(mode)
            )
        except ValueError:
            return json_response(
                {"status": "error", "message": "invalid_mode"}, status_code=400
            )
        audit.record(
            phase="mode_change",
            umo="webui",
            actor=str(request.username),
            tool="web_api.mode",
            app="System",
            decision=resolved,
            ok=True,
        )
        return json_response(
            {
                "status": "ok",
                "permission_mode": resolved,
                "policy": policy.status_snapshot(),
            }
        )

    async def handle_stop() -> Any:
        if err := _unauthorized_error():
            return json_response({"status": "error", "message": err}, status_code=403)
        cleared_sessions = policy.clear_all()
        cancelled = approval.cancel_all()
        await driver.close()
        audit.record(
            phase="stop",
            umo="webui",
            actor=str(request.username),
            tool="web_api.stop",
            app="System",
            decision="emergency_stop",
            ok=True,
        )
        return json_response(
            {
                "status": "ok",
                "cleared_sessions": cleared_sessions,
                "cancelled_approvals": cancelled,
            }
        )

    context.register_web_api(
        "/astrbot_plugin_computer_use/status",
        handle_status,
        ["GET"],
        "Computer Use status and audit trail",
    )
    context.register_web_api(
        "/astrbot_plugin_computer_use/mode",
        handle_mode,
        ["POST"],
        "Switch Computer Use between approval and full_access mode",
    )
    context.register_web_api(
        "/astrbot_plugin_computer_use/stop",
        handle_stop,
        ["POST"],
        "Emergency stop for all Computer Use sessions and cua-driver",
    )
