<h1 align="center">本地桌面控制（Computer Use）</h1>

<p align="center">
  通过 <code>cua-driver</code> 在 AstrBot WebChat 中直接用自然语言安全操控本机桌面，支持审批模式与无审批模式（Full Access）一键切换。
</p>

<p align="center">
  <a href="https://github.com/wcqqq1214/astrbot_plugin_computer_use/releases/tag/v0.1.0"><img src="https://img.shields.io/badge/version-0.1.0-10A37F?style=flat-square&logo=desktop&logoColor=white" alt="Version 0.1.0"></a>
  <a href="https://github.com/wcqqq1214/astrbot_plugin_computer_use/actions/workflows/test.yml"><img src="https://img.shields.io/github/actions/workflow/status/wcqqq1214/astrbot_plugin_computer_use/test.yml?branch=main&style=flat-square&logo=githubactions&logoColor=white&label=tests" alt="Tests"></a>
  <a href="https://github.com/AstrBotDevs/AstrBot"><img src="https://img.shields.io/badge/AstrBot-%E2%89%A54.30.0-0EA5E9?style=flat-square" alt="AstrBot ≥ 4.30.0"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-%E2%89%A53.12-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python ≥ 3.12"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-AGPL--3.0-64748B?style=flat-square" alt="License: AGPL-3.0"></a>
</p>

<p align="center">
  <strong>简体中文</strong> · <a href="README_en.md">English</a>
</p>

<p align="center">
  <a href="#快速开始">快速开始</a> ·
  <a href="#权限模式与切换方式">权限模式</a> ·
  <a href="#自然语言使用示例">自然语言使用</a> ·
  <a href="#插件设置">插件设置</a> ·
  <a href="#多模型适配说明">多模型适配</a> ·
  <a href="#常见问题">常见问题</a>
</p>

---

本插件将 [`cua-driver`](https://github.com/trycua/cua) 的跨平台桌面自动化能力通过 MCP（`stdio`）桥接到本地运行的 AstrBot，并与 AstrBot 自带的 `local` 运行时（Shell / Python / 文件读写）互补配合。**无需任何斜杠命令**，WebChat 管理员在配置中开启插件后即可直接用自然语言让模型查看并操控桌面，并可在 **审批模式** 与 **无审批模式（Full Access）** 之间自由切换。

> **平台支持说明**：目前仅在 **macOS（Apple Silicon）** 上完成了实机测试。底层 `cua-driver` 亦支持 Windows 与 Linux，但本插件在这两个平台上尚未实机验证，欢迎反馈或提交 PR。

## 快速开始

### 1. 安装 `cua-driver`

* **macOS / Linux**：
  ```bash
  /bin/bash -c "$(curl -fsSL https://cua.ai/driver/install.sh)"
  ```
* **Windows (PowerShell)**：
  ```powershell
  irm https://cua.ai/driver/install.ps1 | iex
  ```

macOS 上安装后请执行 `cua-driver permissions grant`，在 **系统设置 → 隐私与安全性** 中为 `Cua Driver` 开启 **辅助功能（Accessibility）** 和 **屏幕录制（Screen Recording）** 权限。

### 2. 配置 AstrBot 与插件

1. **将 WebChat 登录用户名加入管理员**：AstrBot 默认会将所有平台会话（包括 WebChat）的角色识别为 `member`。请打开 AstrBot WebUI → **配置 → 访问控制 → 管理员 ID（`admins_id`）**，填入你的 WebChat 登录用户名（默认是 `astrbot`）并保存。
2. **开启插件总开关**：打开 **插件 → 本地桌面控制（`astrbot_plugin_computer_use`）→ 配置**，开启 `enabled`（默认关闭）并保存。
3. 在 WebChat 中选择支持看图和工具调用的模型，例如 `deepseek-flash` 或 **OpenAI Subscribe** 下的 GPT。若提供商配置了 `modalities`，请包含 `image` 和 `tool_use`。
4. **检查就绪状态与模式**：打开插件详情页 **Plugin Views → control**，顶部配置诊断卡会自动检测管理员身份、`enabled` 开关、`cua-driver` 与系统权限（未就绪项会直接列出操作步骤）；就绪后即可在 **审批模式** 与 **无审批模式（Full Access）** 之间切换，并在 WebChat 中直接用自然语言下达桌面任务。
   > 若希望模型同时具备本机终端与文件能力，可在 AstrBot 配置中将 `computer_use_runtime` 设为 `local`。

## 权限模式与切换方式

插件提供两种明确的运行模式：

| 模式 | 行为说明 | 仍保留的安全底线 |
| --- | --- | --- |
| **审批模式（`approval`，默认）** | 首次操控未信任的应用或全桌面区域时，在 WebChat 中弹出交互式审批卡（`仅本次允许` / `本会话信任该应用` / `拒绝`）。 | `enabled` 总开关、仅 WebChat 管理员、`blocked_apps` 黑名单、审计日志 |
| **无审批模式（`full_access` / Full Access）** | 跳过应用审批卡直接连续执行，适合追求零打断的全自动体验。 | `enabled` 总开关、仅 WebChat 管理员、`blocked_apps` 黑名单、审计日志 |

可通过以下 **3 种同步方式** 随时切换：

1. **Plugin Views 控制面板**：打开插件详情页 **Plugin Views → control**，直接点击分段开关在 **审批模式** 与 **无审批模式 (Full Access)** 之间一键切换（同时可看驱动权限状态、最近审计记录与一键急停）。
2. **插件设置**：在插件配置项 `permission_mode` 中直接选择并保存。
3. **自然语言指令**：在 WebChat 中直接说「切到无审批模式 / 开启 Full Access」或「切回审批模式」：
   * 从无审批切回审批会立即生效；
   * 从审批升级到无审批时，点击「保存并开启无审批模式」会对所有会话生效，重启后仍保留此设置。

**紧急停止**：控制面板的「紧急停止」和 WebChat 的停止指令都会暂停所有会话、清除会话信任并取消排队操作。已送达应用的操作无法撤回。打开 **Plugin Views → control**，点击「恢复桌面控制」即可继续。暂停状态仅在当前插件运行期间有效。

## 自然语言使用示例

* **操控桌面应用**：「帮我看看现在打开了哪些窗口，在备忘录里新建一条待办并写上明早 9 点开会」
* **切换权限模式**：「切换到无审批模式」 / 「切回审批模式」（调用 `cu_control(action="set_mode", mode=...)`）
* **检查权限与状态**：「检查一下桌面控制驱动和 macOS 权限是否正常」（调用 `cu_control(action="status")`）
* **收回单个应用信任**：「取消本会话对 Notes 的自动放行权限」（调用 `cu_control(action="untrust_app", app_name="Notes")`）
* **停止桌面控制**：「停止本地桌面控制并关闭驱动」（调用 `cu_control(action="stop")`）

## 插件设置

| 配置项 | 默认值 | 说明 |
| --- | --- | --- |
| `enabled` | `false` | 安全总开关（默认关闭）。 |
| `permission_mode` | `approval` | 桌面权限模式（`approval` 审批模式 / `full_access` 无审批模式）。 |
| `approval_timeout_seconds` | `60` | 超时后自动拒绝并禁用审批按钮，重新打开会话不会延长有效期。 |
| `cua_driver_command` | 留空 | `cua-driver` 可执行文件路径；留空自动探测。 |
| `model_profile` | `deepseek` | OpenAI Subscribe 的 GPT 自动启用 `gpt`，其他模型按此设置选择 `deepseek`、`gpt`、`generic`、`claude` 或 `gemini`。 |
| `coordinate_mode` | `auto` | 坐标模式（`auto`、`image_pixels`、`normalized_1000`）。 |
| `screenshot_max_edge` | `1280` | 截图预缩放最大边长，避免被 AstrBot 二次压缩导致点歪。 |
| `send_screenshot_to_chat` | `true` | 是否在 WebChat 预览截图。关闭预览后，视觉模型仍会收到截图。 |
| `blocked_apps` | 密码管理器/系统设置 | 绝对禁止操控的应用列表（两种模式均拦截）。 |
| `preapproved_apps` | `[]` | 审批模式下无需弹窗即可直接信任的应用列表。 |
| `chat_language` | `auto` | 工具提示与审批回退文本语言（`auto`、`zh-CN`、`en-US`）。 |

## 多模型适配说明

在 WebChat 中选择模型。AstrBot 负责请求重试，并按你的配置决定是否使用备用模型。插件在每轮开始时确定截图尺寸上限和默认坐标模式。即使 AstrBot 中途换用备用模型，这两项设置也保持不变。

所有模型共用同一套操作提示和 7 个工具（`cu_control`、`cu_list_windows`、`cu_observe`、`cu_click`、`cu_type`、`cu_scroll_drag`、`cu_window_action`）。操作时优先用无障碍元素标识 `element_token` 在后台执行。画布等控件没有元素标识时，使用截图坐标。

### 通过 OpenAI Subscribe 使用 GPT

用 [OpenAI 订阅登录插件](https://github.com/wcqqq1214/astrbot_plugin_openai_oauth) 登录，在 WebChat 中选择 **OpenAI Subscribe** 下名称以 `gpt-` 开头的模型。本轮会自动使用 `gpt` 配置。截图通过 AstrBot 的工具结果传给模型，无需开启 OAuth 插件的生图功能 `image_enabled`。

切回 `deepseek-flash` 后，插件继续使用 `model_profile` 设置，默认为 `deepseek`。可以让 WebChat 调用 `cu_control(action="status")` 查看本轮使用的截图配置和坐标模式。

### 截图坐标

DeepSeek、GPT、Claude 和通用配置默认使用 `image_pixels`，Gemini 默认使用 `normalized_1000`。手动指定 `coordinate_mode` 后，模型提示和实际操作都遵循该设置。插件会按 AstrBot 的图片限制缩放截图，GPT 配置另有 2048 像素的长边上限。坐标以最近一次 `cu_observe` 返回的图片为准，无需手动乘以 Retina 缩放倍数。

## 常见问题

### 提示「当前角色是 member，Shell 和 Python 执行被禁用」或无法触发桌面操作？

通常是因为 `admins_id` 未包含当前 WebChat 登录名（如 `astrbot`），或插件配置中的 `enabled` 尚未开启，导致 6 个桌面操控工具被隐藏：

1. 当任意前置条件未满足时，在 WebChat 中提及桌面操作会自动弹出 **配置引导错误卡片（`error_card`）**，并在插件控制页 **Plugin Views → control** 顶部显示待完成检查清单；
2. 请按卡片提示在 **配置 → 访问控制 → 管理员 ID（`admins_id`）** 中加入当前用户名（默认 `astrbot`），并在插件配置中开启 `enabled` 后重试。

### 提示未找到 `cua-driver`？

请确认已完成安装，且 `~/.local/bin/cua-driver` 或 `/Applications/CuaDriver.app/Contents/MacOS/cua-driver` 存在可执行权限，或在插件设置 `cua_driver_command` 中填写绝对路径。

### macOS 截图黑屏或点击无效？

请运行 `cua-driver permissions status --json` 检查 `accessibility` 与 `screen_recording` 是否均为 `true`。若为 `false`，运行 `cua-driver permissions grant` 并在系统设置中授权后重启 AstrBot。

### 为什么截图和点击没抢走浏览器焦点？

`cua-driver` 默认使用 `delivery_mode="background"` 和 AX `element_token` 直接投递到目标窗口，因此你可以留在 WebChat 中观察进度并随时点击审批按钮。仅当目标应用不支持后台投递（如部分 Chromium/Electron 内部视图）时才需模型使用 `foreground` 模式。

## 安全与声明

- **仅限本地受控环境**：请勿将开启本插件的 AstrBot Dashboard 无鉴权暴露到公网；公网访问请务必使用 HTTPS、VPN 或 SSH 隧道。
- **审计日志**：操作轨迹写入 `data/plugin_data/astrbot_plugin_computer_use/audit.jsonl`，便于事后审计。

本插件参考了 [trycua/cua](https://github.com/trycua/cua) 与 [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness) 的架构设计，采用 [AGPL-3.0](LICENSE) 许可证。
