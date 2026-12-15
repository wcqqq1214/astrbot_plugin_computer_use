"""Security policy, session leases, and per-app consent state."""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal

AppDecision = Literal["allow", "need_approval", "deny_blocked"]

DEFAULT_BLOCKED_APPS = [
    "1Password",
    "Keychain Access",
    "Passwords",
    "System Settings",
    "System Preferences",
    "Bitwarden",
    "KeePassXC",
]


def normalize_app_name(name: str | None) -> str:
    """Normalize an application display name or bundle suffix for matching."""
    if not name:
        return ""
    cleaned = name.strip()
    if cleaned.lower().endswith(".app"):
        cleaned = cleaned[:-4]
    return " ".join(cleaned.lower().split())


@dataclass
class SessionLease:
    """Time-bounded authorization lease for one WebChat session."""

    umo: str
    expires_at: float
    created_by: str
    trusted_apps: set[str] = field(default_factory=set)
    granted_at: float = field(default_factory=time.time)

    def is_active(self, now: float | None = None) -> bool:
        current = time.time() if now is None else now
        return current < self.expires_at

    def remaining_seconds(self, now: float | None = None) -> int:
        current = time.time() if now is None else now
        return max(0, int(self.expires_at - current))


@dataclass(frozen=True)
class GateCheckResult:
    """Result of evaluating session-level access controls."""

    allowed: bool
    reason_key: str | None = None


class PolicyEngine:
    """Enforces WebChat-only, admin-only, lease TTL, and per-app consent."""

    def __init__(
        self,
        config: dict[str, Any] | None = None,
        *,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self._config: dict[str, Any] = dict(config or {})
        self._clock = clock or time.time
        self._leases: dict[str, SessionLease] = {}

    def update_config(self, config: dict[str, Any]) -> None:
        """Replace the active plugin configuration snapshot."""
        self._config = dict(config)

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", False))

    @property
    def require_app_approval(self) -> bool:
        return bool(self._config.get("require_app_approval", True))

    @property
    def default_lease_minutes(self) -> int:
        raw = self._config.get("default_lease_minutes", 15)
        try:
            minutes = int(raw)
        except (TypeError, ValueError):
            return 15
        return max(1, min(240, minutes))

    @property
    def approval_timeout_seconds(self) -> int:
        raw = self._config.get("approval_timeout_seconds", 60)
        try:
            seconds = int(raw)
        except (TypeError, ValueError):
            return 60
        return max(10, min(160, seconds))

    def blocked_apps(self) -> set[str]:
        raw = self._config.get("blocked_apps")
        items = DEFAULT_BLOCKED_APPS if raw is None else raw
        if not isinstance(items, list):
            items = DEFAULT_BLOCKED_APPS
        return {
            norm
            for item in items
            if isinstance(item, str) and (norm := normalize_app_name(item))
        }

    def preapproved_apps(self) -> set[str]:
        raw = self._config.get("preapproved_apps", [])
        if not isinstance(raw, list):
            return set()
        return {
            norm
            for item in raw
            if isinstance(item, str) and (norm := normalize_app_name(item))
        }

    def check_gate(
        self,
        *,
        platform_name: str,
        is_admin: bool,
        umo: str,
    ) -> GateCheckResult:
        """Evaluate global switch, platform, role, and active session lease."""
        if not self.enabled:
            return GateCheckResult(False, "plugin_disabled")
        if platform_name != "webchat":
            return GateCheckResult(False, "only_webchat")
        if not is_admin:
            return GateCheckResult(False, "admin_only")
        lease = self.get_active_lease(umo)
        if lease is None:
            return GateCheckResult(False, "lease_inactive")
        return GateCheckResult(True)

    def grant_lease(
        self,
        umo: str,
        *,
        minutes: int | None = None,
        actor: str = "admin",
    ) -> SessionLease:
        """Create or refresh a time-bounded lease for a WebChat session."""
        duration_min = self.default_lease_minutes if minutes is None else minutes
        duration_min = max(1, min(240, int(duration_min)))
        now = self._clock()
        existing = self._leases.get(umo)
        trusted = (
            set(existing.trusted_apps)
            if existing and existing.is_active(now)
            else set()
        )
        lease = SessionLease(
            umo=umo,
            expires_at=now + duration_min * 60,
            created_by=actor,
            trusted_apps=trusted,
            granted_at=now,
        )
        self._leases[umo] = lease
        return lease

    def get_active_lease(self, umo: str) -> SessionLease | None:
        """Return the active lease for a session, pruning if expired."""
        lease = self._leases.get(umo)
        if lease is None:
            return None
        now = self._clock()
        if not lease.is_active(now):
            self._leases.pop(umo, None)
            return None
        return lease

    def revoke_lease(self, umo: str) -> bool:
        """Revoke one session lease."""
        return self._leases.pop(umo, None) is not None

    def revoke_all(self) -> int:
        """Revoke all active session leases."""
        count = len(self._leases)
        self._leases.clear()
        return count

    def trust_app(self, umo: str, app_name: str) -> bool:
        """Trust an app for the lifetime of the active lease."""
        lease = self.get_active_lease(umo)
        norm = normalize_app_name(app_name)
        if lease is None or not norm:
            return False
        if norm in self.blocked_apps():
            return False
        lease.trusted_apps.add(norm)
        return True

    def untrust_app(self, umo: str, app_name: str) -> bool:
        """Remove an app from the session trust set."""
        lease = self.get_active_lease(umo)
        norm = normalize_app_name(app_name)
        if lease is None or norm not in lease.trusted_apps:
            return False
        lease.trusted_apps.remove(norm)
        return True

    def check_app(
        self,
        umo: str,
        app_name: str | None,
        *,
        is_desktop_wide: bool = False,
    ) -> AppDecision:
        """Determine whether an action on an app/desktop may run directly or needs approval."""
        norm = normalize_app_name("Desktop" if is_desktop_wide else app_name)
        if not norm:
            norm = "unknown"

        blocked = self.blocked_apps()
        if norm in blocked or any(b in norm for b in blocked):
            return "deny_blocked"

        lease = self.get_active_lease(umo)
        trusted = lease.trusted_apps if lease is not None else set()

        if is_desktop_wide:
            if "desktop" in trusted:
                return "allow"
            return "need_approval" if self.require_app_approval else "allow"

        if norm in trusted or norm in self.preapproved_apps():
            return "allow"

        return "need_approval" if self.require_app_approval else "allow"

    def status_snapshot(self, umo: str | None = None) -> dict[str, Any]:
        """Return a serializable summary for commands and Web API."""
        now = self._clock()
        active_leases: dict[str, dict[str, Any]] = {}
        for key in list(self._leases):
            lease = self.get_active_lease(key)
            if lease is not None:
                active_leases[key] = {
                    "created_by": lease.created_by,
                    "remaining_seconds": lease.remaining_seconds(now),
                    "trusted_apps": sorted(lease.trusted_apps),
                }
        current = active_leases.get(umo) if umo else None
        return {
            "enabled": self.enabled,
            "require_app_approval": self.require_app_approval,
            "default_lease_minutes": self.default_lease_minutes,
            "approval_timeout_seconds": self.approval_timeout_seconds,
            "blocked_apps": sorted(self.blocked_apps()),
            "preapproved_apps": sorted(self.preapproved_apps()),
            "active_lease": current,
            "active_lease_count": len(active_leases),
        }
