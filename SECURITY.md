# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in **PoE2 Advisor**, please report it privately using GitHub Private Vulnerability Reporting:

- https://github.com/LipkeTiesto/poe2-advisor/security/advisories/new

Please do not open public issues for undisclosed security vulnerabilities. Include reproduction steps and affected version if possible.

## Security Architecture

- **GGG Terms of Service compliance:** strictly read-only companion. No game memory reading, DLL injection, input simulation, or macros.
- **Secret protection:** API keys and OAuth tokens are encrypted at rest on Windows with DPAPI (`CryptProtectData`), masked in UI responses, redacted in logs (`poe2advisor/logging_setup.py`), and excluded from profile exports (`poe2advisor/backup.py`).
- **Fail-closed updates:** the standalone updater (`poe2advisor/updater.py`) enforces `require_sha256=True` against release `SHA256SUMS.txt` and restricts download URLs to `LipkeTiesto/poe2-advisor` on GitHub Releases. The Microsoft Store (MSIX) edition delegates updates entirely to Microsoft Store.
- **Verifiable builds & provenance:** GitHub Actions release builds generate SLSA build provenance attestations via `actions/attest-build-provenance`. You can verify any downloaded release installer with GitHub CLI:
  ```powershell
  gh attestation verify PoE2Advisor-Setup-vX.Y.Z.exe --repo LipkeTiesto/poe2-advisor
  ```
- **Safe backups:** `.json` / `.zip` imports enforce size/entry limits and reject path traversal, symlinks, forbidden secret keys, and `dpapi:` strings.
- **CI quality gates:** automated `ruff` linting (including silent-exception checks `S110`/`S112`), Python compile checks, JS syntax checks, modular unit tests, Playwright E2E tests, PE metadata checks, and silent install/smoke/uninstall verification.
