# Privacy Policy — PoE2 Advisor

*Last updated: 2026-12-30*

## English

**PoE2 Advisor** is a free, open-source, read-only desktop companion for Path of Exile 2 (MIT License).

- **No telemetry or analytics:** PoE2 Advisor does not collect usage telemetry, crash uploads, advertising IDs, or tracking data, and has no developer-operated backend server.
- **Local-only storage:** Settings, character profiles, goals, chat history, caches, and rotating diagnostic logs are stored strictly on your device:
  - Standard installer edition: `%APPDATA%\PoE2Advisor\`
  - Microsoft Store (MSIX) edition: `%LOCALAPPDATA%\Packages\<PackageFamilyName>\LocalState\PoE2Advisor\`
- **Encrypted credentials:** API keys and OAuth tokens you configure are encrypted locally using Windows DPAPI (`CryptProtectData`) and are never included in profile exports (`.json` / `.zip`).
- **Clipboard & game logs:** The app reads your clipboard only when you press `Ctrl+C` (if clipboard monitoring is enabled) or click a Paste button. Reading `Client.txt` is strictly local and read-only. No game memory reading, injection, or macros are ever used.
- **Network requests (only on user action or configured features):** PoE2 Advisor connects directly from your machine only to the external services you use:
  - **Your chosen AI provider** (Google Gemini, OpenAI, Anthropic, or local Ollama) — only when you ask for AI advice, item explanation, or screenshot parsing.
  - **Path of Exile Official API / Trade API** (`pathofexile.com`) — for trade searches, price checks, league lists, and optional OAuth 2.1 character import.
  - **Market & tree data sources** (`poe2scout.com`, `poe.ninja`, official PoE2 passive tree JSON) — for cached economy rates and passive skill tree data.
  - **GitHub Releases** (`api.github.com`, `github.com`) — only in the standalone installer edition to check for and download updates. (Disabled in the Microsoft Store edition.)
- **Data deletion & export:** You can export secret-free backups from **Settings** or delete all local data anytime by removing the app's local storage folder (uninstalling the Microsoft Store edition also removes its `LocalState` folder).
- **Contact:** Report privacy questions via [GitHub Issues](https://github.com/LipkeTiesto/poe2-advisor/issues).

---

## Українська

**PoE2 Advisor** — безкоштовний відкритий read-only компаньйон для Path of Exile 2 (ліцензія MIT).

- **Жодної телеметрії чи аналітики:** застосунок не збирає статистику використання, звіти про збої, рекламні ідентифікатори й не має власного бекенд-сервера.
- **Лише локальне зберігання:** налаштування, профілі персонажів, цілі, історія чату, кеш і ротовані логи діагностики зберігаються лише на вашому комп'ютері:
  - Звичайний інсталятор: `%APPDATA%\PoE2Advisor\`
  - Версія з Microsoft Store (MSIX): `%LOCALAPPDATA%\Packages\<PackageFamilyName>\LocalState\PoE2Advisor\`
- **Шифрування секретів:** API-ключі та OAuth-токени шифруються локально через Windows DPAPI (`CryptProtectData`) і ніколи не потрапляють в експорт профілів (`.json` / `.zip`).
- **Буфер обміну та `Client.txt`:** буфер читається лише після вашого `Ctrl+C` (якщо увімкнено відстеження) або натискання кнопки вставки. Читання `Client.txt` — суто локальне й лише для читання. Немає читання пам'яті гри, ін'єкцій чи макросів.
- **Мережеві запити:** виконуються напряму з вашого ПК лише до обраних/використовуваних сервісів:
  - **Обраний AI-провайдер** (Google Gemini, OpenAI, Anthropic або локальний Ollama) — лише за вашим запитом.
  - **Офіційні API Path of Exile / Trade** (`pathofexile.com`) — для пошуку предметів, перевірки цін, списку ліг та опційного OAuth 2.1 імпорту.
  - **Джерела ринку й дерева пасивок** (`poe2scout.com`, `poe.ninja`, JSON дерева пасивок PoE2).
  - **GitHub Releases** (`api.github.com`, `github.com`) — лише у версії зі звичайним інсталятором для перевірки та завантаження оновлень (у Microsoft Store версії вимкнено).
- **Видалення даних:** ви можете будь-коли видалити локальну папку даних (видалення версії з Microsoft Store також очищає `LocalState`).
- **Контакт:** питання щодо приватності надсилайте через [GitHub Issues](https://github.com/LipkeTiesto/poe2-advisor/issues).
