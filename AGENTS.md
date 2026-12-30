# Agent Guidelines — PoE2 Advisor

Instructions for AI coding agents and contributors working in this repository.

## Project Structure

- `main.py` — Desktop entry point (`pywebview` WebView2 shell, `http_server=True`, rotating logs, `--smoke-test`, Win32 chrome & single-instance mutex).
- `poe2advisor/` — Python backend modules:
  - `app_api.py` — `Bridge` class composed from `poe2advisor/services/` mixins and exposed to JavaScript via `pywebview` `js_api`.
  - `services/` — Cohesive `Bridge` mixins (`desktop_service.py`, `profiles_service.py`, `import_service.py`, `ai_service.py`, `trade_service.py`, `tree_service.py`, `updater_service.py`).
  - `config.py` — Settings storage (`%APPDATA%\PoE2Advisor\config.json`, or unvirtualized `LocalState\PoE2Advisor\` when packaged as MSIX), log paths, DPAPI secret protection, `atomic_write_text()`.
  - `msix.py` — MSIX / Microsoft Store package identity detection (`GetCurrentPackageFamilyName`) and `LocalState` path helper.
  - `logging_setup.py` — Rotating UTF-8 file logging with secret redaction and uncaught exception hooks.
  - `backup.py` — Secret-free `.json` / `.zip` profile export and import.
  - `profiles.py` — Multi-character profiles, persistent chat, and PoB2/OAuth build snapshot storage.
  - `manual.py`, `pob.py`, `oauth.py`, `tree.py` — Character import and passive tree loading.
  - `items.py`, `analysis.py`, `compare.py`, `explain.py` — Parsing, rule-based build analysis, comparison, and universal UK/EN item explainer backed by `poe2advisor/data/*.json`.
  - `data/` — Bilingual JSON databases (`explain_badges.json`, `explain_currency.json`, `explain_items.json`, `explain_gems.json`).
  - `trade.py`, `economy.py`, `goals.py`, `client_log.py`, `llm.py`, `prompts.py`, `updater.py`, `clipboard.py`, `popup.py`, `tray.py`, `hotkeys.py`, `i18n.py`.
- `poe2advisor/web/` — Dark bilingual (`uk` / `en`) ES-module frontend (`index.html`, `app.js`, `js/*`, `js/views/*`, `style.css`, `icon.png`).
- `scripts/` — Build helpers (`generate_version_info.py`, `generate_msix_assets.py`).
- `installer/` — Inno Setup script (`PoE2Advisor.iss`) and MSIX manifest template (`msix/AppxManifest.template.xml`).
- `build_exe.ps1`, `build_installer.ps1`, `build_msix.ps1` — PyInstaller, Inno Setup, and Windows SDK MSIX build scripts.
- `docs/` — User/publishing guides (`INSTALL.md`, `MICROSOFT_STORE.md`), alongside `PRIVACY.md` and `SECURITY.md`.
- `tests/` — Modular unit tests (`test_*.py` + `helpers.py`) and headless Playwright UI E2E tests (`test_ui_e2e.py`).
- `.github/workflows/` — `ci.yml` (Linux ruff + unit + Playwright E2E, Windows unit, Windows installer + PE metadata + MSIX) and `release.yml` (tag-triggered release with `SHA256SUMS.txt`, `msix-store-package` artifact, and SLSA build provenance).
- `ROADMAP.md` — Living plan of upcoming milestones and completed versions.

## Mandatory Roadmap Maintenance

- **Read `ROADMAP.md`** before planning or starting new feature work.
- **Update `ROADMAP.md`** in every feature PR or version release:
  - Mark completed items `- [x]`.
  - Move shipped versions into **Completed Milestones** with the release date.
  - Record newly discovered bugs, PoE2 patch changes, or technical debt under the relevant future milestone.

## Release & Version Bump Checklist

> **Mandatory Release Rule:** The in-app updater queries GitHub's `/releases/latest` endpoint and compares `tag_name` against `__version__`. Simply merging a PR into `main` does **not** make the update visible to installed apps. **Every user-facing update (feature, bug fix, or UI change) MUST include a version bump, git tag, and published GitHub Release**, unless the user explicitly asks to batch changes or skip releasing.

When bumping the app version (e.g., `X.Y.Z`), update all of these files together:

1. `poe2advisor/__init__.py` — `__version__ = "X.Y.Z"`
2. `poe2advisor/web/index.html` — `#app-ver` and `#s-cur-ver` (`vX.Y.Z`)
3. `installer/PoE2Advisor.iss` — `#define AppVersion "X.Y.Z"`
4. `README.md` — title, download filename, and `Get-FileHash` example (`vX.Y.Z`)
5. `tests/test_storage_profiles.py` — `ser["version"]` assertion
6. `tests/test_ui_e2e.py` — `#app-ver` assertion and mock update `current` fields
7. `ROADMAP.md` — update **Current release**, check off shipped items, move milestone to **Completed Milestones**

After committing on `main`, create and push the release tag (`git tag vX.Y.Z && git push origin main vX.Y.Z`). Pushing `vX.Y.Z` triggers `.github/workflows/release.yml`, which builds `PoE2Advisor-Setup-vX.Y.Z.exe` and `PoE2Advisor-vX.Y.Z-x64.msix`, attests provenance, generates `SHA256SUMS.txt`, and publishes the GitHub Release. Confirm both `CI` and `Release` workflows succeed and `/releases/latest` serves `vX.Y.Z`.

## Verification Commands

Run these before committing:

```bash
.venv/bin/python -m py_compile main.py poe2advisor/*.py poe2advisor/services/*.py scripts/*.py tests/*.py
ruff check main.py poe2advisor scripts tests
find poe2advisor/web -name '*.js' -print0 | xargs -0 -n1 node --check
APPDATA=/tmp/poe2-smoke .venv/bin/python main.py --smoke-test
.venv/bin/python -m unittest discover -s tests -v
```

Notes:
- `test_v04_ui_end_to_end` in `tests/test_ui_e2e.py` may skip locally if Playwright is not installed in `.venv`. It is **enforced** on Linux CI (`CI_REQUIRE_PLAYWRIGHT=1`).
- Always confirm CI passes on `main` after pushing (both `linux`, `windows`, and `windows-installer` jobs).

## Engineering Guardrails

- **GGG Terms of Service:** strictly read-only companion. No game automation, macros, input simulation, or game memory reading. Clipboard reads happen only on user `Ctrl+C` or explicit button click.
- **Atomic writes:** persist JSON state/configs via `config.atomic_write_text()` (pass `chmod_600=True` for secret files).
- **Direct `Item` objects:** never round-trip `Item.to_text()` through `parse_game_item()` — `to_text()` omits headers/separators. Pass `Item` instances directly (e.g., `manual.equip_item()`).
- **Bridge JS API:** all internal attributes and helper methods on `Bridge` in `poe2advisor/app_api.py` MUST start with `_` so `pywebview` does not expose them to JS.
- **LLM client compatibility:** keep calling `requests.post(...)` directly in `poe2advisor/llm.py` and keep `time.sleep(delay)` when `cancel_event is None` so existing unit test mocks continue to work cleanly.
- **Overlay geometry & CSS:** use `f"{w}x{h}{x:+d}{y:+d}"` in `poe2advisor/popup.py` for negative multi-monitor coordinates, and keep `[hidden] { display: none !important; }` in `poe2advisor/web/style.css`.
- **Fail-closed updates:** keep `require_sha256=True` as the default in `poe2advisor/updater.py:download_installer()`.
- **Bilingual UI:** add new user-facing strings in both Ukrainian (`uk`) and English (`en`) in `poe2advisor/web/app.js` / `poe2advisor/i18n.py`.
