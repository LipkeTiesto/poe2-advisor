# PoE2 Advisor v1.0.0

A Windows desktop companion (dark UI built on WebView2, English & Ukrainian) for **Path of Exile 2**. Press `Ctrl+C` on any item or gem in-game to see what it is, where to use it, and how it compares to your equipped gear without stealing focus — plus live market Price Check, cached economy rates, interactive Passive Skill Tree with manual node editing, PoE2 Trade search links, streaming AI build advice with upgrade goals, multi-character profiles with secret-free backup/restore, rotating diagnostics logs, system tray, local global hotkeys, overlay customization, and one-click in-app updates.

## Getting Started

1. Download **`PoE2Advisor-Setup-v1.0.0.exe`** from [GitHub Releases](https://github.com/LipkeTiesto/poe2-advisor/releases/latest).
2. Run it (**Next → Install → Finish**) — per-user install (`%LOCALAPPDATA%\Programs\PoE2Advisor`) with no Python or administrator rights required. The wizard supports English and Ukrainian, creates Start Menu and optional Desktop shortcuts, and supports clean in-place upgrades and standard Windows uninstall.

Settings, encrypted API keys, and character profiles are stored locally in `%APPDATA%\PoE2Advisor\` (or `%LOCALAPPDATA%\Packages\<PackageFamilyName>\LocalState\PoE2Advisor\` for the Microsoft Store MSIX edition).

See the **[Full Installation & Setup Guide](docs/INSTALL.md)** for Windows SmartScreen / SHA-256 verification, AI provider setup, troubleshooting, and updating.

## Screenshots

| Overview & Goals | Item Compare & Price Check |
| --- | --- |
| ![PoE2 Advisor Overview](docs/screenshots/overview.png) | ![PoE2 Advisor Compare and Price Check](docs/screenshots/compare.png) |

## What's New in v1.0

- **Microsoft Store-Ready MSIX Identity & Versioning (`v1.0.0`):** wired the Partner Center Product Identity (`LipkeTiesto.PoE2Advisor`) into GitHub Actions release builds, enforced Store-compliant `Major >= 1` MSIX versioning (`1.0.0.0`) in `build_msix.ps1`, switched manifest token replacement to literal `.Replace()`, and updated [docs/MICROSOFT_STORE.md](docs/MICROSOFT_STORE.md) with the free onboarding URL (`storedeveloper.microsoft.com`) and artifact extraction notes.

## What's New in v0.8

- **Microsoft Store MSIX Readiness & Build Provenance (`v0.8.1`):** added MSIX package detection (`poe2advisor/msix.py`) with unvirtualized `LocalState` storage, Store-compliant update/startup handling, automated Windows SDK `.msix` packaging (`build_msix.ps1`, `docs/MICROSOFT_STORE.md`), PE version metadata on both `PoE2Advisor.exe` and the setup installer, GitHub SLSA build provenance attestations (`actions/attest-build-provenance`), [PRIVACY.md](PRIVACY.md), [SECURITY.md](SECURITY.md), and removed the outdated GGG OAuth email template card from the UI.
- **Rotating Diagnostics Logs (`v0.8.0`):** logs are written to `%APPDATA%\PoE2Advisor\logs\app.log` with automatic rotation, secret redaction (`API keys`, `DPAPI` blobs, `Bearer`/OAuth tokens), uncaught exception hooks, and an **Open logs folder** button in **Settings**.
- **Secret-Free Profile Export / Import (`v0.8.0`):** export a single character profile (`.json`) or back up all profiles (`.zip`) from **Settings → Backup & Diagnostics** — strictly excluding API keys and OAuth tokens, and always importing as fresh profile(s) without overwriting existing data.
- **Modular Architecture & Quality Gates (`v0.8.0`):** split the backend `Bridge` into cohesive services (`poe2advisor/services/`), modularized the frontend into ES modules (`poe2advisor/web/js/`), extracted bilingual explainer databases to JSON (`poe2advisor/data/`), split unit tests by module, and added `ruff` linting to CI.

## What's New in v0.7

- **In-Game Companion UX (`v0.7.3`):** minimize-to-tray with quick toggles (`Watch Ctrl+C`, `Overlay`, `Auto Price Check`, `Exit`) and optional **Start with Windows**, ToS-compliant local global hotkeys (`Alt+Shift+P` window toggle, `Alt+Shift+O` overlay toggle, passive `Esc` dismiss), and **Overlay customization** (duration, cursor/corner placement, font scale, opacity, and live **Preview**).
- **`Ctrl+C` loot history (`v0.7.1`):** the **Compare** tab keeps the last 30 copied items with their verdict and price, so you can review drops after a map.
- **Updates without the setup wizard:** click **Update now** and the app downloads the verified update, closes, updates itself in place, and reopens. (`v0.6.4` and older show the wizard one last time.)
- **Native window controls:** drag, resize, Snap, and double-click maximize work like in any Windows app.
- **Uncluttered AI Advice:** the passive route panel now lives only on the **Passives** tab; the chat keeps a one-line link to it.
- **Core fixes:** correct `poe.ninja` fallback prices, PoB rolled ranges, AI stream error handling, clean chat after importing another character, no crash on exit, and more — see [ROADMAP.md](ROADMAP.md).

## What's New in v0.6

- **Interactive Passive Skill Tree Tab (`Passives`):** pan/zoom canvas viewer showing allocated nodes, Keystones, Ascendancy, Notables, and nearby reachable notables. Add or toggle nodes manually (with optional **Auto-path on click** via BFS shortest path) while GGG OAuth is unavailable, search by name or stat, inspect aggregated tree stat bonuses, and persist everything per profile into rule checks and AI prompts.
- **Smart Price Check & Interactive Controls:** added missing `Spirit` stat mapping and expanded filters for Weapon DPS (`pdps`/`edps`/`dps`), `+Level of all ... Skills`, Cast/Attack Speed, Crit, `% Spell/Minion Damage`, Rarity, `ilvl`, and `Corrupted`. Pick a **70% / 80% / 90%** stat floor and toggle mod filter chips directly in the Compare tab to re-check prices on demand.
- **Cached Economy Rates & Price-Fixer Protection:** instant cached pricing via `poe2scout` (with `poe.ninja` fallback) for Currency, Uniques, Runes, Soul Cores, Omens, and Fragments, plus seller deduplication, trimmed-median outlier dropping, and median listing age for Trade API queries.
- **Runes, Empty Sockets & Weapon Set I/II:** warns on empty sockets on equipped gear, separates socketed runes during gear comparison, stops skipping `Swap` weapons in PoB2/OAuth builds, and adds a **Set I / Set II** toggle in Overview.
- **Dynamic Defences, Archetype Trade & AI Freshness:** respects `+Max Res` instead of hardcoded `75%`, scales endgame expected `Life + ES`, adds `SpiritUnreserved` to manual stats, checks main-skill support socket counts, builds archetype-aware Weapon/Offhand Trade searches, flags unmet level/attribute requirements as `Upgrade (req!)`, and prepends a compact character delta to ongoing AI chat turns when stats/gear change.

## Key Features

- **In-game `Ctrl+C` overlay (no focus steal):** runs on top of PoE2 in **Windowed Fullscreen** mode for instant explanations, equipped-slot comparisons with stat diffs, live **Price check**, and **Ask AI**.
- **Market Price Check & PoE2 Trade:** price-check Uniques, Currency, Runes, Rares (interactive 70/80/90% floor & filter chips), Jewels, and Gems straight from `Ctrl+C` (with optional **Auto price-check on Ctrl+C** in **Settings**), plus archetype-aware PoE2 Trade search recommendations for your weakest gear slots within your league and budget.
- **Streaming AI Build Advice & Upgrade Goals:** real-time token streaming (Gemini, OpenAI, Anthropic, or local Ollama), persistent per-character chat with live character delta updates and **Clear chat**, automatic retry with backoff on transient API errors (**↻ Retry** / **Edit in input**), and a prioritized `P1/P2/P3` **Goals** checklist with quick **Trade** links.
- **Multi-Character Profiles & `Client.txt` Level Tracking:** create, switch, and delete isolated character profiles with separate gear, stats, passive nodes, goals, and chat history, plus automatic level-up detection from PoE2's `Client.txt` (Steam or Standalone, ignoring party members).
- **Bilingual Interface:** instant switching between **Українська** and **English** in **Settings**.

## 3 Ways to Import a Character

### 1. Straight from the Game — No PoB2 (`Ctrl+C` + Screenshot)
1. Open **Import** → **In-game (Ctrl+C + Screenshot)**.
2. Enable **Auto-collect gear via Ctrl+C**, switch to PoE2, and press `Ctrl+C` on each equipped item (works for gems too). Turn auto-collect off once done so future `Ctrl+C` presses compare/explain drops instead of replacing your gear.
3. Take a screenshot of your Character (`C`) or Skills (`G`) panel with `Win+Shift+S` and press `Ctrl+V` on the **Import** tab (or click **Paste screenshot from clipboard**). AI fills in Life, ES, Mana, Spirit, DPS, resistances, attributes, and skills — or edit the 15 Core Stats manually and pick passive nodes on the **Passives** tab.
4. *(Optional)* Bind your character name under **Auto level-up from Client.txt** to track level-ups automatically.

### 2. Path of Building 2 Code
Paste a PoB2 build code or `pobb.in` link under **Import** → **PoB2 Code** for the most accurate DPS/EHP numbers and full passive tree.

### 3. Path of Exile (OAuth 2.1 — if you already have a `client_id`)
If you already have an approved GGG OAuth `client_id`, enter it under **Import** → **Path of Exile (OAuth)**, click **Save** → **Sign in with Path of Exile** (browser PKCE loopback), and import characters, gear, gems, and passives in one click. *(New GGG OAuth app registrations are currently closed.)*

## AI Setup (Optional)

`Ctrl+C` item explanations, gear comparison, rule-based checks, price checks, and trade links work without an API key. Configuring an AI provider unlocks deep build analysis, screenshot parsing, chat, and AI-generated goals.

1. Click **Settings** (bottom-left).
2. Choose a provider: **Google Gemini** (free tier via [Google AI Studio](https://aistudio.google.com/apikey), default `gemini-3.5-flash-lite`), **OpenAI** (`gpt-6-luna`), **Anthropic** (`claude-sonnet-5-6`), or local **Ollama** (`http://localhost:11434`, `llama3.1`, no API key needed).
3. Use **List** to fetch currently available models if needed, then click **Test** → **Save**.

## Updating

When a new GitHub Release is published, a green pill (`↑ vX.Y.Z`) appears in the titlebar. Click it — or go to **Settings → Updates → Check for updates** — to view the release notes and click **Update now**. The app downloads `PoE2Advisor-Setup-vX.Y.Z.exe` from GitHub Releases, verifies its SHA-256 checksum against `SHA256SUMS.txt`, then closes, updates itself in place without a setup wizard, and reopens — preserving all settings, profiles, goals, and chat history in `%APPDATA%\PoE2Advisor\`. *(In the Microsoft Store edition, updates are handled automatically by Microsoft Store.)*

## Building from Source & Tests

Requires Python 3.12+ (plus [Inno Setup](https://jrsoftware.org/isinfo.php) to build the Windows installer, or Windows 10/11 SDK to build the `.msix` package):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py         # Run from source
.\build_installer.ps1                      # Build Windows Installer (requires Inno Setup)
.\build_msix.ps1                           # Build Store-ready MSIX package (requires Windows SDK)
```

Run tests and smoke test:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe main.py --smoke-test
```

## Security, Privacy & Windows SmartScreen

- Releases publish **`PoE2Advisor-Setup-vX.Y.Z.exe`** and **`SHA256SUMS.txt`**, built automatically from source by GitHub Actions with SLSA build provenance attestations. Verify locally in PowerShell (the in-app updater also verifies SHA-256 automatically):
  ```powershell
  Get-FileHash PoE2Advisor-Setup-v1.0.0.exe -Algorithm SHA256
  gh attestation verify PoE2Advisor-Setup-v1.0.0.exe --repo LipkeTiesto/poe2-advisor
  ```
- Because the standalone GitHub installer is currently unsigned, Windows SmartScreen may show a warning on first launch (**More info → Run anyway**). The repository also builds a Microsoft Store-ready MSIX package (see [docs/MICROSOFT_STORE.md](docs/MICROSOFT_STORE.md)), which Microsoft signs automatically upon Store publication to eliminate SmartScreen warnings.
- See [PRIVACY.md](PRIVACY.md) and [SECURITY.md](SECURITY.md) for data handling and vulnerability reporting.
- API keys and OAuth tokens are encrypted locally via Windows DPAPI and are only sent directly to your configured AI provider or Path of Exile API endpoints.

## License & Disclaimer

Released under the [MIT License](LICENSE).

PoE2 Advisor is an independent fan-made project and is not affiliated with, endorsed, or sponsored by Grinding Gear Games.
