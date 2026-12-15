"""WebUI endpoints for Computer Use status and emergency stop."""

from __future__ import annotations

from typing import Any

from astrbot.api.star import Context
from astrbot.api.web import json_response, request

from .approval import ApprovalManager
from .audit import AuditLogger
from .driver.base import DesktopDriver, DriverError
from .policy import PolicyEngine


def register_routes(
    context: Context,
    *,
    policy: PolicyEngine,
    approval: ApprovalManager,
    audit: AuditLogger,
    driver: DesktopDriver,
) -> None:
    """Register status and emergency-stop Web API endpoints."""

    async def handle_status() -> Any:
        if not request.username:
            return json_response(
                {"status": "error", "message": "unauthorized"}, status_code=403
            )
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

    async def handle_stop() -> Any:
        if not request.username:
            return json_response(
                {"status": "error", "message": "unauthorized"}, status_code=403
            )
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
        "/astrbot_plugin_computer_use/stop",
        handle_stop,
        ["POST"],
        "Emergency stop for all Computer Use sessions and cua-driver",
    )
