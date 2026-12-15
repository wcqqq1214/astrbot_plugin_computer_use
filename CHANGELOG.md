# Changelog

## [v0.1.0] - 2026-12-15

### 新增

- 首个可用版本：通过 MCP（`stdio`）桥接本机 `cua-driver`，为 AstrBot WebChat 提供直接用自然语言触发的本地桌面 Computer Use 能力（无需斜杠命令）。
- 收敛暴露 7 个工具（`cu_control`、`cu_list_windows`、`cu_observe`、`cu_click`、`cu_type`、`cu_scroll_drag`、`cu_window_action`），支持自然语言查询状态/权限、收回单应用信任、紧急停止，并优先采用无障碍树 `element_token` 与后台投递，画布等场景回退截图坐标并自动预缩放防二次压缩偏移。
- 内置多层放权与安全机制：仅限 WebChat 管理员、总开关默认关闭、应用黑名单硬拦截、`InteractiveView` 按应用交互式审批卡、JSONL 审计日志及 Web API 紧急停止。
- 默认优先适配 DeepSeek（`DeepSeek-V4.1-Flash`），并通过 `model_profile` 与 `coordinate_mode` 为后续扩展 Claude、Gemini 等多模态模型预留统一适配层。

### Added

- Initial release bridging local `cua-driver` over MCP (`stdio`) for direct natural-language desktop Computer Use inside AstrBot WebChat with no slash commands required.
- Expose 7 focused tools (`cu_control`, `cu_list_windows`, `cu_observe`, `cu_click`, `cu_type`, `cu_scroll_drag`, `cu_window_action`) supporting natural-language status/permission checks, trust revocation, emergency stop, Accessibility `element_token` background delivery, and pre-scaled screenshot coordinate fallback.
- Implement multi-layer authorization and safety controls: WebChat + admin-only gating, default-off master switch, hard app blocklist, interactive WebChat `InteractiveView` per-app approval cards, JSONL audit logging, and Web API emergency stop.
- Provide a DeepSeek-first adapter profile (`DeepSeek-V4.1-Flash`) alongside extensible `model_profile` and `coordinate_mode` abstractions for future multimodal models such as Claude and Gemini.
