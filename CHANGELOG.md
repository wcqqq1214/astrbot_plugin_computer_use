# Changelog

## [Unreleased]

- 各模型共用桌面操作提示，模型选择、请求重试和回退由 AstrBot 负责。
- 在 WebChat 中自动识别 OpenAI Subscribe 的 GPT 模型，保留 DeepSeek 默认配置。按实际发送的截图尺寸映射坐标，统一手动坐标设置和窗口双击行为。
- 审批卡显示组合键、输入位置、滚动单位和拖拽起止坐标，超时后禁用操作。
- Share desktop instructions across models and leave model selection, retries and fallback to AstrBot.
- Detect GPT models from OpenAI Subscribe per turn while keeping DeepSeek as the default. Align screenshot coordinates with model input limits, manual coordinate settings and window double-clicks.
- Show modifiers, typing positions, scroll units and drag endpoints on approval cards. Disable expired requests.

## [v0.1.0] - 2026-12-15

### 新增

- 首个可用版本：通过 MCP（`stdio`）桥接本机 `cua-driver`，为 AstrBot WebChat 提供直接用自然语言触发的本地桌面 Computer Use 能力（无需斜杠命令）。
- 提供 **审批模式（`approval`）** 与 **无审批模式（`full_access` / Full Access）** 双模式开关，支持在插件设置、**Plugin Views → control** 控制页以及自然语言（`cu_control(action="set_mode")`，升级需弹窗确认）三种方式同步切换。
- 收敛暴露 7 个工具（`cu_control`、`cu_list_windows`、`cu_observe`、`cu_click`、`cu_type`、`cu_scroll_drag`、`cu_window_action`），优先采用无障碍树 `element_token` 与后台投递，画布等场景回退截图坐标并自动预缩放防二次压缩偏移。
- 内置多层放权与安全机制：仅限 WebChat 管理员、总开关默认关闭、应用黑名单硬拦截、`InteractiveView` 按应用交互式审批卡、JSONL 审计日志及 Web API 紧急停止。
- 默认优先适配 DeepSeek（`DeepSeek-V4.1-Flash`），并通过 `model_profile` 与 `coordinate_mode` 为后续扩展 Claude、Gemini 等多模态模型预留统一适配层。

### Added

- Initial release bridging local `cua-driver` over MCP (`stdio`) for direct natural-language desktop Computer Use inside AstrBot WebChat with no slash commands required.
- Add **Approval Mode (`approval`)** and **Full Access Mode (`full_access`)** with synchronized switching across plugin settings, the **Plugin Views → control** page, and natural language (`cu_control(action="set_mode")`, with card confirmation when elevating).
- Expose 7 focused tools (`cu_control`, `cu_list_windows`, `cu_observe`, `cu_click`, `cu_type`, `cu_scroll_drag`, `cu_window_action`) supporting Accessibility `element_token` background delivery and pre-scaled screenshot coordinate fallback.
- Implement multi-layer authorization and safety controls: WebChat + admin-only gating, default-off master switch, hard app blocklist, interactive WebChat `InteractiveView` per-app approval cards, JSONL audit logging, and Web API emergency stop.
- Provide a DeepSeek-first adapter profile (`DeepSeek-V4.1-Flash`) alongside extensible `model_profile` and `coordinate_mode` abstractions for future multimodal models such as Claude and Gemini.
