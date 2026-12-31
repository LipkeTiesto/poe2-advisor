# Publishing PoE2 Advisor to Microsoft Store (MSIX)

Publishing the MSIX package to **Microsoft Store** removes Windows SmartScreen *"Windows protected your PC"* warnings completely because Microsoft signs Store-distributed MSIX packages at ingestion time — free for individual developers.

---

## 1. Create a Free Individual Developer Account

1. Sign up for an individual Microsoft Store developer account at [Microsoft Store Developer](https://storedeveloper.microsoft.com/) (this is the required entry point for the free individual developer onboarding flow in supported regions).
2. Create a new app under **Apps and games → New product → MSIX or PWA app** and reserve the name **`PoE2 Advisor`**.

## 2. Copy Product Identity Values to GitHub

In Partner Center, open **Product management → Product Identity** and copy these three exact values into **GitHub repository → Settings → Secrets and variables → Actions → Variables**:

| GitHub Variable | Partner Center Field | Example |
| --- | --- | --- |
| `MSIX_IDENTITY_NAME` | `Package/Identity/Name` | `12345LipkeTiesto.PoE2Advisor` |
| `MSIX_PUBLISHER` | `Package/Identity/Publisher` | `CN=XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX` |
| `MSIX_PUBLISHER_DISPLAY_NAME` | `Package/Properties/PublisherDisplayName` | `LipkeTiesto` |
| `MSIX_DISPLAY_NAME` *(optional)* | Display name | `PoE2 Advisor` |

> **Important:** `PublisherDisplayName` and `Publisher` must match Partner Center character-for-character or upload validation will fail. Microsoft Store also requires MSIX package version `Major >= 1` with the fourth segment set to `0` (e.g., `1.0.0.0`), enforced by `build_msix.ps1`.

## 3. Download the Store-Ready Unsigned `.msix`

Every tagged release run (`.github/workflows/release.yml`) automatically builds and attests an unsigned Store-ready package:

1. Open the latest successful **Release** workflow run on GitHub Actions.
2. Download the **`msix-store-package`** artifact (GitHub downloads artifacts as a `.zip` retained for 90 days) and **extract the archive** to get `PoE2Advisor-vX.Y.Z-x64.msix`.
3. In Partner Center, start a submission → **Packages** → upload `PoE2Advisor-vX.Y.Z-x64.msix`.
   - Do **not** self-sign packages uploaded to Partner Center — Microsoft signs them during certification.
   - Note that we intentionally keep the `.msix` out of public GitHub Release assets because Windows App Installer rejects unsigned `.msix` files.

## 4. Required Store Submission Text (Copy-Paste)

### `runFullTrust` Restricted Capability Justification (<500 chars)
```
PoE2 Advisor is a read-only desktop companion for Path of Exile 2 packaged from a Python/WebView2 Win32 executable (PyInstaller). It requires runFullTrust to monitor user-triggered Ctrl+C clipboard copies (displaying a non-focus-stealing overlay), read the user's local PoE2 Client.txt log for level updates, register optional local hotkeys (RegisterHotKey) to toggle the window/overlay, and store settings encrypted with Windows DPAPI. No macros, automation, or game memory reading.
```

### Privacy Policy URL
```
https://github.com/LipkeTiesto/poe2-advisor/blob/main/PRIVACY.md
```

### Store Listing — English (`en-us`)
- **Short description:** Read-only Path of Exile 2 companion with instant `Ctrl+C` item comparison, price check, interactive passive skill tree, and AI build advice.
- **Features:**
  - In-game `Ctrl+C` overlay without stealing focus (Windowed Fullscreen)
  - Equipped gear comparison with stat diffs, resistance caps, and loot history
  - Live Price Check & PoE2 Trade links with price-fixer protection
  - Interactive Passive Skill Tree canvas with search and AI passive routes
  - Optional AI build advice (Gemini, OpenAI, Anthropic, or local Ollama)
  - Multi-character profiles with secret-free backup/restore and DPAPI-encrypted keys
- **Search terms (avoid trademarks/OS tool names):** `path of exile 2`, `poe2`, `build advisor`, `item compare`, `price check`, `passive tree`, `gaming companion`

### Store Listing — Ukrainian (`uk-ua`)
- **Короткий опис:** Read-only компаньйон для Path of Exile 2 із миттєвим порівнянням предметів по `Ctrl+C`, перевіркою цін, інтерактивним деревом пасивок та AI-порадами.
- **Ключові слова:** `path of exile 2`, `poe2`, `порадник`, `порівняння предметів`, `перевірка цін`, `дерево пасивок`, `компаньйон`

### Notes for Certification Reviewers
- Launch the app — no account or API key is required to test the UI, Overview, Import, Passives, Compare, and Settings screens.
- Paste any PoE2 item text (or press `Ctrl+C` on item text) to preview item explanation/comparison.
- To comply with Store Policy 10.2.5, self-update checks and `HKCU\...\Run` startup writes are automatically disabled inside the MSIX package; updates are delivered by Microsoft Store and startup is managed via Windows Startup Apps (`ms-settings:startupapps`).
- Local user data and logs live in `%LOCALAPPDATA%\Packages\<PackageFamilyName>\LocalState\PoE2Advisor\`.

## 5. Local Self-Signed Testing (Optional)

To sideload and test the MSIX package locally on Windows before uploading to Partner Center:

```powershell
.\build_msix.ps1 -SelfSign
```

Install the generated temporary certificate into **Trusted People** (or **Local Machine → Trusted Root**) only while testing, then install `dist\msix\PoE2Advisor-vX.Y.Z-x64.msix`. Confirm that **Settings → Updates** reports *Updates are managed automatically through Microsoft Store* and **Settings → System tray & startup** shows the **Windows Startup ↗** button.

## 6. Bonus: `winget` (`msstore`)

Once the Store submission is published, PoE2 Advisor automatically becomes installable via Windows Package Manager (`winget` `msstore` source) without maintaining a separate `winget-pkgs` PR for the Store edition.
