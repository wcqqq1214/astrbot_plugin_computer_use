# Changelog

## [v0.1.0] - 2026-12-15

### 新增

- 首个可用版本：通过 MCP（`stdio`）桥接本机 `cua-driver`，为 AstrBot WebChat 提供本地桌面 Computer Use 能力。
- 收敛暴露 6 个桌面工具（`cu_list_windows`、`cu_observe`、`cu_click`、`cu_type`、`cu_scroll_drag`、`cu_window_action`），优先采用无障碍树 `element_token` 与后台投递，画布等场景回退截图坐标并自动预缩放防二次压缩偏移。
- 内置多层放权与安全机制：仅限 WebChat 管理员、总开关默认关闭、`/cu on [分钟]` 会话租约、应用黑名单硬拦截、`InteractiveView` 按应用交互式审批卡、JSONL 审计日志及 `/cu stop` / Web API 紧急停止。
- 默认优先适配 DeepSeek（`DeepSeek-V4.1-Flash`），并通过 `model_profile` 与 `coordinate_mode` 为后续扩展 Claude、Gemini 等多模态模型预留统一适配层。

### Added

- Initial release bridging local `cua-driver` over MCP (`stdio`) to enable local desktop Computer Use inside AstrBot WebChat.
- Expose 6 focused desktop tools (`cu_list_windows`, `cu_observe`, `cu_click`, `cu_type`, `cu_scroll_drag`, `cu_window_action`) prioritizing Accessibility `element_token` and background delivery with pre-scaled screenshot coordinate fallback.
- Implement multi-layer authorization and safety controls: WebChat + admin-only gating, default-off master switch, time-bounded `/cu on [minutes]` session leases, hard app blocklist, interactive WebChat `InteractiveView` per-app approval cards, JSONL audit logging, and `/cu stop` / Web API emergency stop.
- Provide a DeepSeek-first adapter profile (`DeepSeek-V4.1-Flash`) alongside extensible `model_profile` and `coordinate_mode` abstractions for future multimodal models such as Claude and Gemini.
