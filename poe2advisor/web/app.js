(() => {
  const GEAR_SLOTS = ["Weapon 1", "Weapon 2", "Helmet", "Body Armour", "Gloves", "Boots", "Amulet", "Ring 1", "Ring 2", "Belt"];

  const I18N = {
    uk: {
      hl_weakest: "Найслабший слот: {slot}",
      hl_missing: ", до капу 75% бракує {n}%.",
      hl_pool: ", орієнтир для рівня {lv}: {n}.",
      hl_next: "Що ще підсилити: {slot}",
      hl_replace: "{a} замість {b}",
      cap: "кап 75%",
      level: "рівень",
      open_trade: "Відкрити на трейді",
      res_short: "Резисти",
      res_after: "Резисти після заміни",
      stats_title: "Стати",
      more_issues: "Ще варто виправити",
      score: "Оцінка",
      stat: "Показник",
      find_trade: "Знайти на трейді",
      full_text: "Повний текст предмета",
      price_filters: "Фільтри пошуку",
      vt_up: "Апгрейд",
      vt_side: "Нарівні",
      vt_down: "Гірше",
      vt_check_unique: "Перевір унік",
      vt_mismatch: "Інший тип зброї",
      vt_unid: "Неопізнаний",
      vt_nobuild: "Немає білда",
      vt_blocked: "Заблоковано",
      slots: { "Weapon 1": "Зброя 1", "Weapon 2": "Зброя 2", "Helmet": "Шолом", "Body Armour": "Обладунок", "Gloves": "Рукавиці", "Boots": "Черевики", "Amulet": "Амулет", "Ring 1": "Перстень 1", "Ring 2": "Перстень 2", "Belt": "Пояс" },
      app_title: "PoE2 Порадник",
      no_char: "Персонаж не доданий",
      no_char_hint: "Перейди у «Персонаж»",
      nav_overview: "Огляд",
      nav_goals: "Цілі",
      nav_import: "Персонаж",
      nav_ai: "Поради AI",
      nav_trade: "Трейд",
      nav_compare: "Порівняння",
      settings: "Налаштування",
      league: "Ліга",
      budget: "Бюджет",
      analyze: "Проаналізувати",
      itab_manual: "З гри (Ctrl+C + Скриншот)",
      itab_oauth: "Path of Exile (OAuth)",
      itab_pob: "PoB2 код",
      capture_title: "Автозбір шмоту через Ctrl+C",
      capture_desc: "Увімкни режим, перейди в гру, наведи по черзі на свої речі й натисни Ctrl+C. Апка сама розкладе кожну річ у потрібний слот (працює і для гемів).",
      paste_item_btn: "Вставити предмет з буфера",
      clear_char: "Очистити",
      shot_title: "Скриншот статів (C) або скілів (G)",
      shot_desc: "Зроби Win+Shift+S, потім натисни Ctrl+V прямо тут або кнопку нижче. AI прочитає Life, ES, DPS, резисти та скіли.",
      shot_clip_btn: "Вставити скриншот з буфера",
      shot_file_btn: "Обрати файл…",
      manual_stats_title: "Основні стати",
      save: "Зберегти",
      cancel: "Скасувати",
      lbl_name: "Ім'я",
      lbl_class: "Клас",
      lbl_level: "Рівень",
      skills: "Скіли",
      oauth_title: "Прямий вхід через Path of Exile (OAuth 2.1)",
      oauth_desc: "Офіційна авторизація GGG: в один клік тягне персонажів, шмот, геми і пасивки без PoB2.",
      oauth_email: "Контактний email",
      oauth_login: "Увійти через Path of Exile",
      oauth_refresh: "Оновити список",
      oauth_logout: "Вийти",
      oauth_import: "Завантажити персонажа",
      oauth_connected: "Підключено",
      oauth_disconnected: "Не підключено",
      oauth_template_title: "Немає Client ID? Надішли запит у GGG",
      oauth_template_hint: "Надішли цей текст на oauth@grindinggear.com. Коли отримаєш client_id, встав його вище.",
      copy_email: "Скопіювати лист",
      pob_title: "Імпорт із Path of Building 2",
      pob_desc: "Запасний варіант із найточнішими цифрами DPS/EHP та повним деревом пасивок. Встав код PoB2 або посилання pobb.in.",
      pob_ph: "Встав код PoB2 або посилання pobb.in…",
      paste: "Вставити",
      pob_import: "Імпортувати PoB2",
      chat_ph: "Постав питання про свій білд…",
      send: "Надіслати",
      trade_hint: "Рекомендовані пошуки на офіційному трейд-сайті для найслабших слотів під твій рівень і бюджет.",
      trade_open: "Відкрити ↗",
      trade_empty: "Натисни «Проаналізувати», щоб згенерувати трейд-пошуки.",
      compare_clip: "Порівняти з буфера",
      ask_ai: "Спитати AI",
      compare_empty: "Наведи на будь-який предмет, гем або валюту в грі й натисни Ctrl+C — пояснення та порівняння з'являться тут і в міні-вікні поверх гри.",
      compare_new: "Новий",
      compare_cur: "Вдягнуто",
      compare_diff: "Різниця",
      cmp_what: "Для чого це",
      cmp_where: "Куди використати зараз",
      cmp_notes: "Важливо",
      s_language: "Мова інтерфейсу",
      s_provider: "AI-провайдер",
      s_key: "API-ключ",
      s_key_help: "Ключ Gemini: aistudio.google.com/apikey (безкоштовний ліміт). Зберігається лише локально.",
      s_model: "Модель",
      s_models_refresh: "Список",
      s_test: "Перевірити",
      s_ollama: "Адреса Ollama",
      s_clipboard: "Порівнювати предмети по Ctrl+C у грі",
      s_popup: "Показувати міні-вікно поверх гри (без втрати фокусу)",
      welcome_title: "Додай персонажа, щоб почати",
      welcome_sub: "Обери найзручніший спосіб імпорту:",
      w_manual_t: "1. Прямо з гри (без PoB2)",
      w_manual_d: "Збери шмот через Ctrl+C + скриншот вікна персонажа (C) для AI.",
      w_oauth_t: "2. Path of Exile OAuth",
      w_oauth_d: "Повністю автоматично в 1 клік (потрібен client_id від GGG).",
      w_pob_t: "3. Код PoB2 (запасний)",
      w_pob_d: "Точні DPS/EHP і дерево пасивок із Path of Building 2.",
      issues_title: "Проблеми (автоперевірка)",
      no_issues: "Критичних проблем не знайдено",
      gear_title: "Спорядження",
      weakest: "найслабший",
      res_title: "Резисти (кап 75%)",
      tree_title: "Пасивне дерево",
      nearby: "Поруч не взяті",
      ai_empty: "Натисни «Проаналізувати» вгорі, щоб отримати розбір білда, або постав питання в чаті нижче.",
      ai_thinking: "AI аналізує…",
      copied: "Скопійовано в буфер",
      saved: "Збережено",
      empty_slot: "Порожньо",
      blocked: "заблоковано",
      blocked_by_label: "Заблоковано",
      goals_title: "Цілі покращення",
      goals_top: "Головні цілі зараз",
      goals_all_link: "Усі цілі",
      goals_desc: "AI автоматично складає список кроків після аналізу. Можна відмічати виконане й додавати власні цілі.",
      goals_from_rules: "З аналізу",
      goals_clear_done: "Очистити виконані",
      goals_empty: "Ще немає цілей. Натисни «Проаналізувати», «З аналізу» або додай свою вище.",
      goals_done_section: "Виконані",
      goal_add_ph: "Нова ціль (напр. знайти черевики 25% MS + резисти)…",
      goal_add_btn: "Додати",
      cat_gear: "Шмот",
      cat_skills: "Скіли",
      cat_passives: "Пасивки",
      cat_defences: "Виживання",
      cat_other: "Інше",
      go_trade: "Трейд ↗",
      client_log_title: "Авто-рівень із Client.txt",
      client_log_scan: "Оновити",
      client_log_found: "Знайдено:",
      client_log_missing: "Client.txt не знайдено — вкажи шлях у Налаштуваннях.",
      client_log_locked: "Стежимо за:",
      s_watch_log: "Авто-оновлення рівня персонажа з Client.txt",
      s_log_path: "Шлях до Client.txt (порожньо = автопошук)",
      ai_retry_btn: "↻ Повторити",
      ai_edit_btn: "У поле вводу",
      ai_retry_status: "AI сервер зайнятий — повтор",
      clear_key: "Очистити",
      key_saved_ph: "Збережено:",
      key_ph: "AIza... / sk-...",
      key_cleared: "Ключ буде видалено після збереження",
      testing: "Перевірка…",
      models_loaded: "Завантажено моделей:",
      oauth_waiting: "Очікування авторизації в браузері…",
      shot_updated: "✓ Оновлено:",
      chars_found: "Знайдено персонажів:",
      compare_ai_thinking: "AI порівнює предмети…",
      chat_clear: "Очистити чат",
      price_check: "Оцінити ціну",
      price_checking: "Шукаю ціни на PoE2 Trade…",
      price_title: "Оцінка ринку",
      price_listings: "лотів",
      s_auto_price: "Авто-перевірка ціни при Ctrl+C (PoE2 Trade)",
      profile_new: "Назва нового персонажа:",
      profile_default: "Персонаж",
      update_available: "Доступно",
      s_updates: "Оновлення",
      s_check_updates: "Перевірити оновлення",
      s_checking_updates: "Перевіряю оновлення…",
      s_install_update: "Оновити зараз",
      s_open_release: "Сторінка релізу ↗",
      s_up_to_date: "Встановлено останню версію",
      s_update_found: "Доступне оновлення",
      s_update_downloading: "Завантаження інсталятора…",
      s_update_launching: "Запуск інсталятора… Застосунок зараз закриється.",
      s_update_opened_browser: "Відкрито сторінку релізу у браузері.",
      profile_confirm_del: "Видалити профіль персонажа?",
      ai_stop: "Зупинити",
      ai_cancelled: "Запит AI скасовано",
      equip_slot: "Вдягти в слот",
      equipped_ok: "Вдягнуто",
      ggg_notice: "Неофіційний фанатський проєкт; не пов'язаний із Grinding Gear Games.",
    },
    en: {
      hl_weakest: "Weakest slot: {slot}",
      hl_missing: ", {n}% short of the 75% cap.",
      hl_pool: ", rough target for level {lv}: {n}.",
      hl_next: "Next upgrade: {slot}",
      hl_replace: "{a} instead of {b}",
      cap: "75% cap",
      level: "level",
      open_trade: "Open on trade",
      res_short: "Resistances",
      res_after: "Resistances after the swap",
      stats_title: "Stats",
      more_issues: "Also worth fixing",
      score: "Score",
      stat: "Stat",
      find_trade: "Find on trade",
      full_text: "Full item text",
      price_filters: "Search filters",
      vt_up: "Upgrade",
      vt_side: "Sidegrade",
      vt_down: "Worse",
      vt_check_unique: "Check the unique",
      vt_mismatch: "Other weapon type",
      vt_unid: "Unidentified",
      vt_nobuild: "No build",
      vt_blocked: "Blocked",
      slots: {},
      app_title: "PoE2 Advisor",
      no_char: "No character loaded",
      no_char_hint: "Go to Import",
      nav_overview: "Overview",
      nav_goals: "Goals",
      nav_import: "Import",
      nav_ai: "AI Advice",
      nav_trade: "Trade",
      nav_compare: "Compare",
      settings: "Settings",
      league: "League",
      budget: "Budget",
      analyze: "Analyze",
      itab_manual: "In-game (Ctrl+C + Screenshot)",
      itab_oauth: "Path of Exile (OAuth)",
      itab_pob: "PoB2 Code",
      capture_title: "Auto-collect gear via Ctrl+C",
      capture_desc: "Enable this mode, switch to PoE2, hover each item and press Ctrl+C. It fills your slots automatically (works for gems too).",
      paste_item_btn: "Paste item from clipboard",
      clear_char: "Clear",
      shot_title: "Stats (C) or Skills (G) screenshot",
      shot_desc: "Take a Win+Shift+S snip, press Ctrl+V here or click below. AI reads Life, ES, DPS, resists, and skills.",
      shot_clip_btn: "Paste screenshot from clipboard",
      shot_file_btn: "Choose file…",
      manual_stats_title: "Core stats",
      save: "Save",
      cancel: "Cancel",
      lbl_name: "Name",
      lbl_class: "Class",
      lbl_level: "Level",
      skills: "Skills",
      oauth_title: "Direct sign-in via Path of Exile (OAuth 2.1)",
      oauth_desc: "Official GGG auth: one-click import of characters, gear, gems, and passives without PoB2.",
      oauth_email: "Contact email",
      oauth_login: "Sign in with Path of Exile",
      oauth_refresh: "Refresh list",
      oauth_logout: "Sign out",
      oauth_import: "Import character",
      oauth_connected: "Connected",
      oauth_disconnected: "Not connected",
      oauth_template_title: "No Client ID yet? Request one from GGG",
      oauth_template_hint: "Email this template to oauth@grindinggear.com. Paste your client_id above once approved.",
      copy_email: "Copy email",
      pob_title: "Import from Path of Building 2",
      pob_desc: "Fallback with exact DPS/EHP and full passive tree. Paste a PoB2 code or pobb.in link.",
      pob_ph: "Paste PoB2 code or pobb.in link…",
      paste: "Paste",
      pob_import: "Import PoB2",
      chat_ph: "Ask a question about your build…",
      send: "Send",
      trade_hint: "Suggested searches on the official trade site for your weakest slots within your level & budget.",
      trade_open: "Open ↗",
      trade_empty: "Click “Analyze” to generate trade searches.",
      compare_clip: "Compare from clipboard",
      ask_ai: "Ask AI",
      compare_empty: "Hover any item, gem, or currency in game and press Ctrl+C to see what it's for, where to use it now, and how it compares.",
      compare_new: "New",
      compare_cur: "Equipped",
      compare_diff: "Diff",
      cmp_what: "What it's for",
      cmp_where: "Where to use now",
      cmp_notes: "Notes",
      s_language: "Interface language",
      s_provider: "AI provider",
      s_key: "API key",
      s_key_help: "Gemini key: aistudio.google.com/apikey (free tier). Stored locally only.",
      s_model: "Model",
      s_models_refresh: "List",
      s_test: "Test",
      s_ollama: "Ollama URL",
      s_clipboard: "Compare items on Ctrl+C in game",
      s_popup: "Show mini toast over the game (no focus steal)",
      welcome_title: "Add a character to get started",
      welcome_sub: "Pick the easiest import method:",
      w_manual_t: "1. Straight from game (no PoB2)",
      w_manual_d: "Collect gear with Ctrl+C + screenshot (C) for AI.",
      w_oauth_t: "2. Path of Exile OAuth",
      w_oauth_d: "One-click automatic import (needs GGG client_id).",
      w_pob_t: "3. PoB2 code (fallback)",
      w_pob_d: "Exact DPS/EHP and passive tree from Path of Building 2.",
      issues_title: "Issues (auto-check)",
      no_issues: "No critical issues found",
      gear_title: "Equipment",
      weakest: "weakest",
      res_title: "Resistances (75% cap)",
      tree_title: "Passive tree",
      nearby: "Nearby unallocated",
      ai_empty: "Click “Analyze” above to review your build, or ask a question in the chat below.",
      ai_thinking: "AI is analyzing…",
      copied: "Copied to clipboard",
      saved: "Saved",
      empty_slot: "Empty",
      blocked: "blocked",
      blocked_by_label: "Blocked by",
      goals_title: "Upgrade Goals",
      goals_top: "Top priorities now",
      goals_all_link: "All goals",
      goals_desc: "AI populates actionable steps after analysis. Check items off or add your own.",
      goals_from_rules: "From rules",
      goals_clear_done: "Clear completed",
      goals_empty: "No goals yet. Click Analyze, From rules, or add one above.",
      goals_done_section: "Completed",
      goal_add_ph: "New goal (e.g. find boots with 25% MS + resists)…",
      goal_add_btn: "Add",
      cat_gear: "Gear",
      cat_skills: "Skills",
      cat_passives: "Passives",
      cat_defences: "Defences",
      cat_other: "Other",
      go_trade: "Trade ↗",
      client_log_title: "Auto level-up from Client.txt",
      client_log_scan: "Refresh",
      client_log_found: "Found:",
      client_log_missing: "Client.txt not found — set path in Settings.",
      client_log_locked: "Tracking:",
      s_watch_log: "Auto-update character level from Client.txt",
      s_log_path: "Client.txt path (empty = auto-detect)",
      ai_retry_btn: "↻ Retry",
      ai_edit_btn: "Edit in input",
      ai_retry_status: "AI server busy — retry",
      clear_key: "Clear",
      key_saved_ph: "Saved:",
      key_ph: "AIza... / sk-...",
      key_cleared: "Key will be removed on Save",
      testing: "Testing…",
      models_loaded: "Models loaded:",
      oauth_waiting: "Waiting for browser authorization…",
      shot_updated: "✓ Updated:",
      chars_found: "Characters found:",
      compare_ai_thinking: "AI is comparing items…",
      chat_clear: "Clear chat",
      price_check: "Price check",
      price_checking: "Checking PoE2 Trade prices…",
      price_title: "Market price check",
      price_listings: "listings",
      s_auto_price: "Auto price-check on Ctrl+C (PoE2 Trade)",
      profile_new: "New character name:",
      profile_default: "Character",
      update_available: "Update",
      s_updates: "Updates",
      s_check_updates: "Check for updates",
      s_checking_updates: "Checking for updates…",
      s_install_update: "Install update",
      s_open_release: "Release page ↗",
      s_up_to_date: "You're up to date",
      s_update_found: "Update available",
      s_update_downloading: "Downloading installer…",
      s_update_launching: "Launching installer… The app will now close.",
      s_update_opened_browser: "Opened release page in your browser.",
      profile_confirm_del: "Delete this character profile?",
      ai_stop: "Stop",
      ai_cancelled: "AI request cancelled",
      equip_slot: "Equip to slot",
      equipped_ok: "Equipped",
      ggg_notice: "This product isn't affiliated with or endorsed by Grinding Gear Games in any way.",
    }
  };

  const MANUAL_STAT_KEYS = [
    "Life", "EnergyShield", "Mana", "Spirit", "CombinedDPS",
    "Armour", "Evasion", "FireResist", "ColdResist", "LightningResist", "ChaosResist",
    "Str", "Dex", "Int",
  ];

  let state = {
    settings: null,
    leagues: [],
    manual: null,
    analysis: null,
    trade: [],
    goals: [],
    chat: [],
    profiles: [],
    activeProfileId: "default",
    aiThinking: false,
    aiStreamingText: "",
    aiRetryText: "",
    aiError: null,
    detectedClientLog: "",
    recentClientChars: [],
    compare: null,
    compareAi: "",
    compareAiThinking: false,
    compareAiStreaming: "",
    compareAiRetryText: "",
    priceCheck: null,
    priceCheckLoading: false,
    updateInfo: null,
    updateChecking: false,
    updateProgress: null,
    updateError: "",
    highlightTradeSlot: "",
    selectedSlot: null,
    captureMode: false,
    oauthEmailTpl: "",
  };
  let draftKeys = {};
  let draftModels = {};
  let curModalProvider = "gemini";

  const $ = (id) => document.getElementById(id);
  const tr = (k) => (I18N[state.settings?.language || "uk"] || I18N.uk)[k] || k;
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const api = () => window.pywebview.api;
  const fill = (k, vars) => tr(k).replace(/\{(\w+)\}/g, (_, v) => vars[v] ?? "");
  const slotLabel = (s) => tr("slots")[s] || s;
  const itemName = (it) => it?.name || it?.title || "";
  // Backend texts carry the English slot name; show it in the interface language
  const locSlot = (text, slot) => String(text ?? "").replace(slot || /$^/, (m, at) => (at ? slotLabel(slot).toLowerCase() : slotLabel(slot)));

  const ICONS = {
    "Weapon 1": '<path d="M18 4l2 2-9 9-2-2 9-9z"/><path d="M7 13l4 4M4 20l4-4"/>',
    "Helmet": '<path d="M5 13a7 7 0 0 1 14 0v5H5v-5z"/><path d="M9 13h6"/>',
    "Body Armour": '<path d="M8 4l4 2 4-2 4 3-2 4v9H6v-9L4 7l4-3z"/>',
    "Gloves": '<path d="M8 12V6a1.5 1.5 0 0 1 3 0v4m0-4.5a1.5 1.5 0 0 1 3 0V11m0-4a1.5 1.5 0 0 1 3 0v8a5 5 0 0 1-5 5H9a4 4 0 0 1-4-4v-3a1.5 1.5 0 0 1 3 0"/>',
    "Boots": '<path d="M7 4h6v8l5 2.5V19H5v-3l2-1.5V4z"/><path d="M7 7.5h6"/>',
    "Amulet": '<path d="M7 4c0 4 2.2 7 5 7s5-3 5-7"/><path d="M12 11l4 4.5-4 4.5-4-4.5z"/>',
    "Ring 1": '<circle cx="12" cy="14" r="6"/><path d="M12 4l3 3-3 2-3-2z"/>',
    "Belt": '<rect x="3" y="9" width="18" height="6" rx="2"/><rect x="9" y="8" width="6" height="8" rx="1"/>',
    Life: '<path d="M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.5-7 10-7 10z"/>',
    "Energy Shield": '<path d="M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6l7-3z"/>',
    Mana: '<path d="M12 3.5S6 10.2 6 14.5a6 6 0 0 0 12 0c0-4.3-6-11-6-11z"/>',
    Spirit: '<path d="M12 3l2.8 6 6.2.8-4.5 4.2 1.1 6.2-5.6-3-5.6 3L7.5 14 3 9.8 9.2 9z"/>',
    DPS: '<path d="M14.5 4.5l5 5M4 20l5-5M15 4l5 5-9.5 9.5-5-5z"/>',
    EHP: '<path d="M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6l7-3z"/><path d="M9 12l2 2 4-4"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.8-3.8"/>',
    check: '<path d="M20 6L9 17l-5-5"/>',
    chevron: '<path d="M6 9l6 6 6-6"/>',
  };
  ICONS["Weapon 2"] = ICONS["Weapon 1"];
  ICONS.skill_gem = ICONS.support_gem = ICONS.uncut_gem = ICONS.jewel = '<path d="M7 4h10l4 6-9 10L3 10l4-6z"/><path d="M3 10h18M9 10l3 10 3-10"/>';
  ICONS.waystone = ICONS.tablet = '<path d="M9 5L4 7v12l5-2 6 2 5-2V5l-5 2-6-2z"/><path d="M9 5v12M15 7v12"/>';
  ICONS.flask = ICONS.charm = '<path d="M10 3h4M11 3v5l-4 7a4 4 0 0 0 3.5 6h3a4 4 0 0 0 3.5-6l-4-7V3"/><path d="M8 14h8"/>';
  ICONS["Ring 2"] = ICONS["Ring 1"];
  const ITEM_ICON = '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9L12 3z"/><path d="M4 7.5l8 4.5 8-4.5M12 12v9"/>';
  const icon = (k) => `<svg class="ico" aria-hidden="true" viewBox="0 0 24 24">${ICONS[k] || ITEM_ICON}</svg>`;

  function toast(msg, kind = "ok") {
    const el = $("app-toast");
    el.textContent = msg;
    el.className = `app-toast ${kind}`;
    el.hidden = false;
    clearTimeout(toast._t);
    toast._t = setTimeout(() => { el.hidden = true; }, 3200);
  }

  function applyI18n() {
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      el.textContent = tr(el.dataset.i18n);
    });
    document.querySelectorAll("[data-i18n-ph]").forEach((el) => {
      el.placeholder = tr(el.dataset.i18nPh);
    });
    document.documentElement.lang = state.settings?.language || "uk";
  }

  // Safe lightweight Markdown -> HTML renderer (fenced code, tables, safe links, inline code protection)
  function renderMd(md) {
    if (!md) return "";
    const lines = String(md).replace(/\r\n/g, "\n").split("\n");
    let out = "";
    let list = null;
    let inFence = false;
    let fenceBuf = [];
    const inline = (s) => {
      const codes = [];
      let t = esc(s).replace(/`([^`]+)`/g, (_, c) => {
        codes.push(`<code>${c}</code>`);
        return `\u0000C${codes.length - 1}\u0000`;
      });
      t = t.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, (_, lbl, url) =>
        `<a href="#" data-ext-url="${url}">${lbl}</a>`
      );
      t = t.replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>");
      t = t.replace(/\*([^*]+)\*/g, "<i>$1</i>");
      return t.replace(/\u0000C(\d+)\u0000/g, (_, idx) => codes[Number(idx)]);
    };
    const isTableSep = (s) => /^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$/.test(s);
    const splitRow = (s) => s.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim());
    const closeList = () => { if (list) { out += `</${list}>`; list = null; } };

    for (let i = 0; i < lines.length; i++) {
      const raw = lines[i];
      const line = raw.trimEnd();
      if (line.trim().startsWith("```")) {
        if (inFence) {
          out += `<pre><code>${esc(fenceBuf.join("\n"))}</code></pre>`;
          fenceBuf = [];
          inFence = false;
        } else {
          closeList();
          inFence = true;
        }
        continue;
      }
      if (inFence) {
        fenceBuf.push(raw);
        continue;
      }
      if (!line.trim()) { closeList(); continue; }
      if (line.includes("|") && i + 1 < lines.length && isTableSep(lines[i + 1])) {
        closeList();
        const headers = splitRow(line);
        out += `<table class="md-table"><thead><tr>${headers.map((h) => `<th>${inline(h)}</th>`).join("")}</tr></thead><tbody>`;
        i += 2;
        while (i < lines.length && lines[i].trim() && lines[i].includes("|")) {
          const cells = splitRow(lines[i]);
          out += `<tr>${cells.map((c) => `<td>${inline(c)}</td>`).join("")}</tr>`;
          i++;
        }
        out += "</tbody></table>";
        i--;
        continue;
      }
      let m;
      if ((m = line.match(/^#{1,3}\s+(.*)$/))) {
        closeList();
        out += `<h3>${inline(m[1])}</h3>`;
      } else if ((m = line.match(/^[-*]\s+(.*)$/))) {
        if (list !== "ul") { closeList(); out += "<ul>"; list = "ul"; }
        out += `<li>${inline(m[1])}</li>`;
      } else if ((m = line.match(/^\d+\.\s+(.*)$/))) {
        if (list !== "ol") { closeList(); out += "<ol>"; list = "ol"; }
        out += `<li>${inline(m[1])}</li>`;
      } else {
        closeList();
        out += `<p>${inline(line)}</p>`;
      }
    }
    if (inFence) {
      out += `<pre><code>${esc(fenceBuf.join("\n"))}</code></pre>`;
    }
    closeList();
    return out;
  }

  function wireMdLinks(container) {
    if (!container) return;
    container.querySelectorAll("a[data-ext-url]").forEach((a) => {
      a.onclick = (e) => {
        e.preventDefault();
        api().open_url(a.dataset.extUrl);
      };
    });
  }

  function switchView(name) {
    document.querySelectorAll(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.view === name));
    document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === `view-${name}`));
  }

  function switchImportTab(name) {
    document.querySelectorAll("#import-tabs .seg").forEach((b) => b.classList.toggle("active", b.dataset.itab === name));
    document.querySelectorAll(".itab").forEach((t) => t.classList.toggle("active", t.id === `itab-${name}`));
  }

  function fmtNum(v) {
    if (v === undefined || v === null || Number.isNaN(v)) return "—";
    return Math.round(v).toString().replace(/\B(?=(\d{3})+(?!\d))/g, " ");
  }

  function renderBadge() {
    const a = state.analysis;
    const badge = $("char-badge");
    const who = a?.name || a?.ascendancy || a?.class_name || "Exile";
    const caps = who.match(/\p{Lu}/gu) || [];
    $("badge-avatar").textContent = a ? (caps.length > 1 ? caps.slice(0, 2).join("") : who.slice(0, 2).toUpperCase()) : "?";
    if (!a) {
      badge.classList.add("empty");
      $("badge-title").textContent = tr("no_char");
      $("badge-meta").textContent = tr("no_char_hint");
      return;
    }
    badge.classList.remove("empty");
    const srcLabel = { manual: "Ctrl+C", oauth: "OAuth", pob: "PoB2" }[a.source] || a.source;
    const cls = a.ascendancy || a.class_name || "Exile";
    badge.title = srcLabel;
    if (a.name) {
      $("badge-title").textContent = a.name;
      $("badge-meta").textContent = `${cls} · ${tr("level")} ${a.level}`;
    } else {
      $("badge-title").textContent = cls;
      $("badge-meta").textContent = `${tr("level")} ${a.level}`;
    }
  }

  function stripStreamingJson(md) {
    let s = String(md || "");
    s = s.replace(/```json[\s\S]*?```/gi, "");
    const openIdx = s.search(/```json\b/i);
    if (openIdx !== -1) s = s.slice(0, openIdx);
    return s.trim();
  }

  function renderUpdatePill() {
    const btn = $("btn-update-pill");
    if (!btn) return;
    const u = state.updateInfo;
    if (u && u.available && u.latest) {
      btn.textContent = `↑ ${u.latest}`;
      btn.title = `${tr("update_available")}: ${u.latest}`;
      btn.hidden = false;
    } else {
      btn.hidden = true;
    }
    renderUpdateBox();
  }

  function renderUpdateBox() {
    const verEl = $("s-cur-ver");
    if (verEl && state.settings?.version) {
      verEl.textContent = "v" + state.settings.version;
    }
    const statusEl = $("s-update-status");
    const notesEl = $("s-update-notes");
    const progEl = $("s-update-progress");
    const fillEl = $("s-update-progress-fill");
    const chkBtn = $("btn-check-updates");
    const instBtn = $("btn-install-update");
    const openBtn = $("btn-open-release");
    if (!statusEl || !chkBtn || !instBtn || !openBtn) return;

    const u = state.updateInfo;
    const p = state.updateProgress;
    const hasUpdate = !!(u && u.available && u.latest);
    const busy = !!p;

    chkBtn.disabled = !!state.updateChecking || busy;
    instBtn.hidden = !hasUpdate;
    instBtn.disabled = busy;
    openBtn.hidden = !(u && u.url);

    if (p) {
      if (p.stage === "launching") {
        statusEl.textContent = tr("s_update_launching");
      } else {
        const pct = Math.max(0, Math.min(100, Number(p.percent || 0)));
        statusEl.textContent = `${tr("s_update_downloading")} ${pct}%`;
      }
      if (progEl) progEl.hidden = false;
      if (fillEl) fillEl.style.width = `${Math.max(0, Math.min(100, Number(p.percent || 0)))}%`;
    } else {
      if (progEl) progEl.hidden = true;
      if (fillEl) fillEl.style.width = "0%";
      if (state.updateChecking) {
        statusEl.textContent = tr("s_checking_updates");
      } else if (state.updateError) {
        statusEl.textContent = `✕ ${state.updateError}`;
      } else if (hasUpdate) {
        statusEl.textContent = `${tr("s_update_found")}: ${u.latest}`;
      } else if (u && u.latest) {
        statusEl.textContent = `✓ ${tr("s_up_to_date")} (${u.latest})`;
      } else {
        statusEl.textContent = "";
      }
    }

    if (notesEl) {
      const notes = hasUpdate && u.notes ? String(u.notes).trim() : "";
      notesEl.innerHTML = renderMd(notes);
      wireMdLinks(notesEl);
      notesEl.hidden = !notes;
    }
  }

  function renderProfiles() {
    const sel = $("profile-select");
    const delBtn = $("btn-profile-del");
    if (!sel) return;
    const list = state.profiles || [];
    if (!list.length) {
      sel.innerHTML = `<option value="default">${esc(tr("profile_default"))}</option>`;
      if (delBtn) delBtn.disabled = true;
      return;
    }
    sel.innerHTML = list.map((p) => {
      const label = p.name
        ? `${p.name} (Lv ${p.level || 1})`
        : `${p.class_name || tr("profile_default")} (Lv ${p.level || 1})`;
      return `<option value="${esc(p.id)}">${esc(label)}</option>`;
    }).join("");
    sel.value = state.activeProfileId || list[0].id;
    if (delBtn) delBtn.disabled = list.length <= 1;
  }

  const RES = [["fire_res", "Fire"], ["cold_res", "Cold"], ["lightning_res", "Lightning"], ["chaos_res", "Chaos"]];
  const pctText = (v) => `${v < 0 ? "−" : ""}${Math.abs(Math.round(v))}%`;

  // The one thing to fix first; issues arrive sorted by severity
  function headline(a) {
    const weak = a.slots.find((s) => s.weakest)?.slot || "";
    const lower = (x) => slotLabel(x).toLowerCase();
    const i = a.issues[0];
    if (!i) return { label: weak ? fill("hl_next", { slot: lower(weak) }) : "", strong: tr("no_issues"), slot: weak };
    const out = { label: weak ? fill("hl_weakest", { slot: lower(weak) }) : "", strong: locSlot(i.text, i.params.slot), rest: "", slot: weak };
    if (i.key === "res_uncapped") {
      const [k, name] = RES.slice(0, 3).reduce((m, r) => (a.res[r[0]] < a.res[m[0]] ? r : m));
      out.strong = `${name} Resistance ${pctText(a.res[k])}`;
      out.rest = fill("hl_missing", { n: Math.round(75 - a.res[k]) });
    } else if (i.key === "low_pool") {
      out.strong = `Life + ES ${fmtNum(a.pool)}`;
      out.rest = fill("hl_pool", { lv: a.level, n: fmtNum(a.pool_target) });
    } else if (i.key === "empty_slot" || i.key === "low_rarity") {
      out.label = slotLabel(i.params.slot);
      out.slot = i.params.slot;
    }
    return out;
  }

  const sectionHead = (title, note = "") => `<div class="section-head"><h2>${esc(title)}</h2>${note}</div>`;
  const tradeBtn = (slot) => (slot ? `<button class="btn-secondary small" data-trade-slot="${esc(slot)}">${icon("search")}${esc(tr("find_trade"))}</button>` : "");

  function resCard(a, title, after) {
    const w = (v) => Math.max(0, Math.min(100, (v / 75) * 100));
    return `<section class="card">${sectionHead(title, `<span class="note">${esc(tr("cap"))}</span>`)}
      <div class="res-list">${RES.filter(([k]) => !(k === "chaos_res" && a.ci)).map(([k, name]) => {
        const cur = a.res[k] ?? 0;
        const to = after?.[k] ?? cur;
        const val = to === cur ? pctText(cur) : `<span class="old">${pctText(cur)} →</span> <span class="${to > cur ? "pos" : "neg"}">${pctText(to)}</span>`;
        const base = Math.min(w(cur), w(to));
        return `<div>
          <div class="res-head"><span>${name} Resistance</span><b class="${to === cur && cur < 0 ? "neg" : ""}">${val}</b></div>
          <div class="res-track"><i class="${cur >= 75 && to >= 75 ? "capped" : ""}" style="width:${base}%"></i>${to === cur ? "" : `<i class="${to > cur ? "gain" : "loss"}" style="width:${Math.max(w(cur), w(to)) - base}%"></i>`}</div>
        </div>`;
      }).join("")}</div></section>`;
  }

  function renderOverview() {
    const el = $("view-overview");
    const a = state.analysis;
    if (!a) {
      el.innerHTML = `
        <div class="empty-state">
          <h2>${esc(tr("welcome_title"))}</h2>
          <p class="muted">${esc(tr("welcome_sub"))}</p>
          <div class="step-cards">
            <button class="step-card" data-jump="manual"><b>${esc(tr("w_manual_t"))}</b><span>${esc(tr("w_manual_d"))}</span></button>
            <button class="step-card" data-jump="oauth"><b>${esc(tr("w_oauth_t"))}</b><span>${esc(tr("w_oauth_d"))}</span></button>
            <button class="step-card" data-jump="pob"><b>${esc(tr("w_pob_t"))}</b><span>${esc(tr("w_pob_d"))}</span></button>
          </div>
        </div>`;
      el.querySelectorAll(".step-card").forEach((c) => {
        c.onclick = () => { switchView("import"); switchImportTab(c.dataset.jump); };
      });
      return;
    }
    const top = headline(a);
    const goals = (state.goals || []).filter((g) => !g.done).slice(0, 3);
    const slots = [...a.slots].sort((x, y) => GEAR_SLOTS.indexOf(x.slot) - GEAR_SLOTS.indexOf(y.slot));
    const topRarity = a.slots.find((s) => s.slot === top.slot)?.item?.rarity;
    const st = a.stats || {};
    const stats = [["Life", st.Life], ["Energy Shield", st.EnergyShield], ["Mana", st.Mana], ["Spirit", st.Spirit], ["DPS", st.CombinedDPS ?? st.TotalDPS ?? st.FullDPS]];
    if (st.TotalEHP) stats.push(["EHP", st.TotalEHP]);

    el.innerHTML = `
      <div class="dashboard">
        <div class="col">
          <section class="card finding">
            ${top.label ? `<div class="finding-top">
              <div class="finding-slot"><span class="tile rarity-${esc(topRarity || "Normal")}">${icon(top.slot)}</span><span class="finding-label">${esc(top.label)}</span></div>
              ${tradeBtn(top.slot)}
            </div>` : ""}
            <h1 class="headline"><strong>${esc(top.strong)}</strong>${esc(top.rest || "")}</h1>
          </section>

          ${goals.length ? `
          <section class="card">
            ${sectionHead(tr("nav_goals"), `<button class="btn-link" id="btn-jump-goals">${esc(tr("goals_all_link"))}</button>`)}
            <div class="goals-list">${goals.map((g) => `
              <div class="goal-row">
                <input type="checkbox" class="goal-check" data-toggle-gid="${esc(g.id)}" aria-label="${esc(locSlot(g.title, g.slot))}" />
                <div class="goal-body">
                  <div class="goal-title">${esc(locSlot(g.title, g.slot))}</div>
                  ${g.details ? `<div class="goal-details">${esc(g.details)}</div>` : ""}
                </div>
                ${tradeBtn(g.slot)}
              </div>`).join("")}</div>
          </section>` : ""}

          <div class="grid-2">
            ${resCard(a, tr("res_short"))}
            <section class="card">${sectionHead(tr("stats_title"))}
              ${stats.map(([l, v]) => `<div class="stat-row"><span>${icon(l)}${l}</span><b>${esc(fmtNum(v))}</b></div>`).join("")}
            </section>
          </div>

          ${a.issues.length > 1 ? `
          <section class="card">${sectionHead(tr("more_issues"))}
            <ul class="issue-list">${a.issues.slice(1).map((i) => `<li><span class="dot sev${i.severity}"></span>${esc(locSlot(i.text, i.params.slot))}</li>`).join("")}</ul>
          </section>` : ""}
        </div>

        <section class="card gear-panel">
          ${sectionHead(tr("gear_title"), `<span class="note">${esc(tr("score"))}</span>`)}
          <div class="gear-list">${slots.map((s) => {
            const open = s.slot === state.selectedSlot && !!s.item;
            const name = s.blocked_by || itemName(s.item) || tr("empty_slot");
            const rar = s.item && !s.blocked_by ? `rarity-${esc(s.item.rarity)}` : "muted";
            return `<button class="gear-slot${s.weakest ? (a.issues.length ? " weakest" : " weakest calm") : ""}${s.blocked_by ? " blocked" : ""}" data-slot="${esc(s.slot)}" aria-expanded="${open}" title="${esc(s.item?.title || name)}">
                <span class="gear-tile ${rar}">${icon(s.slot)}</span>
                <span class="gear-info"><span class="gear-name ${rar}">${esc(name)}</span><span class="gear-label">${esc(slotLabel(s.slot))}</span></span>
                <span class="gear-score">${s.blocked_by ? `<small>${esc(tr("blocked"))}</small>` : `${s.score == null ? "" : `<b>${esc(Math.round(s.score))}</b>`}${s.weakest ? `<small>${esc(tr("weakest"))}</small>` : ""}`}</span>
              </button>${open ? `<pre class="item-text">${esc(s.item.text)}</pre>` : ""}`;
          }).join("")}</div>
        </section>
      </div>

      ${a.skills.length ? `
      <div class="card">
        <h3>${esc(tr("skills"))}</h3>
        <div class="chip-list">
          ${a.skills.map((g) => {
            const act = g.active.map((x) => `<b>${esc(x.name)}</b> L${x.level}`).join(", ");
            const sup = g.supports.map((x) => esc(x.name)).join(", ");
            return `<span class="chip">${g.is_main ? "★ " : ""}${act}${sup ? ` <span class="muted">· ${sup}</span>` : ""}</span>`;
          }).join("")}
        </div>
      </div>` : ""}

      ${a.tree ? `
      <div class="card">
        <h3>${esc(tr("tree_title"))} (${a.tree.allocated})</h3>
        <p class="muted small">Keystones: ${esc(a.tree.keystones.map((n) => n.name).join(", ") || "—")} · Notables: ${esc(a.tree.notables.map((n) => n.name).join(", ") || "—")}</p>
        ${a.tree.nearby.length ? `<p class="muted small" style="margin-top:6px"><b>${esc(tr("nearby"))}:</b> ${esc(a.tree.nearby.slice(0, 14).map((n) => `${n.name} (${n.dist})`).join(", "))}</p>` : ""}
      </div>` : ""}
    `;
    el.querySelectorAll(".gear-slot").forEach((b) => {
      b.onclick = () => {
        state.selectedSlot = state.selectedSlot === b.dataset.slot ? null : b.dataset.slot;
        renderOverview();
      };
    });
    const jg = $("btn-jump-goals");
    if (jg) jg.onclick = () => switchView("goals");
    wireGoalContainer(el);
  }

  function catLabel(cat) {
    return tr("cat_" + (["gear", "skills", "passives", "defences"].includes(cat) ? cat : "other"));
  }

  function goalItemHtml(g) {
    return `
      <div class="goal-item ${g.done ? "done" : ""}" data-gid="${esc(g.id)}">
        <input type="checkbox" class="goal-check" data-toggle-gid="${esc(g.id)}" ${g.done ? "checked" : ""} />
        <div class="goal-body">
          <div class="goal-title">${esc(locSlot(g.title, g.slot))}</div>
          <div class="goal-meta">
            <span class="prio-badge prio-${g.priority}">P${g.priority}</span>
            <span class="cat-tag">${esc(catLabel(g.category))}</span>
            ${g.slot ? `<span class="cat-tag">${esc(slotLabel(g.slot))}</span>` : ""}
          </div>
          ${g.details ? `<div class="goal-details">${esc(g.details)}</div>` : ""}
        </div>
        <div class="goal-actions">
          ${g.slot ? `<button class="btn-secondary small" data-trade-slot="${esc(g.slot)}">${esc(tr("go_trade"))}</button>` : ""}
          <button class="btn-ghost small danger" data-del-gid="${esc(g.id)}" title="Delete">×</button>
        </div>
      </div>`;
  }

  function wireGoalContainer(container) {
    container.querySelectorAll("[data-toggle-gid]").forEach((cb) => {
      cb.onchange = async () => {
        const res = await api().toggle_goal(cb.dataset.toggleGid);
        if (res.ok) { state.goals = res.goals; renderGoals(); renderOverview(); }
      };
    });
    container.querySelectorAll("[data-del-gid]").forEach((b) => {
      b.onclick = async () => {
        const res = await api().delete_goal(b.dataset.delGid);
        if (res.ok) { state.goals = res.goals; renderGoals(); renderOverview(); }
      };
    });
    container.querySelectorAll("[data-trade-slot]").forEach((b) => {
      b.onclick = async () => {
        const slot = b.dataset.tradeSlot;
        state.highlightTradeSlot = slot;
        switchView("trade");
        const res = await api().open_goal_trade(slot);
        if (res.ok && res.trade) {
          state.trade = res.trade;
        }
        renderTrade();
        const hi = document.querySelector(".trade-row.highlight");
        if (hi) hi.scrollIntoView({ behavior: "smooth", block: "center" });
      };
    });
  }

  function renderGoals() {
    const all = state.goals || [];
    const active = all.filter((g) => !g.done);
    const done = all.filter((g) => g.done);
    const pill = $("nav-goals-pill");
    if (pill) {
      pill.textContent = `(${active.length})`;
      pill.hidden = active.length === 0;
    }
    const el = $("goals-list");
    if (!el) return;
    if (!all.length) {
      el.innerHTML = `<div class="card"><p class="muted">${esc(tr("goals_empty"))}</p></div>`;
      return;
    }
    el.innerHTML = active.map(goalItemHtml).join("") +
      (done.length ? `<div class="goals-divider">${esc(tr("goals_done_section"))} (${done.length})</div>` + done.map(goalItemHtml).join("") : "");
    wireGoalContainer(el);
  }

  function renderClientLog() {
    const stEl = $("client-log-status");
    const listEl = $("client-log-chars");
    if (!stEl || !listEl) return;
    if (!state.detectedClientLog) {
      stEl.textContent = tr("client_log_missing");
      listEl.innerHTML = "";
      return;
    }
    const locked = state.manual?.name ? ` · ${tr("client_log_locked")} ${state.manual.name}` : "";
    stEl.textContent = `${tr("client_log_found")} ${state.detectedClientLog}${locked}`;
    const chars = state.recentClientChars || [];
    listEl.innerHTML = chars.map((c) => {
      const isCur = state.manual?.name && state.manual.name.toLowerCase() === c.name.toLowerCase();
      return `<button class="chip ${isCur ? "active" : ""}" data-clog-name="${esc(c.name)}" data-clog-cls="${esc(c.class_name)}" data-clog-lvl="${c.level}">
        <b>${esc(c.name)}</b> <span class="muted">${esc(c.class_name)} · Lv ${c.level}</span>
      </button>`;
    }).join("");
    listEl.querySelectorAll("[data-clog-name]").forEach((b) => {
      b.onclick = async () => {
        const res = await api().apply_client_character(b.dataset.clogName, b.dataset.clogCls, Number(b.dataset.clogLvl));
        if (res.ok) {
          state.manual = res.manual;
          state.analysis = res.analysis;
          renderAll();
          toast(`✓ ${b.dataset.clogName} (Lv ${b.dataset.clogLvl})`, "ok");
        }
      };
    });
  }

  function renderManual() {
    const m = state.manual || { items: {}, stats: {}, skills: [], gear_count: 0, gear_total: 10 };
    $("toggle-capture").checked = !!state.captureMode;
    $("nav-capture-pill").hidden = !state.captureMode;
    $("gear-count").textContent = `${m.gear_count || 0} / ${m.gear_total || 10}`;

    const blockedMap = state.analysis?.blocked_slots || {};
    $("manual-slots").innerHTML = GEAR_SLOTS.map((slot) => {
      const it = (m.items || {})[slot];
      const bReason = !it && blockedMap[slot];
      if (bReason) {
        return `<div class="slot-chip blocked" title="${esc(bReason)}">
          <span class="slot-chip-name muted"><b>${esc(slotLabel(slot))}:</b> ${esc(tr("blocked"))}</span>
        </div>`;
      }
      return `<div class="slot-chip ${it ? "filled" : ""}">
        <span class="slot-chip-name ${it ? `rarity-${it.rarity}` : "muted"}"><b>${esc(slotLabel(slot))}:</b> ${it ? esc(it.title) : "—"}</span>
        ${it ? `<button data-rm-slot="${esc(slot)}" title="Remove">×</button>` : ""}
      </div>`;
    }).join("");
    $("manual-slots").querySelectorAll("button[data-rm-slot]").forEach((b) => {
      b.onclick = async () => {
        const res = await api().remove_manual_item(b.dataset.rmSlot);
        if (res.ok) { state.manual = res.manual; state.analysis = res.analysis; renderAll(); }
      };
    });

    $("m-name").value = m.name || "";
    $("m-class").value = m.class_name || "";
    $("m-level").value = m.level || 1;
    MANUAL_STAT_KEYS.forEach((k) => {
      const inp = $(`m-${k}`);
      if (inp) inp.value = (m.stats || {})[k] ?? "";
    });

    const skills = m.skills || [];
    $("manual-skills-card").hidden = skills.length === 0;
    $("manual-skills-list").innerHTML = skills.map((sk, idx) => `
      <span class="chip"><b>${esc(sk.active || "?")}</b> L${sk.level || 1}${sk.supports?.length ? ` <span class="muted">· ${esc(sk.supports.join(", "))}</span>` : ""}
        <button data-rm-sk="${idx}">×</button>
      </span>`).join("");
    $("manual-skills-list").querySelectorAll("button[data-rm-sk]").forEach((b) => {
      b.onclick = async () => {
        const res = await api().remove_manual_skill(Number(b.dataset.rmSk));
        if (res.ok) { state.manual = res.manual; state.analysis = res.analysis; renderAll(); }
      };
    });
  }

  function renderOAuth() {
    const s = state.settings;
    if (!s) return;
    $("oauth-client-id").value = s.oauth_client_id || "";
    $("oauth-email").value = s.oauth_contact_email || "";
    const pill = $("oauth-state-pill");
    pill.textContent = s.oauth_signed_in ? tr("oauth_connected") : tr("oauth_disconnected");
    pill.className = `status-pill ${s.oauth_signed_in ? "ok" : ""}`;
    $("oauth-email-tpl").textContent = state.oauthEmailTpl || "";
  }

  function renderChat() {
    const el = $("ai-stream");
    const sendBtn = $("btn-chat-send");
    const chatIn = $("chat-input");
    const clearBtn = $("btn-chat-clear");
    const stopBtn = $("btn-ai-stop");
    if (sendBtn) sendBtn.disabled = !!state.aiThinking;
    if (chatIn) chatIn.disabled = !!state.aiThinking;
    if (clearBtn) clearBtn.disabled = !!state.aiThinking;
    if (stopBtn) stopBtn.hidden = !state.aiThinking;
    if (!state.chat.length && !state.aiThinking && !state.aiStreamingText && !state.aiError) {
      el.innerHTML = `<div class="msg"><p class="muted">${esc(tr("ai_empty"))}</p></div>`;
      return;
    }
    const errHtml = state.aiError ? `
      <div class="msg error-card">
        ${state.aiError.question ? `<div class="err-q">${esc(state.aiError.question)}</div>` : ""}
        <div class="err-text"><b>Error:</b> ${esc(state.aiError.error)}</div>
        <div class="btn-row">
          <button class="btn-primary small" id="btn-ai-retry">${esc(tr("ai_retry_btn"))}</button>
          ${state.aiError.question ? `<button class="btn-secondary small" id="btn-ai-edit">${esc(tr("ai_edit_btn"))}</button>` : ""}
        </div>
      </div>` : "";
    const thinkingText = state.aiRetryText || tr("ai_thinking");
    let streamHtml = "";
    if (state.aiThinking) {
      const cleanStream = state.aiStreamingText ? stripStreamingJson(state.aiStreamingText) : "";
      if (cleanStream) {
        streamHtml = `<div class="msg md streaming">${renderMd(cleanStream)}<span class="streaming-cursor"></span></div>`;
      } else {
        streamHtml = `<div class="msg muted">${esc(thinkingText)}</div>`;
      }
    }
    el.innerHTML = state.chat.map((m) =>
      m.role === "user"
        ? `<div class="msg user">${esc(m.content)}</div>`
        : `<div class="msg md">${renderMd(m.content)}</div>`
    ).join("") + streamHtml + errHtml;
    wireMdLinks(el);
    const rb = $("btn-ai-retry");
    if (rb) {
      rb.onclick = async () => {
        state.aiError = null;
        state.aiRetryText = "";
        state.aiStreamingText = "";
        state.aiThinking = true;
        renderChat();
        const res = await api().retry_last_ai();
        if (!res.ok) {
          state.aiThinking = false;
          toast(res.error, "err");
          renderChat();
        } else if (res.full_chat) {
          state.chat = res.full_chat;
          renderChat();
        }
      };
    }
    const eb = $("btn-ai-edit");
    if (eb && state.aiError?.question) {
      eb.onclick = () => {
        $("chat-input").value = state.aiError.question;
        $("chat-input").focus();
        state.aiError = null;
        renderChat();
      };
    }
    el.scrollTop = el.scrollHeight;
  }

  function renderTrade() {
    const el = $("trade-list");
    if (!state.trade.length) {
      el.innerHTML = `<div class="card"><p class="muted">${esc(tr("trade_empty"))}</p></div>`;
      return;
    }
    const hiSlot = (state.highlightTradeSlot || "").toLowerCase();
    el.innerHTML = state.trade.map((r) => {
      const isHi = hiSlot && String(r.slot || "").toLowerCase() === hiSlot;
      return `
      <div class="trade-row${isHi ? " highlight" : ""}" data-slot="${esc(r.slot)}">
        <div class="trade-slot">${esc(slotLabel(r.slot))}</div>
        <div class="trade-what">${esc(r.what)}</div>
        <div class="muted" style="text-align:center">${r.total ?? "…"}</div>
        <div class="trade-price">${esc(r.price)}</div>
        <div class="trade-src">${esc(r.source)}</div>
        <button class="btn-secondary small" ${r.url ? `data-url="${esc(r.url)}"` : "disabled"}>${esc(tr("trade_open"))}</button>
      </div>`;
    }).join("");
    el.querySelectorAll("button[data-url]").forEach((b) => {
      b.onclick = () => api().open_url(b.dataset.url);
    });
  }

  function fmtStatVal(v) {
    if (v === undefined || v === null) return "0";
    const n = Number(v);
    if (Number.isNaN(n)) return esc(v);
    return Number.isInteger(n) ? String(n) : String(Math.round(n * 100) / 100);
  }

  function renderCompare() {
    const c = state.compare;
    const a = state.analysis;
    const worn = !!c?.current?.text && c.current.text === c.new?.text;
    $("btn-cmp-price").disabled = !c?.new || !!state.priceCheckLoading;
    $("btn-cmp-ai").disabled = !c?.new || !!state.compareAiThinking;
    $("btn-cmp-ai").hidden = !!state.compareAiThinking;
    $("btn-cmp-ai-stop").hidden = !state.compareAiThinking;
    const eqBtn = $("btn-cmp-equip");
    eqBtn.hidden = !c?.slot || worn || ["noslot", "blocked", "unid"].includes(c.verdict);
    if (!eqBtn.hidden) eqBtn.querySelector("span").textContent = `${tr("equip_slot")} (${slotLabel(c.slot)})`;

    const ai = $("compare-ai");
    const aiText = state.compareAiThinking ? state.compareAiStreaming : state.compareAi;
    ai.innerHTML = aiText
      ? `<section class="card md">${sectionHead("AI")}${renderMd(aiText)}${state.compareAiThinking ? '<span class="streaming-cursor"></span>' : ""}</section>`
      : state.compareAiThinking ? `<div class="card muted">${esc(state.compareAiRetryText || tr("compare_ai_thinking"))}</div>` : "";
    wireMdLinks(ai);

    if (!c) {
      $("compare-head").innerHTML = `<span class="tile">${icon("search")}</span><span class="finding-label">Ctrl+C</span>`;
      $("compare-title").textContent = tr("compare_empty");
      $("compare-body").innerHTML = "";
      $("compare-side").innerHTML = a ? resCard(a, tr("res_short")) : "";
      return;
    }
    const scored = ["up", "side", "down"].includes(c.verdict);
    const paired = !!c.current && !worn && (scored || ["check_unique", "mismatch"].includes(c.verdict));
    const rarity = (it) => `rarity-${esc(it?.rarity || "Normal")}`;
    const span = (it) => `<span class="${rarity(it)}">${esc(itemName(it))}</span>`;
    // gems, currency etc. have no slot: the backend names the category instead of a verdict
    const verdict = worn ? tr("compare_cur") : c.verdict === "noslot" ? c.verdict_text : tr(`vt_${c.verdict}`);
    $("compare-head").innerHTML = `<span class="tile ${rarity(c.new)}">${icon(c.slot || c.category)}</span>
      <span class="verdict"><b class="vt-${worn ? "up" : esc(c.verdict)}">${worn || c.verdict === "up" ? icon("check") : ""}${esc(verdict)}</b>${c.slot ? `<small>${esc(slotLabel(c.slot))}</small>` : ""}</span>`;
    $("compare-title").innerHTML = (paired
      ? esc(tr("hl_replace")).replace("{a}", () => span(c.new)).replace("{b}", () => span(c.current))
      : span(c.new)) + (scored || c.verdict === "noslot" ? "" : `<p class="note">${esc(c.verdict_text)}</p>`);

    const about = [["cmp_what", c.what_it_is], ["cmp_where", c.where_to_use]].filter(([, text]) => text && !worn);
    const notes = worn ? [] : (c.notes || []).filter(Boolean);
    const diff = worn ? [] : c.diff || [];
    const col = (label, it) => `<th class="num"><small>${esc(label)}</small>${it ? `${span(it)}${it.base && it.base !== itemName(it) ? `<small>${esc(it.base)}</small>` : ""}` : `<span class="muted">${esc(tr("empty_slot"))}</span>`}</th>`;
    const texts = [c.new, paired ? c.current : null].filter((it) => it?.text);
    $("compare-body").innerHTML = `
      ${about.length || notes.length ? `<section class="card explain-card">
        ${about.map(([key, text]) => `<div class="${key}"><small>${esc(tr(key))}</small><p>${esc(text)}</p></div>`).join("")}
        ${notes.length ? `<div><small>${esc(tr("cmp_notes"))}</small><ul class="issue-list">${notes.map((n) => `<li><i class="dot sev2"></i>${esc(n)}</li>`).join("")}</ul></div>` : ""}
      </section>` : ""}
      ${diff.length ? `<section class="card"><table class="compare-table">
        <thead><tr><th><small>${esc(tr("stat"))}</small></th>${col(tr("compare_new"), c.new)}${col(tr("compare_cur"), c.current)}<th class="num"><small>${esc(tr("compare_diff"))}</small></th></tr></thead>
        <tbody>${diff.map((d) => `<tr><td>${esc(d.label)}</td><td class="num">${fmtStatVal(d.new)}</td><td class="num worn">${fmtStatVal(d.cur)}</td><td class="num ${d.delta > 0 ? "pos" : d.delta < 0 ? "neg" : "muted"}">${d.delta > 0 ? "+" : ""}${fmtStatVal(d.delta)}</td></tr>`).join("")}</tbody>
      </table></section>` : ""}
      ${texts.length ? `<div class="${texts.length > 1 ? "grid-2" : "slot"}">${texts.map((it) => `<details class="item-card"><summary><span>${span(it)}<small>${esc(tr("full_text"))}</small></span>${icon("chevron")}</summary><pre class="item-text">${esc(it.text)}</pre></details>`).join("")}</div>` : ""}`;

    const pc = state.priceCheck;
    let price = "";
    if (state.priceCheckLoading) {
      price = `<section class="card price-card muted">${esc(tr("price_checking"))}</section>`;
    } else if (pc) {
      price = `<section class="card price-card">
        ${sectionHead(tr("price_title"), `<span class="note">${esc(pc.league || "")}</span>`)}
        <div class="price-main"><b>${esc(pc.price_text || "—")}</b><span class="note">${pc.total ?? 0} ${esc(tr("price_listings"))}</span></div>
        ${pc.filters_used?.length ? `<small class="muted">${esc(tr("price_filters"))}</small><div class="price-chips">${pc.filters_used.map((f) => `<span class="pill">${esc(f)}</span>`).join("")}</div>` : ""}
        <button class="btn-secondary small" ${pc.url ? `data-pc-url="${esc(pc.url)}"` : "disabled"}>${icon("search")}${esc(tr("open_trade"))}</button>
      </section>`;
    }
    const side = $("compare-side");
    // gear: resistances after the swap come first; anything else: the price does
    const res = a ? resCard(a, tr(paired ? "res_after" : "res_short"), paired ? c.res_after : null) : "";
    side.innerHTML = c.slot ? res + price : price + res;
    side.querySelectorAll("button[data-pc-url]").forEach((b) => {
      b.onclick = () => api().open_url(b.dataset.pcUrl);
    });
  }

  function renderLeagues() {
    const sel = $("league-select");
    const cur = state.settings?.league || sel.value;
    sel.innerHTML = (state.leagues.length ? state.leagues : ["Standard"])
      .map((l) => `<option value="${esc(l)}">${esc(l)}</option>`).join("");
    if (cur && state.leagues.includes(cur)) sel.value = cur;
  }

  function renderAll() {
    applyI18n();
    if (state.settings?.version && $("app-ver")) {
      $("app-ver").textContent = "v" + state.settings.version;
    }
    renderUpdatePill();
    renderProfiles();
    renderBadge();
    renderGoals();
    renderOverview();
    renderManual();
    renderClientLog();
    renderOAuth();
    renderChat();
    renderTrade();
    renderCompare();
    renderLeagues();
    if (state.settings) {
      $("budget-input").value = state.settings.budget_amount ?? 10;
      $("currency-select").value = state.settings.budget_currency || "exalted";
    }
  }

  // Events pushed from Python backend
  window.onAppEvent = (ev) => {
    const { type, data } = ev || {};
    if (type === "leagues") {
      state.leagues = data.leagues || [];
      if (state.settings) state.settings.league = data.selected;
      renderLeagues();
    } else if (type === "manual_captured") {
      state.manual = data.manual;
      state.analysis = data.analysis;
      if (data.profiles) state.profiles = data.profiles;
      renderProfiles();
      renderBadge();
      renderManual();
      renderOverview();
      toast(`✓ ${slotLabel(data.slot)}: ${data.title}`, "ok");
    } else if (type === "clipboard_compare") {
      state.compare = data;
      state.compareAi = "";
      state.compareAiThinking = false;
      state.compareAiStreaming = "";
      state.compareAiRetryText = "";
      state.priceCheck = null;
      state.priceCheckLoading = !!data?.auto_price_check;
      renderCompare();
    } else if (type === "price_check_done") {
      if (data?.compare_seq && state.compare?.compare_seq && data.compare_seq !== state.compare.compare_seq) {
        return;
      }
      state.priceCheckLoading = false;
      state.priceCheck = data || null;
      renderCompare();
    } else if (type === "profiles_update") {
      if (data?.profiles) state.profiles = data.profiles;
      if (data?.active_profile_id) state.activeProfileId = data.active_profile_id;
      renderProfiles();
    } else if (type === "update_available") {
      state.updateInfo = data || null;
      state.updateError = "";
      renderUpdatePill();
    } else if (type === "update_progress") {
      state.updateProgress = data || null;
      state.updateError = "";
      renderUpdateBox();
    } else if (type === "update_ready") {
      state.updateProgress = { stage: "launching", percent: 100 };
      state.updateError = "";
      renderUpdateBox();
      toast(tr("s_update_launching"), "ok");
    } else if (type === "update_error") {
      state.updateProgress = null;
      state.updateError = data?.error || "Update failed";
      renderUpdateBox();
      toast(state.updateError, "err");
    } else if (type === "trade_update") {
      state.trade = data || [];
      renderTrade();
    } else if (type === "goals_update") {
      state.goals = data || [];
      renderGoals();
      renderOverview();
    } else if (type === "level_up") {
      state.manual = data.manual;
      if (data.analysis) state.analysis = data.analysis;
      if (data.profiles) state.profiles = data.profiles;
      renderProfiles();
      renderBadge();
      renderManual();
      renderClientLog();
      renderOverview();
      toast(`↑ ${data.name}: Lv ${data.level}`, "ok");
    } else if (type === "ai_chunk") {
      state.aiThinking = true;
      state.aiStreamingText = data?.text || "";
      renderChat();
    } else if (type === "ai_retry") {
      state.aiStreamingText = "";
      state.aiRetryText = `${tr("ai_retry_status")} ${data.attempt}/${data.total}…`;
      $("status-text").textContent = state.aiRetryText;
      renderChat();
    } else if (type === "ai_done") {
      state.aiThinking = false;
      state.aiStreamingText = "";
      state.aiRetryText = "";
      state.aiError = null;
      state.chat = data.full_chat || [{ role: "assistant", content: data.markdown }];
      $("status-text").textContent = "";
      $("btn-analyze").disabled = false;
      renderChat();
      switchView("ai");
    } else if (type === "chat_done") {
      state.aiThinking = false;
      state.aiStreamingText = "";
      state.aiRetryText = "";
      state.aiError = null;
      state.chat = data.full_chat || [];
      $("status-text").textContent = "";
      renderChat();
    } else if (type === "ai_cancelled") {
      state.aiThinking = false;
      state.aiStreamingText = "";
      state.aiRetryText = "";
      state.aiError = null;
      if (Array.isArray(data?.full_chat)) state.chat = data.full_chat;
      $("status-text").textContent = "";
      $("btn-analyze").disabled = false;
      renderChat();
      toast(tr("ai_cancelled"), "ok");
    } else if (type === "ai_error") {
      state.aiThinking = false;
      state.aiStreamingText = "";
      state.aiRetryText = "";
      state.aiError = data;
      $("status-text").textContent = "";
      $("btn-analyze").disabled = false;
      renderChat();
      switchView("ai");
      toast(data.error, "err");
    } else if (type === "compare_ai_chunk") {
      state.compareAiThinking = true;
      state.compareAiStreaming = data?.text || "";
      renderCompare();
    } else if (type === "compare_ai_retry") {
      state.compareAiThinking = true;
      state.compareAiStreaming = "";
      state.compareAiRetryText = `${tr("ai_retry_status")} ${data.attempt}/${data.total}…`;
      renderCompare();
    } else if (type === "compare_ai_done") {
      state.compareAiThinking = false;
      state.compareAiStreaming = "";
      state.compareAiRetryText = "";
      state.compareAi = data.markdown;
      renderCompare();
    } else if (type === "compare_ai_cancelled") {
      state.compareAiThinking = false;
      state.compareAiStreaming = "";
      state.compareAiRetryText = "";
      renderCompare();
      toast(tr("ai_cancelled"), "ok");
    } else if (type === "compare_ai_error") {
      state.compareAiThinking = false;
      state.compareAiStreaming = "";
      state.compareAiRetryText = "";
      renderCompare();
      toast(data.error, "err");
    } else if (type === "oauth_done") {
      $("btn-oauth-login").disabled = false;
      if (data.ok) {
        state.settings.oauth_signed_in = true;
        renderOAuth();
        fillOAuthChars(data.characters || []);
        $("oauth-status").textContent = "OK";
        toast(tr("oauth_connected"), "ok");
      } else {
        $("oauth-status").textContent = data.error;
        toast(data.error, "err");
      }
    }
  };

  function fillOAuthChars(chars) {
    const wrap = $("oauth-chars-wrap");
    const sel = $("oauth-chars");
    if (!chars.length) { wrap.hidden = true; return; }
    wrap.hidden = false;
    sel.innerHTML = chars.map((c) => `<option value="${esc(c.name)}">${esc(c.name)} — Lv ${c.level} ${esc(c.class)} (${esc(c.league)})</option>`).join("");
  }

  // Settings modal helpers
  function openSettings() {
    const s = state.settings;
    draftKeys = {};
    draftModels = { ...(s.models || {}) };
    curModalProvider = s.provider || "gemini";
    $("s-lang").value = s.language || "uk";
    const ps = $("s-provider");
    ps.innerHTML = (s.providers || []).map((p) => `<option value="${esc(p.id)}">${esc(p.name)}</option>`).join("");
    ps.value = curModalProvider;
    loadProviderFields();
    $("s-ollama").value = s.ollama_url || "http://localhost:11434";
    $("s-watch").checked = !!s.watch_clipboard;
    $("s-popup").checked = !!s.show_popup;
    if ($("s-auto-price")) $("s-auto-price").checked = !!s.auto_price_check;
    $("s-watch-log").checked = s.watch_client_log !== false;
    $("s-log-path").value = s.client_log_path || "";
    $("s-log-path").placeholder = state.detectedClientLog || "A:\\SteamLibrary\\...\\Path of Exile 2\\logs\\Client.txt";
    $("s-test-out").textContent = "";
    renderUpdateBox();
    $("settings-modal").hidden = false;
  }
  function loadProviderFields() {
    const isOllama = curModalProvider === "ollama";
    const draft = draftKeys[curModalProvider];
    const configured = !!state.settings?.api_keys_configured?.[curModalProvider];
    const masked = state.settings?.api_keys_masked?.[curModalProvider] || "";
    const keyIn = $("s-key");
    keyIn.value = typeof draft === "string" ? draft : "";
    keyIn.disabled = isOllama;
    if (isOllama) {
      keyIn.placeholder = "";
    } else if (draft === null) {
      keyIn.placeholder = tr("key_cleared");
    } else if (configured && masked) {
      keyIn.placeholder = `${tr("key_saved_ph")} ${masked}`;
    } else {
      keyIn.placeholder = tr("key_ph");
    }
    const clearBtn = $("btn-clear-key");
    if (clearBtn) clearBtn.disabled = isOllama || (!configured && !draft);
    $("s-model").value = draftModels[curModalProvider] || state.settings.default_models[curModalProvider] || "";
  }
  function storeProviderFields() {
    const val = $("s-key").value.trim();
    if (val) {
      draftKeys[curModalProvider] = val;
    } else if (draftKeys[curModalProvider] !== null) {
      delete draftKeys[curModalProvider];
    }
    draftModels[curModalProvider] = $("s-model").value.trim();
  }

  async function handleScreenshotDataUrl(dataUrl) {
    $("btn-shot-clip").disabled = true;
    $("shot-status").textContent = tr("ai_thinking");
    try {
      const res = await api().import_screenshot_data_url(dataUrl);
      if (res.ok) {
        state.manual = res.manual;
        state.analysis = res.analysis;
        if (res.profiles) state.profiles = res.profiles;
        renderAll();
        $("shot-status").textContent = `${tr("shot_updated")} ${(res.updated || []).join(", ")}`;
        toast(tr("saved"), "ok");
      } else {
        $("shot-status").textContent = res.error;
        toast(res.error, "err");
      }
    } finally {
      $("btn-shot-clip").disabled = false;
    }
  }

  function wire() {
    $("btn-win-min").onclick = () => api().win_minimize();
    $("btn-win-max").onclick = async () => {
      const res = await api().win_toggle_maximize();
      $("window-shell").classList.toggle("maximized", !!res?.maximized);
    };
    $("btn-win-close").onclick = () => api().win_close();
    $("titlebar").ondblclick = (e) => {
      if (e.target.closest(".titlebar-controls")) return;
      $("btn-win-max").click();
    };
    $("btn-update-pill").onclick = () => {
      openSettings();
      const box = $("update-box");
      if (box) box.scrollIntoView({ behavior: "smooth", block: "nearest" });
    };
    $("btn-check-updates").onclick = async () => {
      if (state.updateChecking || state.updateProgress) return;
      state.updateChecking = true;
      state.updateError = "";
      renderUpdateBox();
      try {
        const res = await api().check_updates();
        if (res?.ok) {
          state.updateInfo = res.update_info || null;
          renderUpdatePill();
          const u = state.updateInfo;
          if (u?.available) {
            toast(`${tr("s_update_found")}: ${u.latest}`, "ok");
          } else {
            toast(tr("s_up_to_date"), "ok");
          }
        } else {
          state.updateError = res?.error || "Update check failed";
          toast(state.updateError, "err");
        }
      } catch (e) {
        state.updateError = String(e || "Update check failed");
        toast(state.updateError, "err");
      } finally {
        state.updateChecking = false;
        renderUpdateBox();
      }
    };
    $("btn-install-update").onclick = async () => {
      if (state.updateProgress) return;
      state.updateError = "";
      state.updateProgress = { stage: "downloading", percent: 0 };
      renderUpdateBox();
      try {
        const res = await api().install_update();
        if (!res?.ok) {
          state.updateProgress = null;
          state.updateError = res?.error || "Update failed";
          toast(state.updateError, "err");
          renderUpdateBox();
        } else if (res.opened_browser) {
          state.updateProgress = null;
          toast(tr("s_update_opened_browser"), "ok");
          renderUpdateBox();
        }
      } catch (e) {
        state.updateProgress = null;
        state.updateError = String(e || "Update failed");
        toast(state.updateError, "err");
        renderUpdateBox();
      }
    };
    $("btn-open-release").onclick = () => {
      if (state.updateInfo?.url) api().open_url(state.updateInfo.url);
    };

    // Profiles
    $("profile-select").onchange = async (e) => {
      const res = await api().switch_profile(e.target.value);
      if (res.ok) {
        state.profiles = res.profiles || [];
        state.activeProfileId = res.active_profile_id;
        state.manual = res.manual;
        state.analysis = res.analysis;
        state.goals = res.goals || [];
        state.chat = res.chat || [];
        state.trade = res.trade || [];
        state.priceCheck = null;
        state.priceCheckLoading = false;
        state.selectedSlot = null;
        $("pob-code").value = res.pob_code || (res.active_profile_id === "default" ? state.settings?.last_pob_code || "" : "");
        renderAll();
      } else {
        renderProfiles();
        toast(res.error, "err");
      }
    };
    $("btn-profile-add").onclick = async () => {
      const raw = window.prompt(tr("profile_new"), "");
      if (raw === null) return;
      const name = raw.trim();
      const res = await api().create_profile(name);
      if (res.ok) {
        state.profiles = res.profiles || [];
        state.activeProfileId = res.active_profile_id;
        state.manual = res.manual;
        state.analysis = res.analysis;
        state.goals = res.goals || [];
        state.chat = res.chat || [];
        state.trade = res.trade || [];
        state.priceCheck = null;
        state.priceCheckLoading = false;
        state.selectedSlot = null;
        $("pob-code").value = res.pob_code || (res.active_profile_id === "default" ? state.settings?.last_pob_code || "" : "");
        renderAll();
        toast(tr("saved"), "ok");
      } else {
        toast(res.error, "err");
      }
    };
    $("btn-profile-del").onclick = async () => {
      if ((state.profiles || []).length <= 1) return;
      if (!window.confirm(tr("profile_confirm_del"))) return;
      const res = await api().delete_profile(state.activeProfileId);
      if (res.ok) {
        state.profiles = res.profiles || [];
        state.activeProfileId = res.active_profile_id;
        state.manual = res.manual;
        state.analysis = res.analysis;
        state.goals = res.goals || [];
        state.chat = res.chat || [];
        state.trade = res.trade || [];
        state.priceCheck = null;
        state.priceCheckLoading = false;
        state.selectedSlot = null;
        $("pob-code").value = res.pob_code || (res.active_profile_id === "default" ? state.settings?.last_pob_code || "" : "");
        renderAll();
      } else {
        toast(res.error, "err");
      }
    };

    document.querySelectorAll(".nav-item").forEach((b) => { b.onclick = () => switchView(b.dataset.view); });
    document.querySelectorAll("#import-tabs .seg").forEach((b) => { b.onclick = () => switchImportTab(b.dataset.itab); });

    $("btn-open-settings").onclick = openSettings;
    $("btn-close-settings").onclick = () => { $("settings-modal").hidden = true; };
    $("btn-cancel-settings").onclick = () => { $("settings-modal").hidden = true; };
    $("settings-modal").onclick = (e) => {
      if (e.target === $("settings-modal")) $("settings-modal").hidden = true;
    };
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !$("settings-modal").hidden) {
        $("settings-modal").hidden = true;
      }
    });
    $("btn-clear-key").onclick = () => {
      draftKeys[curModalProvider] = null;
      $("s-key").value = "";
      $("s-key").placeholder = tr("key_cleared");
      $("btn-clear-key").disabled = true;
    };
    $("s-provider").onchange = () => {
      storeProviderFields();
      curModalProvider = $("s-provider").value;
      loadProviderFields();
    };
    $("btn-models-refresh").onclick = async () => {
      storeProviderFields();
      const res = await api().list_models(curModalProvider, draftKeys[curModalProvider] || "", $("s-ollama").value);
      if (res.ok) {
        $("s-model-list").innerHTML = res.models.map((m) => `<option value="${esc(m)}">`).join("");
        const cur = $("s-model").value.trim();
        if (res.models.length && (!cur || !res.models.includes(cur))) {
          const pick =
            res.models.find((m) => m === "gemini-3.5-flash-lite") ||
            res.models.find((m) => m === "gpt-6-luna") ||
            res.models.find((m) => m === "claude-sonnet-5-6") ||
            res.models.find((m) => m.includes("flash")) ||
            res.models.find((m) => m.includes("sonnet")) ||
            res.models.find((m) => m.includes("luna")) ||
            res.models[0];
          $("s-model").value = pick;
          draftModels[curModalProvider] = pick;
        }
        toast(`${tr("models_loaded")} ${res.models.length}`, "ok");
      } else {
        toast(res.error, "err");
      }
    };
    $("btn-test-llm").onclick = async () => {
      storeProviderFields();
      $("s-test-out").textContent = tr("testing");
      const res = await api().test_llm(curModalProvider, draftKeys[curModalProvider] || "", draftModels[curModalProvider] || "", $("s-ollama").value);
      $("s-test-out").textContent = res.ok ? `✓ ${res.reply}` : `✕ ${res.error}`;
    };
    $("btn-save-settings").onclick = async () => {
      storeProviderFields();
      const res = await api().save_settings({
        language: $("s-lang").value,
        provider: curModalProvider,
        api_keys: draftKeys,
        models: draftModels,
        ollama_url: $("s-ollama").value,
        watch_clipboard: $("s-watch").checked,
        show_popup: $("s-popup").checked,
        auto_price_check: $("s-auto-price") ? $("s-auto-price").checked : false,
        watch_client_log: $("s-watch-log").checked,
        client_log_path: $("s-log-path").value,
      });
      if (res.ok) {
        state.settings = res.settings;
        state.analysis = res.analysis;
        state.detectedClientLog = res.detected_client_log || "";
        state.oauthEmailTpl = res.oauth_email_template;
        $("settings-modal").hidden = true;
        renderAll();
        toast(tr("saved"), "ok");
      }
    };

    // Topbar instant persistence (league / budget / currency)
    $("league-select").onchange = async () => {
      const league = $("league-select").value;
      if (!league) return;
      const res = await api().save_settings({ league });
      if (res?.ok && res.settings) state.settings = res.settings;
    };
    $("budget-input").onchange = async () => {
      const budget_amount = Number($("budget-input").value);
      if (!Number.isFinite(budget_amount) || budget_amount <= 0) return;
      const res = await api().save_settings({ budget_amount });
      if (res?.ok && res.settings) state.settings = res.settings;
    };
    $("currency-select").onchange = async () => {
      const budget_currency = $("currency-select").value;
      const res = await api().save_settings({ budget_currency });
      if (res?.ok && res.settings) state.settings = res.settings;
    };

    // Analyze button
    $("btn-analyze").onclick = async () => {
      $("btn-analyze").disabled = true;
      $("status-text").textContent = tr("ai_thinking");
      const res = await api().run_analysis(
        Number($("budget-input").value),
        $("currency-select").value,
        $("league-select").value
      );
      if (!res.ok) {
        $("btn-analyze").disabled = false;
        $("status-text").textContent = "";
        toast(res.error, "err");
        return;
      }
      state.analysis = res.analysis;
      state.trade = res.trade || [];
      if (res.goals) state.goals = res.goals;
      if (res.ai_started) {
        state.aiThinking = true;
        state.aiRetryText = "";
        state.aiError = null;
      } else {
        $("btn-analyze").disabled = false;
        $("status-text").textContent = "";
      }
      renderAll();
    };

    // Goals
    $("goal-form").onsubmit = async (e) => {
      e.preventDefault();
      const title = $("goal-title-in").value.trim();
      if (!title) return;
      const res = await api().add_goal(title, $("goal-cat-in").value, Number($("goal-prio-in").value), "", "");
      if (res.ok) {
        $("goal-title-in").value = "";
        state.goals = res.goals;
        renderGoals();
        renderOverview();
      }
    };
    $("btn-goals-rules").onclick = async () => {
      const res = await api().refresh_goals_from_rules();
      if (res.ok) { state.goals = res.goals; renderGoals(); renderOverview(); toast(tr("saved"), "ok"); }
      else toast(res.error, "err");
    };
    $("btn-goals-clear-done").onclick = async () => {
      const res = await api().clear_done_goals();
      if (res.ok) { state.goals = res.goals; renderGoals(); renderOverview(); }
    };

    // Client.txt scan
    $("btn-scan-log").onclick = async () => {
      const res = await api().scan_client_log();
      if (res.ok) {
        state.detectedClientLog = res.path || "";
        state.recentClientChars = res.characters || [];
        renderClientLog();
        toast(res.path ? `${tr("chars_found")} ${res.characters.length}` : tr("client_log_missing"), res.path ? "ok" : "err");
      }
    };

    // Manual capture
    $("toggle-capture").onchange = async (e) => {
      const res = await api().set_capture_mode(e.target.checked);
      state.captureMode = res.capture_mode;
      $("nav-capture-pill").hidden = !state.captureMode;
    };
    $("btn-paste-item").onclick = async () => {
      const res = await api().paste_manual_item("", null);
      if (res.ok) {
        state.manual = res.manual;
        state.analysis = res.analysis;
        renderAll();
        toast(`✓ ${slotLabel(res.slot)}: ${res.title}`, "ok");
      } else toast(res.error, "err");
    };
    $("btn-clear-manual").onclick = async () => {
      const res = await api().clear_manual();
      if (res.ok) { state.manual = res.manual; state.analysis = res.analysis; renderAll(); }
    };
    $("btn-save-meta").onclick = async () => {
      const stats = {};
      MANUAL_STAT_KEYS.forEach((k) => {
        const inp = $(`m-${k}`);
        if (inp) stats[k] = inp.value;
      });
      const res = await api().update_manual_meta({
        name: $("m-name").value,
        class_name: $("m-class").value,
        level: Number($("m-level").value) || 1,
        stats,
      });
      if (res.ok) { state.manual = res.manual; state.analysis = res.analysis; renderAll(); toast(tr("saved"), "ok"); }
    };

    // Screenshot paste / clipboard / file
    $("btn-shot-clip").onclick = async () => {
      $("btn-shot-clip").disabled = true;
      $("shot-status").textContent = tr("ai_thinking");
      try {
        const res = await api().import_screenshot_clipboard();
        if (res.ok) {
          state.manual = res.manual;
          state.analysis = res.analysis;
          renderAll();
          $("shot-status").textContent = `${tr("shot_updated")} ${(res.updated || []).join(", ")}`;
          toast(tr("saved"), "ok");
        } else {
          $("shot-status").textContent = res.error;
          toast(res.error, "err");
        }
      } finally {
        $("btn-shot-clip").disabled = false;
      }
    };
    $("shot-file").onchange = (e) => {
      const f = e.target.files?.[0];
      if (!f) return;
      const reader = new FileReader();
      reader.onload = () => handleScreenshotDataUrl(reader.result);
      reader.readAsDataURL(f);
    };
    document.addEventListener("paste", (e) => {
      if (!$("view-import").classList.contains("active")) return;
      const items = e.clipboardData?.items || [];
      for (const it of items) {
        if (it.type.startsWith("image/")) {
          const blob = it.getAsFile();
          const reader = new FileReader();
          reader.onload = () => handleScreenshotDataUrl(reader.result);
          reader.readAsDataURL(blob);
          e.preventDefault();
          return;
        }
      }
    });

    // OAuth
    $("btn-save-oauth").onclick = async () => {
      const res = await api().save_settings({
        oauth_client_id: $("oauth-client-id").value,
        oauth_contact_email: $("oauth-email").value,
      });
      if (res.ok) {
        state.settings = res.settings;
        state.oauthEmailTpl = res.oauth_email_template;
        renderOAuth();
        toast(tr("saved"), "ok");
      }
    };
    $("btn-oauth-login").onclick = async () => {
      await api().save_settings({
        oauth_client_id: $("oauth-client-id").value,
        oauth_contact_email: $("oauth-email").value,
      });
      $("btn-oauth-login").disabled = true;
      $("oauth-status").textContent = tr("oauth_waiting");
      await api().oauth_login();
    };
    $("btn-oauth-refresh").onclick = async () => {
      const res = await api().oauth_list_characters();
      if (res.ok) fillOAuthChars(res.characters || []);
      else toast(res.error, "err");
    };
    $("btn-oauth-logout").onclick = async () => {
      const res = await api().oauth_logout();
      if (res.ok) { state.settings = res.settings; $("oauth-chars-wrap").hidden = true; renderOAuth(); }
    };
    $("btn-oauth-import").onclick = async () => {
      const name = $("oauth-chars").value;
      if (!name) return;
      const res = await api().oauth_import_character(name);
      if (res.ok) {
        state.analysis = res.analysis;
        if (res.profiles) state.profiles = res.profiles;
        renderAll();
        switchView("overview");
        toast(name, "ok");
      }
      else toast(res.error, "err");
    };
    $("btn-copy-email").onclick = async () => {
      await api().copy_text($("oauth-email-tpl").textContent);
      toast(tr("copied"), "ok");
    };

    // PoB2 fallback
    $("btn-pob-paste").onclick = async () => {
      let txt = "";
      try {
        const res = await api().get_clipboard_text();
        if (res?.ok && res.text) txt = res.text;
      } catch (_) {}
      if (!txt) {
        try { txt = await navigator.clipboard.readText(); } catch (_) {}
      }
      if (txt) $("pob-code").value = txt;
    };
    $("btn-pob-import").onclick = async () => {
      const res = await api().import_pob($("pob-code").value);
      if (res.ok) {
        state.analysis = res.analysis;
        if (res.profiles) state.profiles = res.profiles;
        renderAll();
        switchView("overview");
        toast("PoB2 OK", "ok");
      }
      else toast(res.error, "err");
    };

    // Chat
    $("btn-ai-stop").onclick = async () => {
      await api().cancel_ai("main");
    };
    $("btn-chat-clear").onclick = async () => {
      const res = await api().clear_chat();
      if (res.ok) {
        state.chat = [];
        state.aiError = null;
        state.aiStreamingText = "";
        renderChat();
      } else {
        toast(res.error, "err");
      }
    };
    $("chat-form").onsubmit = async (e) => {
      e.preventDefault();
      if (state.aiThinking) return;
      const q = $("chat-input").value.trim();
      if (!q) return;
      $("chat-input").value = "";
      state.aiError = null;
      state.aiRetryText = "";
      state.aiStreamingText = "";
      state.aiThinking = true;
      renderChat();
      const res = await api().send_chat(q);
      if (!res.ok) {
        state.aiThinking = false;
        $("chat-input").value = q;
        toast(res.error, "err");
        renderChat();
        return;
      }
      state.chat = res.full_chat || [];
      renderChat();
    };

    // Compare
    $("btn-cmp-clip").onclick = async () => {
      const res = await api().compare_clipboard();
      if (res.ok) {
        state.compare = res.comparison;
        state.compareAi = "";
        state.compareAiThinking = false;
        state.compareAiStreaming = "";
        state.compareAiRetryText = "";
        state.priceCheck = null;
        state.priceCheckLoading = false;
        renderCompare();
      }
      else toast(res.error, "err");
    };
    $("btn-cmp-equip").onclick = async () => {
      const res = await api().equip_last_compare();
      if (res.ok) {
        state.manual = res.manual;
        state.analysis = res.analysis;
        if (res.profiles) state.profiles = res.profiles;
        if (res.comparison) state.compare = res.comparison;
        state.priceCheck = null;
        state.priceCheckLoading = false;
        renderAll();
        toast(`${tr("equipped_ok")}: ${slotLabel(res.slot)}`, "ok");
      } else {
        toast(res.error, "err");
      }
    };
    $("btn-cmp-price").onclick = async () => {
      if (!state.compare?.new || state.priceCheckLoading) return;
      state.priceCheckLoading = true;
      renderCompare();
      const res = await api().price_check_last();
      if (!res.ok) {
        state.priceCheckLoading = false;
        renderCompare();
        toast(res.error, "err");
      }
    };
    $("btn-cmp-ai").onclick = async () => {
      if (state.compareAiThinking) return;
      state.compareAiThinking = true;
      state.compareAiStreaming = "";
      state.compareAiRetryText = "";
      renderCompare();
      const res = await api().ask_ai_compare();
      if (!res.ok) {
        state.compareAiThinking = false;
        state.compareAiStreaming = "";
        state.compareAiRetryText = "";
        renderCompare();
        toast(res.error, "err");
      }
    };
    $("btn-cmp-ai-stop").onclick = async () => {
      await api().cancel_ai("compare");
    };
  }

  async function init() {
    wire();
    const s = await api().get_init_state();
    state.settings = s.settings;
    state.leagues = s.leagues || [];
    state.manual = s.manual;
    state.analysis = s.analysis;
    state.trade = s.trade || [];
    state.goals = s.goals || [];
    state.chat = s.chat || [];
    state.profiles = s.profiles || [];
    state.activeProfileId = s.active_profile_id || "default";
    state.updateInfo = s.update_info || null;
    state.priceCheck = s.price_check || null;
    state.captureMode = s.capture_mode;
    state.detectedClientLog = s.detected_client_log || "";
    state.recentClientChars = s.recent_client_chars || [];
    state.oauthEmailTpl = s.oauth_email_template;
    $("pob-code").value = s.pob_code || (state.activeProfileId === "default" ? state.settings?.last_pob_code || "" : "");
    renderAll();
  }

  window.addEventListener("pywebviewready", init);
})();
