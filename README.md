# PoE2 Advisor v0.4

A Windows desktop application (clean dark UI built on WebView2) that analyzes your **Path of Exile 2** character, gives AI build advice, generates links to the official trade site, and compares items straight from the game via `Ctrl+C` without stealing focus.

## Getting Started

1. Download **`PoE2Advisor-Setup-vX.Y.Z.exe`** from [GitHub Releases](https://github.com/LipkeTiesto/poe2-advisor/releases/latest).
2. Run it (**Next → Install → Finish**) — no Python or administrator rights required. It adds Start Menu and Desktop shortcuts and supports clean in-place upgrades and uninstall. *(A portable single-file `PoE2Advisor-Portable-vX.Y.Z.exe` is also available.)*

Settings, API keys, and your imported characters are stored locally in `%APPDATA%\PoE2Advisor\`.

See the **[Full Installation & Setup Guide](docs/INSTALL.md)** for Windows SmartScreen / SHA-256 verification, AI provider setup, troubleshooting, and updating.

## Screenshots

| Overview & Goals | Item Compare & Price Check |
| --- | --- |
| ![PoE2 Advisor Overview](docs/screenshots/overview.png) | ![PoE2 Advisor Compare and Price Check](docs/screenshots/compare.png) |

## What's New in v0.4
- **Live AI streaming & persistent chat:** AI replies stream token-by-token (SSE/NDJSON for Gemini, OpenAI, Anthropic, and Ollama) and chat history persists per character across restarts, with a **Clear chat** button.
- **Price Check on `Ctrl+C`:** check estimated market prices for dropped uniques and rares (80% key-stat floor) directly on the **Compare** tab (plus optional auto price-check in **Settings**).
- **Multi-character profiles:** create, switch, and delete isolated character profiles with their own gear, stats, goals, and chat history (with `Client.txt` level-up tracking across saved profiles).
- **Auto-update badge & automated `.exe` releases:** silent check against GitHub Releases shows a clickable titlebar pill when a newer version is available; tagged pushes automatically build, smoke-test, and publish `PoE2Advisor.exe` with SHA-256 checksums.
- **Hardened security & CI:** Windows DPAPI encryption for API keys/OAuth tokens, masked keys in Settings, weapon DPS & PoE2 mod parsing fixes, and Linux/Windows CI including headless Playwright E2E tests.

## What's New in v0.3
- **Upgrade Goals (checklist):** dedicated **Goals** tab and a **Top priorities now** panel on **Overview**. The AI automatically builds a prioritized list (`P1/P2/P3`) with quick **Trade** links; you can check off completed items and add your own goals.
- **Auto level-up from `Client.txt`:** the app automatically locates PoE2's log file (including Steam libraries on any drive) and updates only your character's level (ignoring party members).
- **AI chat resilience:** on AI server lag/overload (429/5xx/timeout), the app automatically retries up to 3 times with backoff, never loses your prompt, and provides **↻ Retry** and **Edit in input** buttons.

## 3 Ways to Import a Character

### 1. Straight from the Game — No PoB2 (`Ctrl+C` + Screenshot)
1. Open **Import** → **In-game (Ctrl+C + Screenshot)**.
2. Enable **Auto-collect gear via Ctrl+C**, switch to PoE2, and press `Ctrl+C` on each of your equipped items (works for gems too). The app automatically places each item into the right slot.
3. Take a screenshot of the character (`C`) or skills (`G`) panel with `Win+Shift+S` and press `Ctrl+V` on the **Import** tab (or click **Paste screenshot from clipboard**). The AI automatically fills in Life, ES, DPS, resistances, and skills.

### 2. Automatically via Path of Exile (OAuth 2.1)
1. Under **Import** → **Path of Exile (OAuth)**, there is a ready-to-send email template for `oauth@grindinggear.com` — click **Copy email** and send it to GGG.
2. Once you receive your `client_id`, paste it in the same tab and click **Save** → **Sign in with Path of Exile**.
3. From there, your character, gear, gems, and passives load in one click without PoB2.

### 3. Path of Building 2 Code (Fallback)
Paste a PoB2 build code or `pobb.in` link under **Import** → **PoB2 Code** for the most accurate DPS/EHP numbers and the full passive tree.

## AI Setup

1. Click **Settings** (bottom-left).
2. Choose a provider: **Google Gemini** (free tier via [Google AI Studio](https://aistudio.google.com/apikey)), **OpenAI**, **Anthropic**, or local **Ollama** (no API key needed).
3. Click **Test** → **Save**.

## Comparing Items (`Ctrl+C`)

While playing (use **Windowed Fullscreen** so the overlay popup can render above the game), hover over any dropped item and press `Ctrl+C`. A compact dark toast with a verdict and stat diff appears over the game **without stealing focus**. On the **Compare** tab, you can click **Price check** (or enable **Auto price-check on Ctrl+C** in **Settings**) and **Ask AI** for a detailed verdict.

## Building from Source

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\build_installer.ps1   # Windows Installer (requires Inno Setup)
.\build_exe.ps1         # Portable single-file .exe
```

## Tests

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
```

## Security & Windows SmartScreen

- Release binaries are built automatically from source by GitHub Actions and published with `SHA256SUMS.txt`. Verify locally with:
  ```powershell
  Get-FileHash PoE2Advisor-Setup-vX.Y.Z.exe -Algorithm SHA256
  ```
- Because the executable is currently unsigned, Windows SmartScreen may show a warning on first launch (**More info → Run anyway**). You can also build it yourself from source using the commands above.
- API keys and OAuth tokens are encrypted locally via Windows DPAPI in `%APPDATA%\PoE2Advisor\config.json` and are only sent directly to your configured AI provider or Path of Exile API endpoints.

## License & Disclaimer

Released under the [MIT License](LICENSE).

PoE2 Advisor is an independent fan-made project and is not affiliated with, endorsed, or sponsored by Grinding Gear Games.
