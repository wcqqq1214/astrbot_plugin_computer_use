<h1 align="center">Local Desktop Computer Use</h1>

<p align="center">
  Safely control your local desktop directly from AstrBot WebChat using natural language and <code>cua-driver</code>, with per-app approval cards and DeepSeek V4 support.
</p>

<p align="center">
  <a href="https://github.com/wcqqq1214/astrbot_plugin_computer_use/releases/tag/v0.1.0"><img src="https://img.shields.io/badge/version-0.1.0-10A37F?style=flat-square&logo=desktop&logoColor=white" alt="Version 0.1.0"></a>
  <a href="https://github.com/wcqqq1214/astrbot_plugin_computer_use/actions/workflows/test.yml"><img src="https://img.shields.io/github/actions/workflow/status/wcqqq1214/astrbot_plugin_computer_use/test.yml?branch=main&style=flat-square&logo=githubactions&logoColor=white&label=tests" alt="Tests"></a>
  <a href="https://github.com/AstrBotDevs/AstrBot"><img src="https://img.shields.io/badge/AstrBot-%E2%89%A54.29.0-0EA5E9?style=flat-square" alt="AstrBot ≥ 4.29.0"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-%E2%89%A53.12-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python ≥ 3.12"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-AGPL--3.0-64748B?style=flat-square" alt="License: AGPL-3.0"></a>
</p>

<p align="center">
  <a href="README.md">简体中文</a> · <strong>English</strong>
</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> ·
  <a href="#natural-language-usage">Natural-Language Usage</a> ·
  <a href="#security-and-consent-flow">Security & Consent</a> ·
  <a href="#plugin-settings">Plugin Settings</a> ·
  <a href="#multi-model-adaptation">Multi-Model Support</a> ·
  <a href="#faq">FAQ</a>
</p>

---

This plugin bridges [`cua-driver`](https://github.com/trycua/cua) into a locally running AstrBot instance over MCP (`stdio`), complementing AstrBot's built-in `local` runtime (shell, Python, and filesystem tools). **No slash commands are required**: once enabled, WebChat administrators can ask the agent to inspect or operate desktop apps directly in natural language, gated by interactive WebChat per-app approval cards.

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

### 2. Configure AstrBot and the plugin

1. Install and enable this plugin, then turn on `enabled` in plugin settings (disabled by default).
2. Select a vision + tool-calling model in AstrBot (`deepseek-flash` / `DeepSeek-V4.1-Flash` recommended first). If `modalities` is configured on the provider, make sure `image` is included.
3. Optionally set `computer_use_runtime` to `local` in AstrBot settings if you also want local shell and file tools.
4. Open **WebChat** as an administrator and ask the agent in plain language to perform desktop tasks.

## Natural-language usage

No slash commands needed—the LLM selects the appropriate tools automatically, and your first interaction with any untrusted app raises a confirmation card in WebChat:

* **Operate desktop apps**: *"List open windows and add a note in Notes reminding me about the 9am meeting."*
* **Check permissions and status**: *"Check if cua-driver and macOS permissions are ready."* (calls `cu_control(action="status")`)
* **Revoke trust for an app**: *"Revoke session trust for Notes."* (calls `cu_control(action="untrust_app", app_name="Notes")`)
* **Stop desktop control**: *"Stop local desktop control and close the driver."* (calls `cu_control(action="stop")`; you can also call the plugin Web API `/astrbot_plugin_computer_use/stop`)

> [!NOTE]
> For safety, **app trust (`approve_app`) can only be granted by a human clicking the WebChat approval card or via `preapproved_apps` in settings**—the LLM cannot add apps to its own trust list.

## Security and consent flow

Inspired by DeepSeek Harness's layered guardrails, the plugin enforces 4 gates:

1. **WebChat + Admin Only**: All 7 desktop tools are stripped from LLM requests on non-WebChat platforms and non-admin callers, and rejected again at tool execution time.
2. **Off by Default**: The `enabled` master switch defaults to `false`.
3. **Hard Blocklist**: Sensitive applications (password managers, Keychain Access, System Settings, etc.) are denied immediately without raising an approval card.
4. **Interactive Per-App Approval Cards**: First interaction with an untrusted app or desktop-wide scope pauses the tool call and renders an interactive WebChat card (**Allow once** / **Trust app in session** / **Deny**), timing out safely if unconfirmed. Actions are recorded to `data/plugin_data/astrbot_plugin_computer_use/audit.jsonl` without writing screenshot binaries and with typed text redacted.

## Plugin settings

| Setting | Default | Description |
| --- | --- | --- |
| `enabled` | `false` | Master switch (disabled by default). |
| `approval_timeout_seconds` | `60` | Timeout in seconds waiting for an approval card click. |
| `require_app_approval` | `true` | Require interactive WebChat approval per untrusted app. |
| `cua_driver_command` | *(empty)* | Optional path to `cua-driver`; auto-discovered when blank. |
| `model_profile` | `deepseek` | Active model profile (`deepseek`, `generic`, `claude`, `gemini`). |
| `coordinate_mode` | `auto` | Coordinate mode (`auto`, `image_pixels`, `normalized_1000`). |
| `screenshot_max_edge` | `1280` | Pre-scale max edge to avoid double-resizing drift in AstrBot. |
| `send_screenshot_to_chat` | `true` | Also send observation screenshots to WebChat for live supervision. |
| `blocked_apps` | password managers / settings | Applications always blocked from AI control. |
| `preapproved_apps` | `[]` | Applications allowed without prompting. |
| `chat_language` | `auto` | Language for tool notices and fallback messages (`auto`, `zh-CN`, `en-US`). |

## Multi-model adaptation

The plugin exposes 7 focused tools (`cu_control`, `cu_list_windows`, `cu_observe`, `cu_click`, `cu_type`, `cu_scroll_drag`, `cu_window_action`), preferring Accessibility `element_token` + background delivery and falling back to screenshot coordinates on custom/canvas UIs.

* **DeepSeek (first-class default)**: Tuned for `DeepSeek-V4.1-Flash` using `image_pixels` coordinates and AX-first guidance.
* **Extensible profiles**: Switch `model_profile` (e.g. `gemini` defaults to `normalized_1000` 0–1000 grids; `claude` / `generic` use `image_pixels`) or add new profiles in `src/model_profile.py` without changing the driver or security layer.

## FAQ

### `cua-driver` not found?

Verify installation and ensure `~/.local/bin/cua-driver` or `/Applications/CuaDriver.app/Contents/MacOS/cua-driver` is executable, or set `cua_driver_command` explicitly in plugin settings.

### Blank screenshots or clicks ignored on macOS?

Check `cua-driver permissions status --json`. If `accessibility` or `screen_recording` is `false`, run `cua-driver permissions grant`, enable both toggles in System Settings, and restart AstrBot.

### Why doesn't it steal focus from WebChat?

`cua-driver` defaults to `delivery_mode="background"` and Accessibility `element_token` actions, keeping your WebChat browser focused while operating target windows in the background.

## Security and disclaimer

- **Local trusted environments only**: Never expose an AstrBot Dashboard with this plugin enabled on a public network without HTTPS, VPN, or SSH tunneling.
- **Audit trail**: All permission checks and tool executions are appended to `data/plugin_data/astrbot_plugin_computer_use/audit.jsonl`.

Architecture informed by [trycua/cua](https://github.com/trycua/cua) and [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness). Licensed under [AGPL-3.0](LICENSE).
