# PoE2 Advisor Roadmap

**Current release:** `v0.5.3` (2026-12-25)  
**Platform:** Windows 10/11 desktop companion (Python 3.12 + WebView2 / `pywebview`, Inno Setup installer)  
**CI & Tests:** 57 unit tests (`tests/test_core.py`) + Playwright E2E UI test (`tests/test_ui_e2e.py`, Linux CI) + Windows smoke test & silent installer verification (`.github/workflows/ci.yml`, `release.yml`).

> **How to maintain this file**
> - Update `ROADMAP.md` in **every** feature PR or release commit.
> - Check off finished items (`- [x]`) and move shipped versions under **Completed Milestones** with the release date.
> - Record newly discovered bugs, PoE2 patch changes, or technical debt directly under the next relevant milestone.
> - See [AGENTS.md](AGENTS.md) for the release/version-bump checklist and engineering guardrails.

---

## Upcoming Milestones

### `v0.6.0` — PoE2 Accuracy: Smart Price Check, Economy & Build Mechanics

Focus: accurate endgame valuation and deeper build/gear analysis for Path of Exile 2.

- [ ] **Fix & expand `trade.py` Price Check filters**
  - Add missing `"spirit"` stat mapping to `STAT_IDS` in `poe2advisor/trade.py` (currently referenced in `_PRICE_CHECK_STAT_ORDER` but silently skipped).
  - Expand `price_check_item()` to filter via `trade_stats.json` and `equipment_filters`: Weapon DPS (`pdps` / `edps` / total DPS), `+Level of all ... Skills`, Cast/Attack Speed, Crit Chance / Crit Damage Bonus, `% Spell / Minion Damage`, Item Rarity, `Corrupted`, and Item Level.
- [ ] **Interactive Price Check controls (Compare tab)**
  - Add mod filter checkboxes and a floor threshold selector (`70%` / `80%` / `90%`) in `poe2advisor/web/` so users can re-run Price Check with custom criteria.
- [ ] **Cached economy rates & price-fixer protection**
  - Integrate a cached market feed (e.g., `poe2scout` / `poe.ninja` PoE2) for instant pricing of Currency, Uniques, Runes, Soul Cores, Omens, and Fragments without hammering the official Trade API.
  - Use trimmed-median filtering (drop cheapest 1–2 outlier listings) and display listing age for Trade API estimates.
- [ ] **Runes & empty socket checks**
  - Use already-parsed `item.sockets` (`poe2advisor/items.py`) to warn on empty sockets on equipped gear (`poe2advisor/analysis.py`) and account for/separate socketed runes during gear comparison (`poe2advisor/compare.py`).
- [ ] **Weapon Set I / II support**
  - Stop skipping `Swap` weapon slots in `poe2advisor/pob.py` and extend manual/OAuth/compare flows to inspect both weapon sets.
- [ ] **Dynamic defence thresholds & skill-link checks**
  - Respect `+Max Res` instead of hardcoded `RES_CAP = 75` in `poe2advisor/analysis.py`.
  - Improve endgame expected `Life + ES` pool scaling formula for high-level characters.
  - Add `SpiritUnreserved` to manual character stats and check main-skill support socket count (2 vs 3–5 via Jeweller's Orbs).
- [ ] **Archetype-aware Trade searches for weapons & offhands**
  - Expand `SLOT_CATEGORY` (`poe2advisor/items.py`) and `_build_slot_search()` (`poe2advisor/trade.py`) beyond armour/accessories to cover Weapons, Shields, Foci, and Quivers tailored to build archetype.
- [ ] **Fresh character delta in ongoing AI chat**
  - In `poe2advisor/app_api.py:send_chat()`, prepend a compact diff summary when character level, stats, or equipped slots change mid-conversation so AI advice stays current.
- [ ] **Unmet requirements vs. verdict**
  - `compare()` can return `up` and `explain.py` can say "equip right now" while a note on the same item says the level/attribute requirement is not met. Unmet requirements should change the verdict or the advice.
- [ ] **Upgrade GitHub Actions off Node.js 20**
  - Bump `actions/checkout`, `actions/setup-python`, `actions/setup-node`, and `actions/upload-artifact` in `.github/workflows/ci.yml` and `.github/workflows/release.yml` to resolve the Node 20 deprecation warning.

---

### `v0.7.0` — In-Game Companion UX

Focus: smoother workflows during long play sessions (strictly GGG ToS read-only).

- [ ] **Windows System Tray integration**
  - Minimize-to-tray, optional start-with-Windows toggle, and quick tray toggles (`Watch Ctrl+C`, `Auto Price Check`, `Overlay`, `Exit`).
- [ ] **Local global hotkeys (ToS-compliant)**
  - Configurable local window/overlay shortcuts (no game automation or macros): toggle main window, pause/resume overlay, dismiss active toast with `Esc`.
- [ ] **`Ctrl+C` Loot History**
  - Keep the last 20–30 copied items on the Compare tab so drops can be reviewed or price-checked after finishing a map.
- [ ] **Overlay customization**
  - Configure toast duration, placement (cursor-anchored vs fixed screen corner), font scale, and opacity.
- [ ] **Complete GGG OAuth 2.1 integration**
  - Bundle the approved public `client_id` once GGG approves registration (one-click sign-in without emailing GGG manually).
  - Extend `poe2advisor/oauth.py:parse_ggg_character()` to detect ascendancy, parse Flasks / Charms / Jewels, and apply campaign resistance penalties.

---

### `v0.8.0` → `v1.0.0` — Architecture, Reliability & Distribution

Focus: long-term maintainability, user diagnostics, and trusted Windows distribution.

- [ ] **Structured rotating logging & diagnostics**
  - Add rotating file logging (`%APPDATA%\PoE2Advisor\logs\app.log`) replacing silent `except Exception: pass` blocks, plus an "Open logs folder" button in Settings.
- [ ] **Codebase modularization & tooling**
  - Split `poe2advisor/app_api.py` (~1.6k LOC) into cohesive service modules (profiles, AI/chat, trade, import, updater).
  - Modularize `poe2advisor/web/app.js` (~1.9k LOC) into focused ES modules (`i18n`, `views/*`, `markdown`, `api`).
  - Extract bilingual item/currency/gem databases from `poe2advisor/explain.py` (~1k LOC) into JSON data files for faster PoE2 patch updates.
  - Split `tests/test_core.py` (~2.3k LOC) by module, add `ruff` linting to `.github/workflows/ci.yml`, and expand Playwright E2E coverage.
- [ ] **Distribution & backup**
  - Open-source code signing (e.g., SignPath Foundation) to remove Windows SmartScreen warnings.
  - Publish to `winget` (`winget install LipkeTiesto.PoE2Advisor`).
  - Profile export/import (`.json` / `.zip`, strictly excluding API keys and OAuth tokens).

---

## Completed Milestones

### `v0.5.3` (2026-12-25)

Graphite UI redesign release (PR #7) and mandatory release workflow documentation.

- [x] **Graphite UI** — New design system in `poe2advisor/web/style.css` (tokens in `:root`, bundled `Inter.woff2` font), redesigned Overview and Compare views, matching palette in `poe2advisor/popup.py`, localized slot names, resistances-after-swap preview, and updated screenshots.
- [x] **Mandatory release rule** — Updated `AGENTS.md` to require a version bump, git tag, and published GitHub Release on every user-facing update so the in-app updater detects new builds.

### `v0.5.2` (2026-12-25)

Reliability fixes, multi-monitor overlay, AI cancellation/streaming, and one-click equip.

- [x] **Per-profile PoB2 / OAuth build persistence** — `profiles.build_snapshot_path`, `save_build_snapshot`, `load_build_snapshot`; `Bridge._load_active_build()` and per-profile `#pob-code` sync; active PoB2/OAuth level-up tracking from `Client.txt`.
- [x] **Instant topbar persistence** — `onchange` handlers on `#league-select`, `#budget-input`, and `#currency-select` call `save_settings()` immediately.
- [x] **Multi-monitor `CompareToast` & live in-overlay price check** — Win32 `MonitorFromPoint` + `GetMonitorInfoW` work-area lookup, negative-coordinate-safe Tkinter geometry (`f"{w}x{h}{x:+d}{y:+d}"`), `update_price()`, and `_compare_seq` race guard to discard stale trade responses.
- [x] **Cancellable LLM, streaming Compare AI & one-click Equip** — `llm.LLMCancelled` + `cancel_event`, `Bridge.cancel_ai()` with chat rollback and generation guards, streaming/retry in `ask_ai_compare()`, `Bridge.equip_last_compare()` backed by `manual.equip_item()`, and UI buttons (`#btn-ai-stop`, `#btn-cmp-ai-stop`, `#btn-cmp-equip`).
- [x] **Win32 single-instance mutex** — `_acquire_single_instance()` / `_release_single_instance()` in `main.py` (skipped during `--smoke-test`, released on close and update exit hook).
- [x] **Fail-closed SHA-256 updater & cache cleanup** — `updater.download_installer()` refuses unverified downloads when `SHA256SUMS.txt` is missing/unreachable and cleans up older cached installers / `.part` files via `_cleanup_old_updates()`.
- [x] **Atomic JSON writes** — `config.atomic_write_text()` (sibling temp file + `flush`/`fsync` + `chmod 0600` before `os.replace`) used across `config.py`, `manual.py`, `goals.py`, and `profiles.py`.
- [x] **Global `[hidden]` CSS fix** — `[hidden] { display: none !important; }` in `poe2advisor/web/style.css` so `.btn-ghost` (`display: inline-flex`) never overrides `hidden`.

### `v0.5.0` / `v0.5.1`

- [x] Universal `Ctrl+C` item/gem/currency explainer (`poe2advisor/explain.py`, UK & EN).
- [x] Smarter gear & weapon comparison (Unique mechanics guard, level/attribute weapon scaling, archetype weights, Boots MS drop protection, unidentified handling, PoE2 1.0 item classes).
- [x] Built-in in-app updater with SHA-256 verification and Inno Setup installer launch (`poe2advisor/updater.py`).
- [x] UTF-8 decoding fix for LLM SSE/HTTP responses missing `charset` headers (`v0.5.1`).

### `v0.4.0`

- [x] Real-time AI token streaming (Gemini, OpenAI, Anthropic, Ollama) and transient retry/backoff.
- [x] Market Price Check & official PoE2 Trade search integration (`poe2advisor/trade.py`).
- [x] Multi-character profiles and persistent chat history (`poe2advisor/profiles.py`).
- [x] Prioritized Goals checklist (`poe2advisor/goals.py`) and party-safe `Client.txt` level tracking (`poe2advisor/client_log.py`).
- [x] One-click Windows Inno Setup installer (`installer/PoE2Advisor.iss`), Playwright E2E tests, and GitHub Actions CI/Release pipeline.
