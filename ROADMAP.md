# PoE2 Advisor Roadmap

**Current release:** `v1.0.0` (2026-12-31)  
**Platform:** Windows 10/11 desktop companion (Python 3.12 + WebView2 / `pywebview`, Inno Setup installer & Microsoft Store MSIX)  
**CI & Tests:** 104 unit tests (modular `tests/test_*.py`) + Playwright E2E UI test (`tests/test_ui_e2e.py`, Linux CI) + `ruff` lint + PE metadata, MSIX package & silent installer verification (`.github/workflows/ci.yml`, `release.yml`).

> **How to maintain this file**
> - Update `ROADMAP.md` in **every** feature PR or release commit.
> - Check off finished items (`- [x]`) and move shipped versions under **Completed Milestones** with the release date.
> - Record newly discovered bugs, PoE2 patch changes, or technical debt directly under the next relevant milestone.
> - See [AGENTS.md](AGENTS.md) for the release/version-bump checklist and engineering guardrails.

---

## Upcoming Milestones

### Post-`v1.0.0` — Microsoft Store Publication & `winget`

Focus: completing Microsoft Store review and enabling package-manager installs.

- [ ] **Distribution**
  - Complete Microsoft Partner Center submission for the `v1.0.0` `msix-store-package` artifact (`docs/MICROSOFT_STORE.md`) so Microsoft signs the Store MSIX package automatically and removes Windows SmartScreen warnings.
  - [x] Set GitHub repository variables `MSIX_IDENTITY_NAME`, `MSIX_PUBLISHER`, `MSIX_PUBLISHER_DISPLAY_NAME`, and `MSIX_DISPLAY_NAME` from Partner Center.
  - Verify `winget` (`msstore` source) availability after Store publication (and optionally add standalone manifest if desired).

---

### On Hold — Blocked by External Dependencies

- [ ] **Complete GGG OAuth 2.1 integration** *(paused — GGG new app registrations closed as of 2026-12-29)*
  - **Status:** On 2026-12-29, GGG OAuth Team (`oauth@grindinggear.com`) confirmed that registrations for new OAuth applications are currently closed with no ETA (matching `"We are currently unable to process new applications."` under *Registering your Application* in the [Path of Exile Developer Docs](https://www.pathofexile.com/developer/docs)).
  - **Current path (no OAuth):** All upcoming milestones proceed without GGG OAuth, relying on Path of Building 2 (PoB2) import codes, local `Client.txt` level/class sync, `Ctrl+C` clipboard gear inspection, and the interactive Passive Skill Tree tab. Existing OAuth plumbing in `poe2advisor/oauth.py` remains intact for users with an existing `client_id` or once registrations reopen.
  - **Planned once registrations reopen:** Register and bundle an approved public `client_id` for one-click sign-in, and extend `poe2advisor/oauth.py:parse_ggg_character()` to parse Flasks / Charms / Jewels and apply campaign resistance penalties (ascendancy auto-detection shipped in `v0.6.3`).

---

## Completed Milestones

### `v1.0.0` (2026-12-31)

Microsoft Store-ready `1.0.0.0` MSIX identity and versioning.

- [x] **Partner Center MSIX identity wired into CI/Release** — Configured `MSIX_IDENTITY_NAME` (`LipkeTiesto.PoE2Advisor`), `MSIX_PUBLISHER`, `MSIX_PUBLISHER_DISPLAY_NAME`, and `MSIX_DISPLAY_NAME` as GitHub repository variables, and switched `build_msix.ps1` template substitution from regex `-replace` to literal `.Replace()`.
- [x] **Enforced Microsoft Store `Major >= 1` MSIX versioning** — Added a fail-fast check in `build_msix.ps1` rejecting `0.x.y.0` versions (which Microsoft Store rejects), bumped the app/installer/MSIX version to `1.0.0` / `1.0.0.0`, and updated [docs/MICROSOFT_STORE.md](docs/MICROSOFT_STORE.md) with the `storedeveloper.microsoft.com` free onboarding URL and `.zip` artifact extraction note.

### `v0.8.1` (2026-12-30)

Microsoft Store MSIX packaging & runtime compliance, Windows PE version metadata, SLSA build provenance, and OAuth UI cleanup.

- [x] **Removed obsolete GGG OAuth email template UI card** — Dropped the *"No Client ID yet? Request one from GGG"* card, `#btn-copy-email`, `#oauth-email-tpl`, and related frontend strings/state while keeping backend `oauth.ggg_email_template()` helpers intact.
- [x] **MSIX runtime detection & Store Policy 10.2.5 compliance** (`poe2advisor/msix.py`) — Detects package identity via `GetCurrentPackageFamilyName`, stores data/logs unvirtualized under `%LOCALAPPDATA%\Packages\<PFN>\LocalState\PoE2Advisor\`, skips `SetCurrentProcessExplicitAppUserModelID` and `HKCU\...\Run` writes when packaged, disables self-update checks/downloads inside the Store package, and links startup management to `ms-settings:startupapps`.
- [x] **PE version metadata, MSIX build pipeline & build provenance** — Added `scripts/generate_version_info.py` + `build_exe.ps1 --version-file` + Inno Setup `VersionInfo*` metadata (verified in CI), `scripts/generate_msix_assets.py` (18 Store PNGs), `installer/msix/AppxManifest.template.xml`, `build_msix.ps1` (Windows SDK `makepri`/`makeappx` + archive validation + optional `-SelfSign`), `msix-store-package` release workflow artifact, and `actions/attest-build-provenance@v3` attestations.
- [x] **Policy & publishing docs** — Added [PRIVACY.md](PRIVACY.md) (bilingual), [SECURITY.md](SECURITY.md), and [docs/MICROSOFT_STORE.md](docs/MICROSOFT_STORE.md).

### `v0.8.0` (2026-12-30)

Diagnostics, secret-free profile backup/restore, modular backend/frontend architecture, JSON data extraction, and `ruff` CI quality gates.

- [x] **Structured rotating logging & diagnostics** (`poe2advisor/logging_setup.py`) — Rotating UTF-8 file logging at `%APPDATA%\PoE2Advisor\logs\app.log` (`delay=True`), secret redaction filter (`AIza…`, `sk-…`, `dpapi:…`, `Bearer`/OAuth tokens), uncaught exception hooks, `NullHandler` on the package logger, elimination of all silent `except Exception: pass` / `continue` blocks (`S110`/`S112` clean), and an **Open logs folder** button in Settings.
- [x] **Profile export / import** (`poe2advisor/backup.py`) — Export single profiles (`.json`) or full backups (`.zip`) with an explicit allowlist of non-secret settings and defense-in-depth `FORBIDDEN_SECRET_KEYS` / `dpapi:` checks, safe zip validation (zip-slip, symlink, entry-count, size limits), and fresh-UUID import that never overwrites existing profiles or API keys/OAuth tokens.
- [x] **Codebase modularization & tooling**
  - Split `poe2advisor/app_api.py` into 7 cohesive service mixins under `poe2advisor/services/`.
  - Modularized `poe2advisor/web/app.js` into strict-DAG ES modules under `poe2advisor/web/js/` (served via `pywebview` local `http_server=True` with explicit JS/CSS MIME type registration and PyInstaller `--hidden-import bottle`).
  - Extracted bilingual item/currency/gem/badge databases from `poe2advisor/explain.py` into `poe2advisor/data/*.json`.
  - Split `tests/test_core.py` into 10 focused test modules + `tests/helpers.py`, added `tests/test_logging_backup.py`, expanded Playwright E2E coverage for `v0.8.0` backup/logs/ES modules, and added `ruff` linting (`pyproject.toml`) to `.github/workflows/ci.yml`.

### `v0.7.3` (2026-12-29)

In-Game Companion UX: system tray, local global hotkeys, and overlay customization (zero new dependencies, strictly GGG ToS read-only).

- [x] **Windows System Tray integration** (`poe2advisor/tray.py`) — WinForms `NotifyIcon` minimize-to-tray on close/minimize, optional **Start with Windows** (`HKCU\...\Run` with `--minimized` and uninstall cleanup in `installer/PoE2Advisor.iss`), and quick tray toggles (`Show/Hide Window`, `Watch Ctrl+C`, `Overlay`, `Auto Price Check`, `Exit`). Updates and Windows shutdown (`WM_QUERYENDSESSION`/`WM_ENDSESSION`) bypass minimize-to-tray cleanly.
- [x] **Local global hotkeys (ToS-compliant)** (`poe2advisor/hotkeys.py`) — Win32 `RegisterHotKey` on a dedicated thread with zero hooks or macros: customizable window toggle (`Alt+Shift+P`) and overlay toggle (`Alt+Shift+O`) with conflict status indicators and layout-independent Settings recorder, plus passive non-swallowing `Esc` dismiss for active toasts via `GetAsyncKeyState`.
- [x] **Overlay customization** (`poe2advisor/popup.py`) — Configurable toast duration (`2–30s`), placement (`cursor`, `top-left`, `top-right`, `bottom-left`, `bottom-right`, negative multi-monitor safe), font scale (`80–160%`), opacity (`40–100%`), and a live **Preview** button in Settings.

### `v0.7.2` (2026-12-27)

- [x] **Updates without any installer window** — The app now updates with `/VERYSILENT`; the installer also hides its progress window when `v0.7.0` or `v0.7.1` starts it with `/SILENT`.
- [x] **Aligned cards everywhere** — Cards that stand side by side (Overview, Compare, Import) end on the same line.

### `v0.7.1` (2026-12-27)

`Ctrl+C` loot history and Overview alignment.

- [x] **`Ctrl+C` Loot History** — The Compare tab lists the last 30 copied items of the session with a live verdict against current gear and the last known price; a click opens the item again. A price that arrives after the next `Ctrl+C` is kept on its own item.
- [x] **Aligned Overview cards** — Resistances and Stats end on the same line.

### `v0.7.0` (2026-12-26)

Native window controls, in-app updates without the setup wizard, and a core reliability pass.

- [x] **Native window controls** — The frameless window supports native title bar drag, edge/corner resize, Snap and double-click maximize; maximizing no longer covers the taskbar.
- [x] **AI route only on Passives** — AI Advice keeps a one-line link instead of the mini-map panel that covered half of the chat.
- [x] **Updates without the setup wizard** — `updater.launch_installer()` runs the verified installer with `/SILENT /UPDATEPID=<pid>`; it waits for the app to exit, updates it in place and reopens it. `v0.6.4` and older still show the wizard once.
- [x] **Exit crash** — Closing the app no longer ends with `Tcl_AsyncDelete` (exit code `0x80000003`): the toast thread now frees its own Tk objects.
- [x] **Core reliability pass**
  - Prices: `poe.ninja` fallback is converted from divine to exalted; large prices are no longer shown as `2.1e+02`.
  - Items: PoB rolls such as `{range:0.5}+(60-80) to maximum Life` are counted instead of dropped.
  - AI: available Ascendancy passives reach the prompt; provider errors inside a stream are reported instead of passing for a full answer; long chats keep the character context; importing another character stops the running request and clears the old chat, route and searches.
  - Trade: an error page from the stats endpoint is no longer cached for 3 days; a refused second analysis no longer wipes the current searches.
  - Storage & watchers: a damaged `config.json` is kept as `config.corrupt.json`; saves retry while a file is briefly locked; level-ups are not lost on half-written `Client.txt` lines; copying the same item again shows the toast again.

### `v0.6.4` (2026-12-26)

Passive Skill Tree edge activation fixes, Linux CI E2E hit-test fix, and interactive **AI Passive Route Visualization**.

- [x] **Fix Ascendancy root-to-first-node edge & unallocated starter spoke highlighting** — Added `isEdgeAllocated()` so curved edges connecting an Ascendancy start node (excluded from `allocated`) to the first allocated Ascendancy node glow gold, lit the active class-to-Ascendancy bridge spoke and start hub halo consistently, restricted class starter spoke highlighting strictly to allocated spokes on the active hub (muted `#3a3a46` when off), fixed `Master at Arms` `50042` dashed connector allocation check, and cleared hover preview paths when unallocating a node.
- [x] **AI Passive Route Visualization (AI Advice mini-map & Passives tree overlay)** — Extended `tree.py` (`shortest_path_with_seed`, starter-seeded `nearby_unallocated`, `available_ascendancy_nodes`, `find_node_by_name`, `extract_passives_from_markdown`, `plan_recommendations`, offline `allow_network=False`), `analysis.py`, `prompts.py` (`"passives"` JSON schema + `extract_structured_all`), `profiles.py`, and `app_api.py` (`_resolve_ai_passives`, `clear_ai_passives`). Renders a live local mini-map and numbered step cards (`Locate` + 1-click `Allocate`) inside **AI Advice**, plus emerald glowing directional paths with arrowheads, numbered target badges, and a toggleable route card on **Passives**.
- [x] **Fix `v0.6.3` Linux Playwright E2E coordinate collision** — Separated synthetic main-tree Group 1 from centered Ascendancy coordinates in `tests/test_ui_e2e.py`, preferred Ascendancy nodes on hit-test ties in `findHitNode()`, and added E2E coverage for `#btn-vp-unalloc` and the AI Passive Route workflow.

### `v0.6.3` (2026-12-26)

Interactive multi-choice Ascendancy picker popover, automatic Class ↔ Ascendancy detection across every character source, and high-contrast allocated Ascendancy rendering.

- [x] **Interactive canvas & sidebar multi-option picker (`#tree-variant-popover`)** — Click any `isMultipleChoiceVariant` node (all 14 Ascendancy nodes, incl. 3–5 option skills like `Lessons in War`, `Brew Concoction`, `Implanted Gems`, `Bannerlord`, `Lucid Dreaming`, `Threads of Chaos`, `Target: Cadigan's Forge`) or `isMultipleChoice` hub (`Path Seeker`, `Traditions of Combat`) directly on the canvas to pick options with full stats and unallocate controls. Added duplicate-name label disambiguation (`format_variant_option_label()`), mutual exclusion via `choice_groups`, sky-blue dashed choice indicators on the canvas, and dropdowns on unallocated sidebar search rows.
- [x] **Automatic Class & Ascendancy detection across all sources** — Added canonical PoE2 `1.0` `CLASS_ASCENDANCIES` + `normalize_class_ascendancy()` resolving ascendancy-in-class payloads across `client_log.py`, `manual.py` (including repairing legacy saved profiles on load), `oauth.py`, `pob.py`, `profiles.py`, and `app_api.py` (auto-syncing on startup, `scan_client_log()`, and `Client.txt` level-ups after ascending). Auto-selects and centers the character's Ascendancy on the Passives canvas.
- [x] **High-contrast Ascendancy node & path icons** — Muted unallocated Ascendancy nodes/connectors (`#282c44`/`#363b5e`, `rgba(116,122,174,0.28)`) vs. luminous allocated nodes & paths (golden outer halo, `#ffd859`/`#ffe066` fill, thick white border, inner specular pip on allocated notables/keystones/choice nodes, bright active bridge spoke, and bold warm labels).

### `v0.6.2` (2026-12-26)

Complete PoE2 `1.0.1` Passive Skill Tree parity: anoint-only node hiding, ascendancy variants & dynamic unlockables, centered ascendancy view, and richer AI passive context.

- [x] **Hide lineless anoint-only nodes (`DeliriumAnoint_*`)** — Automatically hide all `17` lineless anoint-only notables (including `Paragon` `20686`, `Kaom's Blessing`, `Unfettered`) from canvas/search/BFS while keeping them in `Tree.nodes` for PoB2/OAuth decode, leaving a single connected main-tree graph (`4,282` base nodes).
- [x] **Dynamic `unlockConstraint`, `variantRequirement` & `isMultipleChoiceVariant` support** — Restore `Spirit Walker`'s `Sacred Unity`, Oracle's `176` Unseen Path nodes (live preview on hovering `The Unseen Path`), `16` main-tree unlockable nodes, `Master at Arms`'s `16` Warband variant nodes, and selectable variant options (`Far Shot`/`Point Blank`, `Brew Concoction`, `Lessons in War`, `Implanted Gems`, etc.) with `<VariantOverride>` parsing in `pob.py`, persistence in `manual.py` & `profiles.py`, and `Bridge.set_passive_variant()`.
- [x] **Centered active Ascendancy view** — Translate the selected ascendancy constellation onto `(0, 0)` with a bridge spoke to the active class start hub, hide unselected outer islands, auto-infer `class_name` from `ascendancy`, and auto-fit `(0, 0)` on ascendancy change.
- [x] **Full AI passive tree context & live delta tracking** — Pass resolved node names/stats (`isSwitchable` + `node_variants`) and aggregated `tree_stats` into `analysis.analyze()`, `prompts.build_context()` (keystones/ascendancy/notables + stats + total bonuses), `character_snapshot()` / `character_delta()` (class/ascendancy, added/removed notables & ascendancy nodes, legacy chat backfill), and display an `#ai-ctx-pill` indicator in the AI Advice tab.

### `v0.6.1` (2026-12-26)

Exact PoE2 `1.0.1` Passive Skill Tree parity verified directly against `PathOfBuildingCommunity/PathOfBuilding-PoE2` (`src/TreeData/1_0/tree.json`, `PassiveTree.lua`, `PassiveTreeView.lua`).

- [x] **Curved orbital connectors (`BuildConnector`)** — Preserve directed `(owner -> target)` order and signed `connection.orbit` values plus same-group/same-orbit circle arcs (`2,923` curved arcs out of `5,433` visible connectors).
- [x] **Filter decorative & hidden nodes** — Drop all `436` `isOnlyImage` wheel-center mastery icons (and their `740` edges), mark `unlockConstraint`, `variantRequirement`, `sinister`, and `isQuestReward` nodes hidden from canvas/search/nearby/default BFS traversal while keeping them in `Tree.nodes` for PoB2/OAuth decode, and skip `isHideConnection` connectors.
- [x] **Class-switched `isSwitchable` nodes & `isAttribute` travel nodes** — Resolve class/ascendancy-specific node names and stats (`Abyssal Lich` falls back to base node when `name`/`stats` are omitted) across `resolve_node()`, `search()`, `summarize_stats()`, `Bridge`, and frontend hover/tooltip/sidebar.
- [x] **6 central class hubs & 27 ascendancies (26 constellation positions)** — Omit `classesStart` connectors from main canvas per `PassiveTree.lua` while drawing subtle hub rings/spokes and exposing `class_starts`, render ascendancy medallions (`replace`/`replaceBy`, e.g., `Lich` ↔ `Abyssal Lich` sharing one position), and auto-pan when switching class or ascendancy.
- [x] **Tree-space scaling, hover BFS path preview & 7-day cache TTL** — Replace screen-space node blobs with real tree-space radii (`scale` bounds `[0.010, 0.90]`), add cyan BFS hover path preview on the canvas, and refresh cached `tree_1_0.json` after `7` days with offline fallback.

### `v0.6.0` (2026-12-26)

PoE2 accuracy, smart Price Check, cached economy rates, interactive Passive Skill Tree tab, and Node 24 CI actions.

- [x] **Interactive Passive Skill Tree tab (`Passives` / `Пасивки`)** — Real PoB2 1.0 `tree.json` schema (`groups` 1-indexed + `orbitAnglesByOrbit` coordinates + `classesStart`), pan/zoom HTML5 canvas viewer, hover tooltips, live search & kind filters, manual node allocation/removal with optional BFS auto-pathing while GGG OAuth is unavailable, grouped allocated chips, aggregated `+`-sign-preserving stat summary, and full persistence into `ManualCharacter.nodes`, rule analysis, and AI prompts.
- [x] **Fix & expand `trade.py` Price Check filters** — Added `"spirit": "explicit.stat_3981240776"`, Weapon DPS (`pdps` / `edps` / `dps`), local `Spirit`, `+Level of all ... Skills`, Cast/Attack Speed, Crit, `% Spell/Minion Damage`, Rarity, `ilvl`, and `Corrupted` filters.
- [x] **Interactive Price Check controls (Compare tab)** — Added `70%` / `80%` / `90%` floor selector, mod filter chip checkboxes, and `Re-check` button wired to `Bridge.price_check_custom()`.
- [x] **Cached economy rates & price-fixer protection** — Added `poe2advisor/economy.py` (`poe2scout` primary, `poe.ninja` fallback, 30-min memory + atomic disk cache) plus seller account deduplication, trimmed-median outlier dropping, and median listing age.
- [x] **Runes & empty socket checks** — Parsed `Sockets:` and `{rune}` / `(rune)` / `runeMods` across clipboard, PoB2, and OAuth; warned on `empty_sockets` on equipped gear; separated socketed runes during gear comparison.
- [x] **Weapon Set I / II support** — Kept `Swap` weapons in `poe2advisor/pob.py`, mapped `Weapon2`/`Offhand2` in `poe2advisor/oauth.py` (excluding swap from fallback sums), added `analysis.weapon_swap`, Set II compare fallback, and Overview **Set I / Set II** toggle.
- [x] **Dynamic defence thresholds & skill-link checks** — Dynamic `+Max Res` caps, improved endgame `expected_pool(level)` scaling, `SpiritUnreserved` manual persistence, and main-skill `few_supports` warnings.
- [x] **Archetype-aware Trade searches for weapons & offhands** — Expanded `SLOT_CATEGORY` and `_build_weapon_search()` covering Weapons (`pdps`/`edps`/`dps`/spell/minion), Shields, Foci, Sceptres, Wands, and Quivers.
- [x] **Fresh character delta in ongoing AI chat** — Added `character_snapshot()` / `character_delta()` prepended to LLM turns when level/stats/gear change while keeping UI chat bubbles clean and rolling back on error/cancel.
- [x] **Unmet requirements vs. verdict** — Changed `up` verdict to `up_unmet` (`Upgrade (req!)`) with explicit warning in `explain.py` when level or attribute requirements are not met.
- [x] **Upgrade GitHub Actions off Node.js 20** — Bumped `actions/checkout@v5`, `actions/setup-python@v6`, `actions/setup-node@v6`, and `actions/upload-artifact@v6` in `ci.yml` and `release.yml`.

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
