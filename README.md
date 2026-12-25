# PoE2 Advisor v0.5.0

A Windows desktop companion (dark UI built on WebView2, English & Ukrainian) for **Path of Exile 2**. Press `Ctrl+C` on any item or gem in-game to see what it is, where to use it, and how it compares to your equipped gear without stealing focus — plus live market Price Check, PoE2 Trade search links, streaming AI build advice with upgrade goals, multi-character profiles, and one-click in-app updates.

## Getting Started

1. Download **`PoE2Advisor-Setup-v0.5.0.exe`** from [GitHub Releases](https://github.com/LipkeTiesto/poe2-advisor/releases/latest).
2. Run it (**Next → Install → Finish**) — per-user install (`%LOCALAPPDATA%\Programs\PoE2Advisor`) with no Python or administrator rights required. The wizard supports English and Ukrainian, creates Start Menu and optional Desktop shortcuts, and supports clean in-place upgrades and standard Windows uninstall.

Settings, encrypted API keys, and character profiles are stored locally in `%APPDATA%\PoE2Advisor\`.

See the **[Full Installation & Setup Guide](docs/INSTALL.md)** for Windows SmartScreen / SHA-256 verification, AI provider setup, troubleshooting, and updating.

## Screenshots

| Overview & Goals | Item Compare & Price Check |
| --- | --- |
| ![PoE2 Advisor Overview](docs/screenshots/overview.png) | ![PoE2 Advisor Compare and Price Check](docs/screenshots/compare.png) |

## What's New in v0.5.0

- **Universal `Ctrl+C` Item & Gem Explainer:** press `Ctrl+C` on **any** PoE2 item — Skill, Support, and Uncut Gems, Currency, Runes/Soul Cores/Augments, Omens, Jewels, Waystones (with map hazard warnings), Atlas Tablets, Trial keys/relics, Boss Fragments, Flasks/Charms, and Gear — to instantly see **"What it is"** and **"Where to use it now"** in both the in-game overlay toast and the **Compare** tab (Ukrainian & English).
- **Smarter Gear & Weapon Comparison:** flags Uniques with special or unmodelled mechanics (`Grants Skill`, e.g., *Agnar*) as `⚠ Unique mechanics — verify with AI` instead of false "Upgrade" verdicts; adds level- and attribute-scaled weapon DPS, archetype-aware stat weights (`attack`, `spell`, `minion`, `hybrid`), weapon-class mismatch warnings, unidentified item handling, attribute/level requirement checks, Boots Movement Speed drop protection, and PoE2 1.0 item classes (`Tower Shields`, `Crest Shields`, `Targes`, `Traps`).
- **Built-In In-App Updater:** check for updates manually under **Settings → Updates** (or click the green titlebar badge when a newer version is available), read release notes, and click **Update now** to download the installer with a live progress bar, automatically verify its SHA-256 hash against `SHA256SUMS.txt`, and launch the setup wizard directly from inside the app.

## Key Features

- **In-game `Ctrl+C` overlay (no focus steal):** runs on top of PoE2 in **Windowed Fullscreen** mode for instant explanations, equipped-slot comparisons with stat diffs, live **Price check**, and **Ask AI**.
- **Market Price Check & PoE2 Trade:** price-check Uniques, Rares (80% key-stat floor), Jewels, and Gems straight from `Ctrl+C` (with optional **Auto price-check on Ctrl+C** in **Settings**), plus automated PoE2 Trade search recommendations for your weakest gear slots within your league and budget.
- **Streaming AI Build Advice & Upgrade Goals:** real-time token streaming (Gemini, OpenAI, Anthropic, or local Ollama), persistent per-character chat with **Clear chat**, automatic retry with backoff on transient API errors (**↻ Retry** / **Edit in input**), and a prioritized `P1/P2/P3` **Goals** checklist with quick **Trade** links.
- **Multi-Character Profiles & `Client.txt` Level Tracking:** create, switch, and delete isolated character profiles with separate gear, stats, goals, and chat history, plus automatic level-up detection from PoE2's `Client.txt` (Steam or Standalone, ignoring party members).
- **Bilingual Interface:** instant switching between **Українська** and **English** in **Settings**.

## 3 Ways to Import a Character

### 1. Straight from the Game — No PoB2 (`Ctrl+C` + Screenshot)
1. Open **Import** → **In-game (Ctrl+C + Screenshot)**.
2. Enable **Auto-collect gear via Ctrl+C**, switch to PoE2, and press `Ctrl+C` on each equipped item (works for gems too). Turn auto-collect off once done so future `Ctrl+C` presses compare/explain drops instead of replacing your gear.
3. Take a screenshot of your Character (`C`) or Skills (`G`) panel with `Win+Shift+S` and press `Ctrl+V` on the **Import** tab (or click **Paste screenshot from clipboard**). AI fills in Life, ES, Mana, Spirit, DPS, resistances, attributes, and skills — or edit the 14 Core Stats manually.
4. *(Optional)* Bind your character name under **Auto level-up from Client.txt** to track level-ups automatically.

### 2. Path of Exile (OAuth 2.1)
1. Under **Import** → **Path of Exile (OAuth)**, click **Copy email** to grab the ready-to-send template for `oauth@grindinggear.com` and request a `client_id`.
2. Paste your `client_id`, click **Save** → **Sign in with Path of Exile** (browser PKCE loopback), and import characters, gear, gems, and passives in one click.

### 3. Path of Building 2 Code
Paste a PoB2 build code or `pobb.in` link under **Import** → **PoB2 Code** for the most accurate DPS/EHP numbers and full passive tree.

## AI Setup (Optional)

`Ctrl+C` item explanations, gear comparison, rule-based checks, price checks, and trade links work without an API key. Configuring an AI provider unlocks deep build analysis, screenshot parsing, chat, and AI-generated goals.

1. Click **Settings** (bottom-left).
2. Choose a provider: **Google Gemini** (free tier via [Google AI Studio](https://aistudio.google.com/apikey), default `gemini-3.5-flash-lite`), **OpenAI** (`gpt-6-luna`), **Anthropic** (`claude-sonnet-5-6`), or local **Ollama** (`http://localhost:11434`, `llama3.1`, no API key needed).
3. Use **List** to fetch currently available models if needed, then click **Test** → **Save**.

## Updating

When a new GitHub Release is published, a green pill (`↑ vX.Y.Z`) appears in the titlebar. Click it — or go to **Settings → Updates → Check for updates** — to view the release notes and click **Update now**. The app downloads `PoE2Advisor-Setup-vX.Y.Z.exe` from GitHub Releases, verifies its SHA-256 checksum against `SHA256SUMS.txt`, and launches the installer over your existing installation while preserving all settings, profiles, goals, and chat history in `%APPDATA%\PoE2Advisor\`.

## Building from Source & Tests

Requires Python 3.12+ (plus [Inno Setup](https://jrsoftware.org/isinfo.php) to build the Windows installer):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py         # Run from source
.\build_installer.ps1                      # Build Windows Installer (requires Inno Setup)
```

Run tests and smoke test:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe main.py --smoke-test
```

## Security & Windows SmartScreen

- Releases publish **`PoE2Advisor-Setup-vX.Y.Z.exe`** and **`SHA256SUMS.txt`**, built automatically from source by GitHub Actions. Verify locally in PowerShell (the in-app updater also verifies SHA-256 automatically):
  ```powershell
  Get-FileHash PoE2Advisor-Setup-v0.5.0.exe -Algorithm SHA256
  ```
- Because the installer is currently unsigned, Windows SmartScreen may show a warning on first launch (**More info → Run anyway**). You can also build it from source with `.\build_installer.ps1`.
- API keys and OAuth tokens are encrypted locally via Windows DPAPI in `%APPDATA%\PoE2Advisor\config.json` and are only sent directly to your configured AI provider or Path of Exile API endpoints.

## License & Disclaimer

Released under the [MIT License](LICENSE).

PoE2 Advisor is an independent fan-made project and is not affiliated with, endorsed, or sponsored by Grinding Gear Games.
