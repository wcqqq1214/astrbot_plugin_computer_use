<h1 align="center">Local Desktop Computer Use</h1>

<p align="center">
  Safely control your local desktop directly from AstrBot WebChat using natural language and <code>cua-driver</code>, with Approval and Full Access mode switching.
</p>

<p align="center">
  <a href="https://github.com/wcqqq1214/astrbot_plugin_computer_use/releases/tag/v0.1.0"><img src="https://img.shields.io/badge/version-0.1.0-10A37F?style=flat-square&logo=desktop&logoColor=white" alt="Version 0.1.0"></a>
  <a href="https://github.com/wcqqq1214/astrbot_plugin_computer_use/actions/workflows/test.yml"><img src="https://img.shields.io/github/actions/workflow/status/wcqqq1214/astrbot_plugin_computer_use/test.yml?branch=main&style=flat-square&logo=githubactions&logoColor=white&label=tests" alt="Tests"></a>
  <a href="https://github.com/AstrBotDevs/AstrBot"><img src="https://img.shields.io/badge/AstrBot-%E2%89%A54.30.0-0EA5E9?style=flat-square" alt="AstrBot ≥ 4.30.0"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-%E2%89%A53.12-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python ≥ 3.12"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-AGPL--3.0-64748B?style=flat-square" alt="License: AGPL-3.0"></a>
</p>

<p align="center">
  <a href="README.md">简体中文</a> · <strong>English</strong>
</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> ·
  <a href="#permission-modes-and-switching">Permission Modes</a> ·
  <a href="#natural-language-usage">Natural-Language Usage</a> ·
  <a href="#plugin-settings">Plugin Settings</a> ·
  <a href="#multi-model-adaptation">Multi-Model Support</a> ·
  <a href="#faq">FAQ</a>
</p>

---

This plugin bridges [`cua-driver`](https://github.com/trycua/cua) into a locally running AstrBot instance over MCP (`stdio`), complementing AstrBot's built-in `local` runtime (shell, Python, and filesystem tools). **No slash commands are required**: once enabled, WebChat administrators can invoke desktop Computer Use directly in natural language and toggle between **Approval Mode** and **Full Access Mode**.

> **Platform support note**: Currently tested on **macOS (Apple Silicon)** only. While `cua-driver` also supports Windows and Linux, this plugin has not yet been tested on those platforms; feedback and PRs are welcome.

## Quick start

### 1. Install `cua-driver`

* **macOS / Linux**:
  ```bash
  /bin/bash -c "$(curl -fsSL https://cua.ai/driver/install.sh)"
  ```
* **Windows (PowerShell)**:
  ```powershell
  irm https://cua.ai/driver/install.ps1 | iex
  ```

On macOS, run `cua-driver permissions grant` and enable **Accessibility** and **Screen Recording** for `Cua Driver` in **System Settings → Privacy & Security**.

On macOS, capturing a public page by URL also requires Google Chrome installed in `/Applications`.

### 2. Configure AstrBot and the plugin

1. **Add your WebChat username as an administrator**: AstrBot treats sessions (including WebChat) as `member` unless the sender ID is listed in `admins_id`. Open AstrBot WebUI → **Config → Access Control → Administrators (`admins_id`)**, add your WebChat username (default: `astrbot`), and save.
2. **Turn on the plugin master switch**: Open **Plugins → Local Desktop Computer Use (`astrbot_plugin_computer_use`) → Config**, enable `enabled` (off by default), and save.
3. Use a model with vision and tool calling in WebChat. If the provider defines `modalities`, include `image` and `tool_use`.
4. **Verify readiness and mode**: Open **Plugin Views → control** on the plugin detail page — the setup card at the top checks admin status, `enabled`, `cua-driver`, and OS permissions automatically. Once ready, open **WebChat** and send desktop tasks directly in natural language.
   > Optionally set `computer_use_runtime` to `local` in AstrBot settings if you also want local shell and file tools.

## Permission modes and switching

| Mode | App approvals |
| --- | --- |
| **Approval Mode (`approval`, default)** | For an untrusted app, choose **Allow once**, **Trust app in session** or **Deny** in WebChat. |
| **Full Access (`full_access`)** | Skip app approvals. Blocked apps remain blocked. |

Both modes require a WebChat administrator. **Foreground input, desktop-wide input and input to existing browser windows** can change focus or switch tabs. Each such action needs one-time confirmation, including for trusted or pre-approved apps.

Switch anytime using **any of 3 synchronized paths**:

1. **Plugin Views Control Page**: Open **Plugin Views → control** on the plugin detail page and click the segmented toggle (**Approval Mode** ↔ **Full Access**). The page also displays driver permissions, recent audit entries, and an **Emergency Stop** button.
2. **Plugin Settings**: Change `permission_mode` in plugin configuration.
3. **Natural Language**: Ask in WebChat to *"Switch to Full Access mode"* or *"Switch back to Approval mode"* (`cu_control(action="set_mode", mode=...)`):
   * Downshifting (`full_access` → `approval`) applies immediately.
   * Elevating (`approval` → `full_access`) requires **Save and enable Full Access**. The setting applies to all sessions and persists across restarts.

**Emergency Stop** and the WebChat stop command pause desktop control for all sessions, clear session trust and cancel queued actions. Actions already delivered to an app cannot be undone. Select **Resume desktop control** in **Plugin Views → control** to continue. The pause lasts only until the plugin reloads.

## Natural-language usage

* **Capture a page in the background** — *"Open the Bilibili homepage and send a screenshot here."*
* **Operate desktop apps**: *"List open windows and add a note in Notes reminding me about the 9am meeting."*
* **Switch permission mode**: *"Switch Computer Use to Full Access mode"* / *"Switch back to Approval mode"* (`cu_control(action="set_mode", mode=...)`)
* **Check permissions and status**: *"Check if cua-driver and macOS permissions are ready."* (`cu_control(action="status")`)
* **Revoke trust for an app**: *"Revoke session trust for Notes."* (`cu_control(action="untrust_app", app_name="Notes")`)
* **Stop desktop control**: *"Stop local desktop control and close the driver."* (`cu_control(action="stop")`)

## Plugin settings

| Setting | Default | Description |
| --- | --- | --- |
| `enabled` | `false` | Allow WebChat administrators to control this desktop. |
| `permission_mode` | `approval` | Approval Mode (`approval`) or Full Access (`full_access`). |
| `approval_timeout_seconds` | `60` | Set in Approval Mode. All confirmation cards expire automatically, even if the chat is reopened. |
| `preapproved_apps` | `[]` | Approval Mode only. Skip regular app approvals for these apps in all sessions. |
| `blocked_apps` | Password managers, system settings and others | Block these apps in both modes, even if pre-approved. |
| `cua_driver_command` | *(empty)* | Enter the absolute path to the executable only if automatic discovery fails. |

Tool notices and approval fallback text use the AstrBot session's reply language. Switching permission modes preserves approval settings.

## Multi-model adaptation

At the start of each turn, the plugin checks the request's model ID, the WebChat model selection, then the session provider's default model, in that order. Changing models in WebChat takes effect on the next turn. AstrBot handles model selection, retries and fallback. The prompt and tools use the same coordinate rules throughout the turn.

All models share seven tools (`cu_control`, `cu_list_windows`, `cu_observe`, `cu_click`, `cu_type`, `cu_scroll_drag`, `cu_window_action`). Actions prefer Accessibility element tokens. For controls without a token, such as a canvas, use coordinates from the latest `cu_observe` image without applying a Retina scale factor.

Screenshots respect AstrBot's image limits. The longest edge is capped at 2560 pixels, or 2048 for GPT. Gemini uses a 0–1000 coordinate grid. DeepSeek, GPT, Claude and other models use screenshot pixels. Ask WebChat to run `cu_control(action="status")` to check the detected profile and coordinates.

## FAQ

### Agent replies "current role is member" / Shell or Python is disabled instead of using Computer Use?

This happens when your WebChat username (e.g. `astrbot`) is not listed in `admins_id` or `enabled` is still `false`, so the 6 desktop action tools stay hidden:

1. Whenever prerequisites are missing on WebChat, asking for a desktop task triggers an inline **`error_card` setup guide**, and **Plugin Views → control** displays a setup checklist card at the top.
2. Add your WebChat username (`astrbot` by default) under **Config → Access Control → Administrators (`admins_id`)**, enable `enabled` in plugin settings, and retry.

### `cua-driver` not found?

Verify installation and ensure `~/.local/bin/cua-driver` or `/Applications/CuaDriver.app/Contents/MacOS/cua-driver` is executable, or set `cua_driver_command` explicitly in plugin settings.

### Blank screenshots or clicks ignored on macOS?

Check `cua-driver permissions status --json`. If `accessibility` or `screen_recording` is `false`, run `cua-driver permissions grant`, enable both toggles in System Settings, and restart AstrBot.

### Can I get a screenshot without changing my active tab?

For a public webpage, name the site or give its URL. The plugin uses `cu_observe(url=...)` to open the HTTP(S) page in headless Chrome with a fresh profile. It allows five seconds of virtual time for page scripts and removes the profile after capture. For pages that require a login or take longer to load, ask for a screenshot of an existing window once the page is ready.

`delivery_mode="background"` sends input to the target window. Sending ⌘T still switches that window to a new tab. The plugin requests one-time confirmation for input to Chrome, Safari, Firefox, Edge, Brave, Chromium, Arc and ego lite.

### Which screenshots appear in chat?

Ordinary observations return images to the model only. When you request a screenshot, the assistant sets `send_to_chat=true` on its final `cu_observe` call. The plugin sends one image directly to the current WebChat conversation and returns a delivery status to the model.

If you ask the assistant to read and send a page, the plugin sends the last image it saw for that URL, even if it looked at other pages in between. It sends each URL's screenshot once per message. A new message starts with a fresh capture.

## Security and disclaimer

- **Local trusted environments only**: Never expose an AstrBot Dashboard with this plugin enabled on a public network without HTTPS, VPN, or SSH tunneling.
- **Audit trail**: All permission checks, mode changes, and tool executions are appended to `data/plugin_data/astrbot_plugin_computer_use/audit.jsonl`.

Architecture informed by [trycua/cua](https://github.com/trycua/cua) and [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness). Licensed under [AGPL-3.0](LICENSE).
