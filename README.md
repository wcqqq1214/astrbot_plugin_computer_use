<h1 align="center">本地桌面控制（Computer Use）</h1>

<p align="center">
  通过 <code>cua-driver</code> 在 AstrBot WebChat 中安全操控本机桌面，内置会话租约、按应用放权审批卡与 DeepSeek V4 适配。
</p>

<p align="center">
  <a href="https://github.com/wcqqq1214/astrbot_plugin_computer_use/releases/tag/v0.1.0"><img src="https://img.shields.io/badge/version-0.1.0-10A37F?style=flat-square&logo=desktop&logoColor=white" alt="Version 0.1.0"></a>
  <a href="https://github.com/wcqqq1214/astrbot_plugin_computer_use/actions/workflows/test.yml"><img src="https://img.shields.io/github/actions/workflow/status/wcqqq1214/astrbot_plugin_computer_use/test.yml?branch=main&style=flat-square&logo=githubactions&logoColor=white&label=tests" alt="Tests"></a>
  <a href="https://github.com/AstrBotDevs/AstrBot"><img src="https://img.shields.io/badge/AstrBot-%E2%89%A54.29.0-0EA5E9?style=flat-square" alt="AstrBot ≥ 4.29.0"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-%E2%89%A53.12-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python ≥ 3.12"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-AGPL--3.0-64748B?style=flat-square" alt="License: AGPL-3.0"></a>
</p>

<p align="center">
  <strong>简体中文</strong> · <a href="README_en.md">English</a>
</p>

<p align="center">
  <a href="#快速开始">快速开始</a> ·
  <a href="#安全模型与放权流程">安全与放权</a> ·
  <a href="#常用命令">常用命令</a> ·
  <a href="#插件设置">插件设置</a> ·
  <a href="#多模型适配说明">多模型适配</a> ·
  <a href="#常见问题">常见问题</a>
</p>

---

本插件将 [`cua-driver`](https://github.com/trycua/cua) 的跨平台桌面自动化能力通过 MCP（`stdio`）桥接到本地运行的 AstrBot，并与 AstrBot 自带的 `local` 运行时（Shell / Python / 文件读写）互补配合。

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

### 2. 配置 AstrBot 模型与插件

1. 安装并启用本插件，在插件设置中开启 `enabled`（默认关闭）。
2. 在 AstrBot 模型配置中选用支持视觉与工具调用的模型（优先推荐 `deepseek-flash` / `DeepSeek-V4.1-Flash`）；若模型配置里填写了 `modalities`，请确保包含 `image`。
3. 如需同时使用本机终端与文件能力，建议在 AstrBot 配置中将 `computer_use_runtime` 设为 `local`。
4. 打开本地 **WebChat**（仅管理员账号可用），发送 `/cu on 15` 开启 15 分钟会话租约后即可开始对话操控桌面。

## 安全模型与放权流程

参考 DeepSeek Harness 的多层防护思路，插件内置 4 道防线：

1. **平台与身份锁定**：仅允许在 **WebChat** 且为 **管理员（admin）** 的会话中使用；所有外部聊天平台（QQ、微信、Telegram、Slack 等）与非管理员请求在 LLM 请求阶段即自动剥离相关工具，且在工具执行层二次拦截。
2. **默认关闭 + 定时租约**：插件总开关默认关闭；即便开启，也必须在 WebChat 发送 `/cu on [分钟]` 才会授予临时租约，到期自动收回。随时可发送 `/cu off` 或 `/cu stop`（或调用 Web API 急停）立即中断。
3. **黑名单硬拦截**：默认拦截密码管理器与系统设置类应用（如 `1Password`、`Keychain Access`、`Passwords`、`System Settings` 等），不弹出审批直接拒绝。
4. **按应用交互式审批卡（Per-App Consent）**：首次操控未信任的应用或全桌面区域时，工具协程挂起并在 WebChat 中弹出交互式审批卡（`仅本次允许` / `本会话信任该应用` / `拒绝`），超时未确认自动拒绝；所有审批与操作均写入 `data/plugin_data/astrbot_plugin_computer_use/audit.jsonl`（不落盘截图二进制）。

## 常用命令

所有 `/cu` 命令仅限 WebChat 管理员使用。

| 命令 | 说明 |
| --- | --- |
| `/cu on [分钟]` | 开启本会话桌面控制租约（默认 15 分钟，范围 1–240），并检查 `cua-driver` 与系统权限状态。 |
| `/cu off` | 关闭当前会话租约并取消当前会话待审批卡片。 |
| `/cu stop` | **紧急停止**：收回全部会话租约、取消所有待审批卡片并关闭 `cua-driver` 进程。 |
| `/cu status` | 查看当前租约剩余时间、信任列表、黑名单与 `cua-driver` 健康状态。 |
| `/cu trust <应用名>` | 手动将某个应用加入当前会话的信任列表。 |
| `/cu untrust <应用名>` | 将某个应用移出当前会话的信任列表。 |

## 插件设置

| 配置项 | 默认值 | 说明 |
| --- | --- | --- |
| `enabled` | `false` | 安全总开关（默认关闭）。 |
| `default_lease_minutes` | `15` | `/cu on` 未传时长时的默认租约分钟数。 |
| `approval_timeout_seconds` | `60` | WebChat 审批卡等待超时时间（秒）。 |
| `require_app_approval` | `true` | 是否启用按应用弹出 WebChat 审批卡。 |
| `cua_driver_command` | 留空 | `cua-driver` 可执行文件路径；留空自动探测。 |
| `model_profile` | `deepseek` | 模型适配配置（`deepseek`、`generic`、`claude`、`gemini`）。 |
| `coordinate_mode` | `auto` | 坐标模式（`auto`、`image_pixels`、`normalized_1000`）。 |
| `screenshot_max_edge` | `1280` | 截图预缩放最大边长，避免被 AstrBot 二次压缩导致点歪。 |
| `send_screenshot_to_chat` | `true` | 观察屏幕时是否同步将截图发到当前 WebChat 对话。 |
| `blocked_apps` | 密码管理器/系统设置 | 绝对禁止操控的应用列表。 |
| `preapproved_apps` | `[]` | 激活租约后免弹窗直接信任的应用列表。 |
| `chat_language` | `auto` | 命令与提示语言（`auto`、`zh-CN`、`en-US`）。 |

## 多模型适配说明

插件提供 6 个收敛后的桌面工具：`cu_list_windows`、`cu_observe`、`cu_click`、`cu_type`、`cu_scroll_drag`、`cu_window_action`，优先走无障碍元素（`element_token` + 后台操作不抢焦点），画布/自定义界面再回退到截图坐标。

* **DeepSeek（当前默认优先适配）**：针对 `DeepSeek-V4.1-Flash` 使用 `image_pixels` 坐标与 AX-first 工作流，并配合 AstrBot 的 `reasoning_content` 回传链路。
* **后续扩展模型**：可在设置中切换 `model_profile`（如 `gemini` 默认映射 `normalized_1000` 0–1000 网格，`claude` / `generic` 使用像素坐标），并在 `src/model_profile.py` 中继续按模型族扩展提示词与坐标映射。

## 常见问题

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
