# Changelog

## [Unreleased]

- 各模型共用桌面操作提示，模型选择、请求重试和回退由 AstrBot 负责。
- 按本轮模型 ID 自动确定截图上限和坐标模式，按实际图片尺寸定位。工具提示跟随会话语言，Full Access 隐藏应用审批设置。
- macOS 支持在无窗口 Chrome 中截取公开网页。前台输入、整屏输入和操作已有浏览器窗口均需逐次确认。
- 移除截图预览开关。用户要求收图时直接发送一张图片，避免重复转发和显示图片文件标记。
- 为网页脚本预留加载时间。同一轮按网址发送模型看到的截图，避免重新加载导致图片与回答不一致。
- 审批卡显示组合键、输入位置、滚动单位和拖拽起止坐标，超时后禁用操作。
- Share desktop instructions across models and leave model selection, retries and fallback to AstrBot.
- Detect screenshot limits and coordinates from the model ID each turn and map clicks using the delivered image size. Use the session locale and hide approval settings in Full Access.
- Capture public pages in headless Chrome on macOS. Confirm foreground, desktop-wide and existing browser input for each action.
- Remove the screenshot preview setting. Deliver requested screenshots directly to WebChat once, without duplicate relays or visible image markers.
- Allow page scripts to run before capture and send the image the model saw for each URL in the current turn.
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
