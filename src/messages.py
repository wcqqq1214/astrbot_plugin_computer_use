"""Bilingual messages and language resolution for astrbot_plugin_computer_use."""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any

SUPPORTED_LANGUAGES = ("zh-CN", "en-US")
_CURRENT_LANGUAGE: ContextVar[str] = ContextVar("cu_lang", default="zh-CN")

MESSAGES: dict[str, dict[str, str]] = {
    "zh-CN": {
        "only_webchat": "安全限制：本地桌面 Computer Use 仅允许在 WebChat 会话中使用。",
        "admin_only": "权限不足：仅管理员可执行本地桌面控制操作。",
        "plugin_disabled": "插件已关闭：请先在插件配置中开启 `enabled` 总开关。",
        "lease_inactive": "当前会话未开启桌面控制授权。请先在 WebChat 发送 `/cu on [分钟]` 开启临时租约。",
        "lease_enabled": "已开启本会话本地桌面控制租约：有效期 {minutes} 分钟（到期时间 {expires_at}）。\n当前模型适配：{profile}（坐标模式：{coord_mode}）。",
        "lease_disabled": "已关闭本会话桌面控制租约，并中止了 {cancelled} 个待审批请求。",
        "lease_revoked_all": "已紧急停止：收回了 {leases} 个会话租约，中止了 {cancelled} 个待审批请求，并关闭了 cua-driver 会话。",
        "trusted_added": "已将应用 `{app}` 加入本会话信任列表。",
        "trusted_removed": "已将应用 `{app}` 移出本会话信任列表。",
        "trusted_missing": "应用 `{app}` 不在当前会话信任列表中。",
        "blocked_app": "安全策略拦截：应用 `{app}` 在黑名单中，禁止 AI 操控。",
        "approval_denied": "用户拒绝了对 `{app}` 执行 `{tool}`。",
        "approval_timeout": "等待对 `{app}` 执行 `{tool}` 的 WebChat 审批已超时（{timeout}s）。",
        "approval_cancelled": "对 `{app}` 执行 `{tool}` 的审批已被取消。",
        "approval_fallback": "桌面操作审批：{app} -> {tool} ({args})，请在 WebChat 卡片中确认。",
        "driver_missing": '未找到 cua-driver 可执行文件。请先运行 `/bin/bash -c "$(curl -fsSL https://cua.ai/driver/install.sh)"` 安装，或在插件配置中填写 `cua_driver_command`。',
        "permissions_missing": "macOS 系统权限未就绪（{detail}）。请在「系统设置 → 隐私与安全性」中为 Cua Driver 开启「辅助功能」和「屏幕录制」权限，或运行 `cua-driver permissions grant`。",
        "status_header": "本地桌面 Computer Use 状态",
        "bad_minutes": "无效的分钟数，请提供 1 到 240 之间的整数（例如 `/cu on 15`）。",
        "usage_hint": "用法：`/cu on [分钟]` | `/cu off` | `/cu stop` | `/cu status` | `/cu trust <应用名>` | `/cu untrust <应用名>`",
        "app_name_required": "请指定应用名称，例如 `/cu trust Notes`。",
    },
    "en-US": {
        "only_webchat": "Security policy: local desktop Computer Use is only available in WebChat sessions.",
        "admin_only": "Permission denied: only administrators may control the local desktop.",
        "plugin_disabled": "Plugin disabled: enable `enabled` in plugin settings first.",
        "lease_inactive": "Desktop control is not active for this session. Send `/cu on [minutes]` in WebChat to grant a temporary lease.",
        "lease_enabled": "Local desktop lease enabled for {minutes} minute(s) (expires at {expires_at}).\nActive profile: {profile} (coordinate mode: {coord_mode}).",
        "lease_disabled": "Revoked desktop lease for this session and cancelled {cancelled} pending approval(s).",
        "lease_revoked_all": "Emergency stop complete: revoked {leases} lease(s), cancelled {cancelled} pending approval(s), and closed cua-driver session.",
        "trusted_added": "Added `{app}` to the trusted apps for this session.",
        "trusted_removed": "Removed `{app}` from the trusted apps for this session.",
        "trusted_missing": "`{app}` is not in this session's trusted apps list.",
        "blocked_app": "Blocked by policy: `{app}` is in `blocked_apps` and cannot be controlled.",
        "approval_denied": "User denied `{tool}` on `{app}`.",
        "approval_timeout": "WebChat approval timed out after {timeout}s for `{tool}` on `{app}`.",
        "approval_cancelled": "Approval for `{tool}` on `{app}` was cancelled.",
        "approval_fallback": "Desktop approval required: {app} -> {tool} ({args}). Confirm in the WebChat card.",
        "driver_missing": 'cua-driver binary not found. Install it via `/bin/bash -c "$(curl -fsSL https://cua.ai/driver/install.sh)"` or set `cua_driver_command` in plugin settings.',
        "permissions_missing": "macOS permissions are not ready ({detail}). Enable Accessibility and Screen Recording for Cua Driver in System Settings, or run `cua-driver permissions grant`.",
        "status_header": "Local Desktop Computer Use Status",
        "bad_minutes": "Invalid minutes. Provide an integer between 1 and 240 (e.g., `/cu on 15`).",
        "usage_hint": "Usage: `/cu on [minutes]` | `/cu off` | `/cu stop` | `/cu status` | `/cu trust <app>` | `/cu untrust <app>`",
        "app_name_required": "Please specify an application name, e.g. `/cu trust Notes`.",
    },
}


def normalize_language(raw: Any) -> str:
    """Normalize a locale string to a supported language key."""
    if not isinstance(raw, str):
        return "zh-CN"
    lowered = raw.strip().lower().replace("_", "-")
    if lowered.startswith("en"):
        return "en-US"
    if lowered.startswith("zh"):
        return "zh-CN"
    return "zh-CN"


async def resolve_language(
    context: Any, umo: str | None, configured: str = "auto"
) -> str:
    """Resolve reply language from plugin config or AstrBot config."""
    if configured in SUPPORTED_LANGUAGES:
        return configured
    if context is not None:
        try:
            cfg = context.get_config(umo=umo) if umo else context.get_config()
            if isinstance(cfg, dict):
                lang = cfg.get("language") or cfg.get("lang")
                if lang:
                    return normalize_language(lang)
        except (AttributeError, KeyError, TypeError, ValueError):
            return "zh-CN"
    return "zh-CN"


@contextmanager
def use_language(lang: str):
    """Temporarily bind the active reply language in a ContextVar."""
    token = _CURRENT_LANGUAGE.set(normalize_language(lang))
    try:
        yield
    finally:
        _CURRENT_LANGUAGE.reset(token)


def t(key: str, *, lang: str | None = None, **kwargs: Any) -> str:
    """Format a localized message by key."""
    resolved = normalize_language(lang) if lang else _CURRENT_LANGUAGE.get()
    catalog = MESSAGES.get(resolved, MESSAGES["zh-CN"])
    template = catalog.get(key) or MESSAGES["en-US"].get(key) or key
    return template.format(**kwargs) if kwargs else template
