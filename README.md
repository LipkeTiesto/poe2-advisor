# PoE2 Advisor v0.4

A Windows desktop application (clean dark UI built on WebView2) that analyzes your **Path of Exile 2** character, gives AI build advice, generates links to the official trade site, and compares items straight from the game via `Ctrl+C` without stealing focus.

## Getting Started

Double-click the prebuilt [`dist/PoE2Advisor.exe`](dist/PoE2Advisor.exe). Neither Python nor any extra software is required (it uses Windows' built-in Edge WebView2).

Settings, API keys, and your imported character are stored locally in `%APPDATA%\PoE2Advisor\`.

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
2. Choose a provider (**Google Gemini** offers a free tier) and paste your API key from https://aistudio.google.com/apikey.
3. Click **Test** → **Save**.

## Comparing Items (`Ctrl+C`)

While playing, hover over any dropped item and press `Ctrl+C`. A compact dark toast with a verdict and stat diff appears over the game **without stealing focus**. On the **Compare** tab, you can click **Ask AI** for a detailed verdict.

## Building `.exe` from Source

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\build_exe.ps1
```

## Tests

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
```
