# Installation & Setup Guide — PoE2 Advisor

This guide walks you through installing, configuring, updating, and troubleshooting **PoE2 Advisor** on Windows.

---

## Requirements

- **OS:** Windows 10 or Windows 11 (64-bit, or Windows 11 on Arm via x64 emulation)
- **WebView2 Runtime:** Built into Windows 11 and modern Windows 10. If the app fails to open a window on an older Windows 10 installation, install the [Microsoft Edge WebView2 Evergreen Bootstrapper](https://developer.microsoft.com/en-us/microsoft-edge/webview2/).
- **Path of Exile 2** running in **Windowed Fullscreen** mode (recommended so the in-game `Ctrl+C` comparison toast can render on top of the game without stealing focus).
- **Optional:** An API key for an AI provider (Google Gemini has a free tier), or a local [Ollama](https://ollama.com/) installation.

---

## Option 1: Windows Installer (Recommended)

No Python, no manual folders, and no administrator prompt required.

1. Download **`PoE2Advisor-Setup-vX.Y.Z.exe`** from [GitHub Releases](https://github.com/LipkeTiesto/poe2-advisor/releases/latest).
2. Double-click the installer and click **Next → Install → Finish**.
   - Wizard supports **English** and **Ukrainian** (auto-detected from Windows).
   - Installs for your user only (`%LOCALAPPDATA%\Programs\PoE2Advisor`) — no UAC admin rights required.
   - Adds a **Start Menu** entry and optional **Desktop** shortcut (checked by default).
   - Launches quickly because files are unpacked once during installation.
   - Because the installer is currently unsigned, **Windows SmartScreen** may show *"Windows protected your PC"* on first run. Click **More info → Run anyway**.
3. *(Optional)* Verify integrity against `SHA256SUMS.txt` from the same release in PowerShell:
   ```powershell
   Get-FileHash .\PoE2Advisor-Setup-vX.Y.Z.exe -Algorithm SHA256
   Get-Content .\SHA256SUMS.txt
   ```

---

## First-Time Setup

### 1. Language & AI Provider

1. Click **Settings** in the bottom-left sidebar.
2. Select **Interface language** (`English` or `Українська`).
3. Pick an **AI provider** and configure the key/model:
   - **Google Gemini (recommended, free tier available):**
     Create a key at [Google AI Studio](https://aistudio.google.com/apikey), paste it into **API key**, and keep the default model (`gemini-3.5-flash-lite`) or click **List** to pick another available model.
   - **OpenAI:** paste your OpenAI API key (default model: `gpt-6-luna`).
   - **Anthropic:** paste your Anthropic API key (default model: `claude-sonnet-5-6`).
   - **Ollama (local / offline, no API key):** install Ollama, pull a model (e.g. `ollama pull llama3.1`), keep **Ollama URL** at `http://localhost:11434`, and set the model name (`llama3.1`).
4. Click **Test** to verify connectivity, then click **Save**.
5. *(Optional)* Configure the checkboxes in **Settings**:
   - **Compare items on Ctrl+C in game** — watches clipboard copies to explain gems, currency, augments, waystones, and other PoE2 items, and updates the **Compare** tab.
   - **Show mini toast over the game (no focus steal)** — displays a dark comparison popup over PoE2.
   - **Auto price-check on Ctrl+C (PoE2 Trade)** — automatically queries PoE2 Trade market estimates whenever you press `Ctrl+C` on an item.
   - **Auto-update character level from Client.txt** — tracks your saved characters' level-ups automatically while ignoring unknown party members.
   - **System tray, global hotkeys & overlay customization** — choose minimize-to-tray and optional **Start with Windows**, rebind the window (`Alt+Shift+P`) and overlay (`Alt+Shift+O`) toggle hotkeys plus passive `Esc` dismiss, and adjust overlay placement (cursor or screen corner), duration, font scale, and opacity with a live **Preview** button.

> **Security note:** API keys and OAuth tokens are encrypted locally with Windows DPAPI inside `%APPDATA%\PoE2Advisor\config.json`. Keys are never embedded in the app or sent anywhere except your selected AI provider endpoint.

### 2. Import Your Character

Open the **Import** tab and choose one of three methods:

- **In-game (`Ctrl+C` + Screenshot) — works immediately without PoB2 or OAuth:**
  1. Turn on **Auto-collect gear via Ctrl+C**.
  2. Switch to PoE2, hover over each equipped item (and gems), and press `Ctrl+C`. Slots populate automatically.
  3. Turn **Auto-collect** off when finished so later `Ctrl+C` presses compare dropped items instead of replacing your gear.
  4. Take a snip (`Win+Shift+S`) of your Character (`C`) or Skills (`G`) panel and press `Ctrl+V` on the **Import** tab (or click **Paste screenshot from clipboard**). AI fills in Life, ES, Mana, Spirit, DPS, resistances, attributes, and skills — you can also edit any of the 14 Core Stats manually.
  5. Click **Refresh** under **Auto level-up from Client.txt** and click your character name to bind automatic level tracking.
- **Path of Building 2 Code (fallback with exact DPS/EHP & full passive tree):**
  1. In PoB2, export your build code (or copy a `pobb.in` link).
  2. Under **Import → PoB2 Code**, click **Paste** → **Import PoB2**.
- **Path of Exile (OAuth 2.1):**
  - If you already have a GGG-approved OAuth `client_id`, enter it under **Import → Path of Exile (OAuth)**, click **Save**, then **Sign in with Path of Exile** (browser loopback PKCE flow) to import characters in one click.
  - A built-in public `client_id` will be bundled once GGG approves the app registration.

### 3. Price Check & Multi-Character Profiles

- **Price Check:** on the **Compare** tab, click **Price check** for any copied item (Uniques/Relics match by name & base type; Rares/Magics match by category and up to 4 key stats at an 80% floor; Jewels and Gems are supported too), or enable **Auto price-check on Ctrl+C** in **Settings**.
- **Multi-Character Profiles:** use the dropdown below the character card in the sidebar to create (`+`), switch, or delete (`×`) separate profiles. Each profile has isolated gear, stats, goals, and persistent AI chat history.

---

## Option 2: Run or Build from Source (Python 3.12+)

Requires **Python 3.12+** and **Git** on Windows (plus [Inno Setup](https://jrsoftware.org/isinfo.php) via `winget install JRSoftware.InnoSetup` if building the installer).

```powershell
git clone https://github.com/LipkeTiesto/poe2-advisor.git
cd poe2-advisor
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Run directly from source:

```powershell
.\.venv\Scripts\python.exe main.py
```

Build the Windows Installer (`dist\installer\PoE2Advisor-Setup-v<version>.exe`):

```powershell
.\build_installer.ps1
```

Verify with automated tests and smoke test:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe main.py --smoke-test
```

---

## Data Storage, Updating & Uninstalling

- **Local data folder:** `%APPDATA%\PoE2Advisor\`
  - `config.json` — settings, DPAPI-encrypted API keys & OAuth tokens
  - `profiles.json` — list of saved character profiles and active profile ID
  - `manual_character.json`, `goals.json`, `chat.json` — default profile data
  - `profiles\<id>\` — additional character profiles
  - `cache\` — cached PoE2 Trade stats and passive tree data
- **Updating:** when a newer GitHub Release is published, a clickable green badge (`↑ vX.Y.Z`) appears in the titlebar. Click it — or open **Settings → Updates → Check for updates** — to inspect the release notes and click **Update now**. The app downloads **`PoE2Advisor-Setup-vX.Y.Z.exe`** from GitHub Releases, automatically verifies its SHA-256 checksum against `SHA256SUMS.txt`, then closes, updates itself in place without any setup window, and reopens a few seconds later — preserving all settings, profiles, goals, and chat history in `%APPDATA%\PoE2Advisor\`. Versions `v0.6.4` and older still open the wizard one last time. Manual download from GitHub Releases also remains supported.
- **Uninstalling:** open **Windows Settings → Apps → Installed apps → PoE2 Advisor → Uninstall**. To also remove all saved data and encrypted keys, delete `%APPDATA%\PoE2Advisor\`.

---

## Troubleshooting

| Problem | Fix |
| --- | --- |
| **In-game `Ctrl+C` toast does not appear over PoE2** | Switch PoE2 Display Mode to **Windowed Fullscreen** (Exclusive Fullscreen blocks overlay popups). Make sure both `Ctrl+C` checkboxes are enabled in **Settings**. |
| **`Ctrl+C` replaces my equipped gear instead of comparing** | Turn off **Auto-collect gear via Ctrl+C** under **Import → In-game** when you finish capturing your equipped items. |
| **`Client.txt not found`** | Check **Settings → Client.txt path** and point it manually to your PoE2 log file:<br>• Steam: `C:\Program Files (x86)\Steam\steamapps\common\Path of Exile 2\logs\Client.txt`<br>• Standalone: `C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2\logs\Client.txt` |
| **AI returns HTTP 404 / "model not found"** | Open **Settings**, click **List** next to **Model** to fetch currently available models for your provider, pick an active model, click **Test** → **Save**. |
| **App fails to start on Windows 10 (WebView2 error)** | Install the [Microsoft Edge WebView2 Runtime](https://developer.microsoft.com/en-us/microsoft-edge/webview2/) and relaunch. |
| **SmartScreen warning on first launch** | Normal for unsigned open-source builds. Verify `SHA256SUMS.txt` from Releases and click **More info → Run anyway**, or build locally with `.\build_installer.ps1`. |

---

*This product isn't affiliated with or endorsed by Grinding Gear Games in any way.*
