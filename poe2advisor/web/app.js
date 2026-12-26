(() => {
  const GEAR_SLOTS = ["Weapon 1", "Weapon 2", "Helmet", "Body Armour", "Gloves", "Boots", "Amulet", "Ring 1", "Ring 2", "Belt"];

  const I18N = {
    uk: {
      hl_weakest: "Найслабший слот: {slot}",
      hl_missing: ", до капу {cap}% бракує {n}%.",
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
      vt_up_unmet: "Апгрейд (вимоги!)",
      vt_side: "Нарівні",
      vt_down: "Гірше",
      vt_check_unique: "Перевір унік",
      vt_mismatch: "Інший тип зброї",
      vt_unid: "Неопізнаний",
      vt_nobuild: "Немає білда",
      vt_blocked: "Заблоковано",
      slots: { "Weapon 1": "Зброя 1", "Weapon 2": "Зброя 2", "Weapon 1 Swap": "Зброя 1 (Набір II)", "Weapon 2 Swap": "Зброя 2 (Набір II)", "Helmet": "Шолом", "Body Armour": "Обладунок", "Gloves": "Рукавиці", "Boots": "Черевики", "Amulet": "Амулет", "Ring 1": "Перстень 1", "Ring 2": "Перстень 2", "Belt": "Пояс" },
      app_title: "PoE2 Порадник",
      no_char: "Персонаж не доданий",
      no_char_hint: "Перейди у «Персонаж»",
      nav_overview: "Огляд",
      nav_goals: "Цілі",
      nav_import: "Персонаж",
      nav_passives: "Пасивки",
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
      lbl_asc: "Асендансі",
      lbl_spirit_free: "Spirit (вільний)",
      tree_open_btn: "Відкрити дерево →",
      tree_empty_hint: "Обери клас і додавай ноди вручну через пошук або клік на дереві (поки немає OAuth).",
      tree_search_ph: "Пошук пасивок (назва або стат: life, fire, giant's blood)…",
      tree_fit: "Фокус",
      tree_f_all: "Усі",
      tree_f_alloc: "Прокачані",
      tree_autopath: "Авто-шлях при кліку",
      tree_leg_alloc: "Взято",
      tree_leg_near: "Поруч",
      tree_leg_hit: "Пошук",
      tree_results: "Пошук / вибір пасивок",
      tree_allocated: "Прокачані ноди",
      tree_stats_sum: "Бонуси з дерева",
      tree_loading: "Завантаження дерева пасивок…",
      tree_err_load: "Не вдалося завантажити дерево пасивок.",
      tree_none_alloc: "Ще не обрано жодної пасивки. Клікни на ноду або скористайся пошуком праворуч.",
      tree_confirm_clear: "Очистити всі прокачані пасивки?",
      tree_points: "очок",
      tree_class_any: "Клас…",
      tree_asc_any: "Ascendancy…",
      tree_src_manual: "Вручну",
      tree_src_pob: "PoB2",
      tree_src_oauth: "OAuth",
      tree_no_results: "Нічого не знайдено",
      ai_ctx_passives: "Пасивки в AI: {n}",
      tree_variant_pick: "Варіант:",
      tree_variant_choose: "Обери варіант",
      tree_variant_click_hint: "Клікни по ноді, щоб обрати варіант ({n})",
      tree_variant_unalloc: "Зняти ноду",
      tree_variant_placeholder: "Обрати варіант…",
      tree_leg_ai: "Маршрут AI",
      ai_route_title: "Рекомендований маршрут пасивок",
      ai_route_sub: "Пріоритетні ноди від AI та найкоротший шлях по дереву",
      ai_route_pts: "+{n} очок",
      ai_route_open_tree: "Показати на дереві",
      ai_route_locate: "На дереві",
      ai_route_alloc: "Взяти (+{n})",
      ai_route_taken: "Вже взято",
      ai_route_clear: "Прибрати",
      ai_route_show: "Показати шлях",
      ai_route_hide: "Сховати шлях",
      ai_route_path_lbl: "Шлях:",
      ai_route_map_hint: "Клікни на карту або «На дереві», щоб відкрити повне дерево",
      ai_route_loading: "Завантаження карти маршруту…",
      pc_floor: "Поріг",
      pc_recheck: "Оновити ціну",
      pc_source_eco: "Кеш ринку",
      pc_source_trade: "PoE2 Trade",
      pc_trimmed: "відсіяно найдешевших:",
      pc_age: "вік:",
      set_1: "Набір I",
      set_2: "Набір II",
      cap_dyn: "кап {cap}",
    },
    en: {
      hl_weakest: "Weakest slot: {slot}",
      hl_missing: ", {n}% short of the {cap}% cap.",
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
      vt_up_unmet: "Upgrade (req!)",
      vt_side: "Sidegrade",
      vt_down: "Worse",
      vt_check_unique: "Check the unique",
      vt_mismatch: "Other weapon type",
      vt_unid: "Unidentified",
      vt_nobuild: "No build",
      vt_blocked: "Blocked",
      slots: { "Weapon 1 Swap": "Weapon 1 (Set II)", "Weapon 2 Swap": "Weapon 2 (Set II)" },
      app_title: "PoE2 Advisor",
      no_char: "No character loaded",
      no_char_hint: "Go to Import",
      nav_overview: "Overview",
      nav_goals: "Goals",
      nav_import: "Import",
      nav_passives: "Passives",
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
      lbl_asc: "Ascendancy",
      lbl_spirit_free: "Spirit (free)",
      tree_open_btn: "Open tree →",
      tree_empty_hint: "Pick a class and add nodes manually via search or clicking the tree (while waiting for OAuth).",
      tree_search_ph: "Search passives (name or stat: life, fire, giant's blood)…",
      tree_fit: "Fit",
      tree_f_all: "All",
      tree_f_alloc: "Allocated",
      tree_autopath: "Auto-path on click",
      tree_leg_alloc: "Allocated",
      tree_leg_near: "Nearby",
      tree_leg_hit: "Search",
      tree_results: "Search / add passives",
      tree_allocated: "Allocated nodes",
      tree_stats_sum: "Tree stat bonuses",
      tree_loading: "Loading passive skill tree…",
      tree_err_load: "Failed to load passive skill tree.",
      tree_none_alloc: "No passives allocated yet. Click a node or use search on the right.",
      tree_confirm_clear: "Clear all allocated passive nodes?",
      tree_points: "pts",
      tree_class_any: "Class…",
      tree_asc_any: "Ascendancy…",
      tree_src_manual: "Manual",
      tree_src_pob: "PoB2",
      tree_src_oauth: "OAuth",
      tree_no_results: "No matching nodes",
      ai_ctx_passives: "AI sees: {n} passives",
      tree_variant_pick: "Choice:",
      tree_variant_choose: "Choose variant",
      tree_variant_click_hint: "Click node to choose variant ({n})",
      tree_variant_unalloc: "Unallocate node",
      tree_variant_placeholder: "Select variant…",
      tree_leg_ai: "AI Route",
      ai_route_title: "Recommended passive route",
      ai_route_sub: "Priority skills from AI with shortest tree path",
      ai_route_pts: "+{n} pts",
      ai_route_open_tree: "Show on tree",
      ai_route_locate: "Locate",
      ai_route_alloc: "Allocate (+{n})",
      ai_route_taken: "Allocated",
      ai_route_clear: "Clear",
      ai_route_show: "Show route",
      ai_route_hide: "Hide route",
      ai_route_path_lbl: "Path:",
      ai_route_map_hint: "Click map or Locate to open full tree",
      ai_route_loading: "Loading route mini-map…",
      pc_floor: "Floor",
      pc_recheck: "Re-check",
      pc_source_eco: "Market cache",
      pc_source_trade: "PoE2 Trade",
      pc_trimmed: "trimmed low:",
      pc_age: "age:",
      set_1: "Set I",
      set_2: "Set II",
      cap_dyn: "{cap} cap",
    }
  };

  const MANUAL_STAT_KEYS = [
    "Life", "EnergyShield", "Mana", "Spirit", "SpiritUnreserved", "CombinedDPS",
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
    aiPassives: [],
    showAiRoute: true,
    aiRouteFocusId: null,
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
    pcFloor: 0.8,
    pcSelected: null,
    weaponSet: 1,
    treeData: null,
    treeSummary: null,
    treeLoading: false,
    treeError: "",
    treeFilter: "all",
    treeSearch: "",
    treeAutoPath: true,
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
    warn: '<path d="M12 9v4M12 17h.01M10.3 3.9L2.8 17a2 2 0 0 0 1.7 3h15a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/>',
  };
  ICONS["Weapon 2"] = ICONS["Weapon 1 Swap"] = ICONS["Weapon 2 Swap"] = ICONS["Weapon 1"];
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
    if (name === "passives") {
      ensureTreeLoaded();
      requestAnimationFrame(() => {
        resizeTreeCanvas();
        drawTreeCanvas();
      });
    } else {
      closeVariantPicker();
      if (name === "ai") {
        renderAiPassivePlan();
      }
    }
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
      const capOf = (k) => a.res_caps?.[k] ?? 75;
      const [k, name] = RES.slice(0, 3).reduce((m, r) => ((capOf(r[0]) - (a.res[r[0]] ?? 0)) > (capOf(m[0]) - (a.res[m[0]] ?? 0)) ? r : m));
      const cap = capOf(k);
      out.strong = `${name} Resistance ${pctText(a.res[k])}`;
      out.rest = fill("hl_missing", { n: Math.round(cap - a.res[k]), cap: Math.round(cap) });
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
    const capOf = (k) => a.res_caps?.[k] ?? 75;
    const eleCaps = RES.slice(0, 3).map(([k]) => Math.round(capOf(k)));
    const minCap = Math.min(...eleCaps);
    const maxCap = Math.max(...eleCaps);
    const capNote = minCap === 75 && maxCap === 75
      ? tr("cap")
      : fill("cap_dyn", { cap: minCap === maxCap ? `${maxCap}%` : `${minCap}–${maxCap}%` });
    const w = (v, cap) => Math.max(0, Math.min(100, (v / (cap || 75)) * 100));
    return `<section class="card">${sectionHead(title, `<span class="note">${esc(capNote)}</span>`)}
      <div class="res-list">${RES.filter(([k]) => !(k === "chaos_res" && a.ci)).map(([k, name]) => {
        const cap = capOf(k);
        const cur = a.res[k] ?? 0;
        const to = after?.[k] ?? cur;
        const val = to === cur ? pctText(cur) : `<span class="old">${pctText(cur)} →</span> <span class="${to > cur ? "pos" : "neg"}">${pctText(to)}</span>`;
        const base = Math.min(w(cur, cap), w(to, cap));
        const label = cap !== 75 ? `${name} Resistance (${Math.round(cap)}%)` : `${name} Resistance`;
        return `<div>
          <div class="res-head"><span>${esc(label)}</span><b class="${to === cur && cur < 0 ? "neg" : ""}">${val}</b></div>
          <div class="res-track"><i class="${cur >= cap && to >= cap ? "capped" : ""}" style="width:${base}%"></i>${to === cur ? "" : `<i class="${to > cur ? "gain" : "loss"}" style="width:${Math.max(w(cur, cap), w(to, cap)) - base}%"></i>`}</div>
        </div>`;
      }).join("")}</div></section>`;
  }

  function renderOverview() {
    const el = $("view-overview");
    const a = state.analysis;
    updateTreeNavPill();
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
    const hasSwap = Array.isArray(a.weapon_swap) && a.weapon_swap.length > 0;
    if (!hasSwap) state.weaponSet = 1;
    let slots = [...a.slots].sort((x, y) => GEAR_SLOTS.indexOf(x.slot) - GEAR_SLOTS.indexOf(y.slot));
    if (hasSwap && state.weaponSet === 2) {
      const swapMap = new Map(a.weapon_swap.map((s) => [s.slot, s]));
      const replaced = [];
      const w1s = swapMap.get("Weapon 1 Swap");
      const w2s = swapMap.get("Weapon 2 Swap");
      if (w1s) replaced.push(w1s);
      if (w2s) replaced.push(w2s);
      slots = [...replaced, ...slots.filter((s) => s.slot !== "Weapon 1" && s.slot !== "Weapon 2")];
    }
    const topRarity = a.slots.find((s) => s.slot === top.slot)?.item?.rarity;
    const st = a.stats || {};
    const stats = [["Life", st.Life], ["Energy Shield", st.EnergyShield], ["Mana", st.Mana], ["Spirit", st.Spirit], ["DPS", st.CombinedDPS ?? st.TotalDPS ?? st.FullDPS]];
    if (st.TotalEHP) stats.push(["EHP", st.TotalEHP]);
    const treeCount = a.tree?.allocated ?? (a.nodes || []).length;
    const setTabsHtml = hasSwap
      ? `<span class="set-tabs"><button type="button" class="set-tab${state.weaponSet === 1 ? " active" : ""}" data-wset="1">${esc(tr("set_1"))}</button><button type="button" class="set-tab${state.weaponSet === 2 ? " active" : ""}" data-wset="2">${esc(tr("set_2"))}</button></span>`
      : "";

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
          ${sectionHead(tr("gear_title"), `<span class="btn-row" style="gap:8px">${setTabsHtml}<span class="note">${esc(tr("score"))}</span></span>`)}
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

      <div class="card">
        <div class="card-head" style="margin-bottom:${treeCount > 0 ? "6px" : "0"}">
          <h3>${esc(tr("tree_title"))} (${treeCount})</h3>
          <button type="button" class="btn-secondary small" id="btn-jump-passives">${esc(tr("tree_open_btn"))}</button>
        </div>
        ${treeCount > 0 && a.tree ? `
          <p class="muted small">Keystones: ${esc(a.tree.keystones.map((n) => n.name).join(", ") || "—")} · ${a.tree.ascendancy?.length ? `Ascendancy: ${esc(a.tree.ascendancy.map((n) => n.name).join(", "))} · ` : ""}Notables: ${esc(a.tree.notables.map((n) => n.name).join(", ") || "—")}</p>
          ${a.tree.nearby.length ? `<p class="muted small" style="margin-top:6px"><b>${esc(tr("nearby"))}:</b> ${esc(a.tree.nearby.slice(0, 14).map((n) => `${n.name} (${n.dist})`).join(", "))}</p>` : ""}
        ` : `<p class="muted small" style="margin-top:4px">${esc(tr("tree_empty_hint"))}</p>`}
      </div>
    `;
    el.querySelectorAll(".gear-slot").forEach((b) => {
      b.onclick = () => {
        state.selectedSlot = state.selectedSlot === b.dataset.slot ? null : b.dataset.slot;
        renderOverview();
      };
    });
    el.querySelectorAll(".set-tab").forEach((b) => {
      b.onclick = () => {
        state.weaponSet = Number(b.dataset.wset) || 1;
        state.selectedSlot = null;
        renderOverview();
      };
    });
    const jg = $("btn-jump-goals");
    if (jg) jg.onclick = () => switchView("goals");
    const jp = $("btn-jump-passives");
    if (jp) jp.onclick = () => switchView("passives");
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
      const clsLbl = c.ascendancy && c.class_name
        ? `${c.ascendancy} (${c.class_name})`
        : (c.ascendancy || c.class_name || "");
      const rawCls = c.raw_class || c.ascendancy || c.class_name || "";
      return `<button class="chip ${isCur ? "active" : ""}" data-clog-name="${esc(c.name)}" data-clog-cls="${esc(rawCls)}" data-clog-lvl="${c.level}">
        <b>${esc(c.name)}</b> <span class="muted">${esc(clsLbl)} · Lv ${c.level}</span>
      </button>`;
    }).join("");
    listEl.querySelectorAll("[data-clog-name]").forEach((b) => {
      b.onclick = async () => {
        const res = await api().apply_client_character(b.dataset.clogName, b.dataset.clogCls, Number(b.dataset.clogLvl));
        if (res.ok) {
          state.manual = res.manual;
          state.analysis = res.analysis;
          if (res.profiles) state.profiles = res.profiles;
          treeView.fitted = false;
          treeView.lastSyncedAsc = "";
          treeView.lastSyncedCls = "";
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
    const swapEquipped = ["Weapon 1 Swap", "Weapon 2 Swap"].filter((s) => (m.items || {})[s]);
    const displaySlots = [...GEAR_SLOTS, ...swapEquipped];
    $("manual-slots").innerHTML = displaySlots.map((slot) => {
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
    if ($("m-ascendancy")) $("m-ascendancy").value = m.ascendancy || "";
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
    const ctxPill = $("ai-ctx-pill");
    if (ctxPill) {
      const nCount = getAllocatedSet().size;
      if (nCount > 0) {
        const cls = state.analysis?.ascendancy || state.analysis?.class_name || "";
        const baseTxt = tr("ai_ctx_passives").replace("{n}", String(nCount));
        ctxPill.textContent = cls ? `${baseTxt} · ${cls}` : baseTxt;
        ctxPill.hidden = false;
      } else {
        ctxPill.hidden = true;
      }
    }
    renderAiPassivePlan();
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
    const scored = ["up", "up_unmet", "side", "down"].includes(c.verdict);
    const paired = !!c.current && !worn && (scored || ["check_unique", "mismatch"].includes(c.verdict));
    const rarity = (it) => `rarity-${esc(it?.rarity || "Normal")}`;
    const span = (it) => `<span class="${rarity(it)}">${esc(itemName(it))}</span>`;
    // gems, currency etc. have no slot: the backend names the category instead of a verdict
    const verdict = worn ? tr("compare_cur") : c.verdict === "noslot" ? c.verdict_text : tr(`vt_${c.verdict}`);
    const verdictIcon = worn || c.verdict === "up" ? icon("check") : c.verdict === "up_unmet" ? icon("warn") : "";
    $("compare-head").innerHTML = `<span class="tile ${rarity(c.new)}">${icon(c.slot || c.category)}</span>
      <span class="verdict"><b class="vt-${worn ? "up" : esc(c.verdict)}">${verdictIcon}${esc(verdict)}</b>${c.slot ? `<small>${esc(slotLabel(c.slot))}</small>` : ""}</span>`;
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
    let activeIds = new Set();
    if (state.priceCheckLoading) {
      price = `<section class="card price-card muted">${esc(tr("price_checking"))}</section>`;
    } else if (pc) {
      const metaBadges = [];
      if (pc.source === "economy") {
        metaBadges.push(`<span class="pc-badge eco">${esc(tr("pc_source_eco"))}${pc.economy_source ? ` · ${esc(pc.economy_source)}` : ""}</span>`);
      } else if (pc.source === "trade") {
        metaBadges.push(`<span class="pc-badge">${esc(tr("pc_source_trade"))}</span>`);
      }
      if (pc.listing_age && pc.listing_age !== "cached") {
        metaBadges.push(`<span class="pc-badge">${esc(tr("pc_age"))} ${esc(pc.listing_age)}</span>`);
      }
      if (Number(pc.trimmed_count) > 0) {
        metaBadges.push(`<span class="pc-badge">${esc(tr("pc_trimmed"))} ${Number(pc.trimmed_count)}</span>`);
      }
      const opts = Array.isArray(pc.filter_options) ? pc.filter_options : [];
      if (opts.length) {
        activeIds = new Set(state.pcSelected !== null ? state.pcSelected : opts.filter((f) => f.enabled).map((f) => f.id));
      }
      const controlsHtml = opts.length ? `
        <div class="pc-controls">
          <div class="pc-row">
            <span class="btn-row" style="gap:6px">
              <small class="muted">${esc(tr("pc_floor"))}</small>
              <span class="pc-floor-seg">
                ${[0.7, 0.8, 0.9].map((fv) => `<button type="button" class="pc-floor-btn${Math.abs(Number(state.pcFloor || 0.8) - fv) < 0.01 ? " active" : ""}" data-pc-floor="${fv}">${Math.round(fv * 100)}%</button>`).join("")}
              </span>
            </span>
            <button type="button" class="btn-secondary small" id="btn-pc-rerun">${esc(tr("pc_recheck"))}</button>
          </div>
          <div class="pc-filter-list">
            ${opts.map((f) => {
              const on = activeIds.has(f.id);
              return `<label class="pc-filter-chip${on ? " on" : ""}"><input type="checkbox" data-pc-fid="${esc(f.id)}" ${on ? "checked" : ""} /><span>${esc(f.label)}</span></label>`;
            }).join("")}
          </div>
        </div>` : "";
      price = `<section class="card price-card">
        ${sectionHead(tr("price_title"), `<span class="note">${esc(pc.league || "")}</span>`)}
        ${metaBadges.length ? `<div class="pc-meta">${metaBadges.join("")}</div>` : ""}
        <div class="price-main"><b>${esc(pc.price_text || "—")}</b><span class="note">${pc.total ?? 0} ${esc(tr("price_listings"))}</span></div>
        ${pc.filters_used?.length ? `<small class="muted">${esc(tr("price_filters"))}</small><div class="price-chips">${pc.filters_used.map((f) => `<span class="pill">${esc(f)}</span>`).join("")}</div>` : ""}
        ${controlsHtml}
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
    side.querySelectorAll("button[data-pc-floor]").forEach((b) => {
      b.onclick = () => {
        state.pcFloor = Number(b.dataset.pcFloor) || 0.8;
        renderCompare();
      };
    });
    side.querySelectorAll("input[data-pc-fid]").forEach((cb) => {
      cb.onchange = () => {
        const fid = cb.dataset.pcFid;
        const next = new Set(activeIds);
        if (cb.checked) next.add(fid); else next.delete(fid);
        state.pcSelected = Array.from(next);
        cb.closest(".pc-filter-chip")?.classList.toggle("on", cb.checked);
      };
    });
    const rerunBtn = $("btn-pc-rerun");
    if (rerunBtn) {
      rerunBtn.onclick = async () => {
        if (!state.compare?.new || state.priceCheckLoading) return;
        const selected = Array.from(side.querySelectorAll("input[data-pc-fid]:checked")).map((cb) => cb.dataset.pcFid);
        state.pcSelected = selected;
        state.priceCheckLoading = true;
        renderCompare();
        const res = await api().price_check_custom(Number(state.pcFloor || 0.8), selected);
        if (!res?.ok) {
          state.priceCheckLoading = false;
          renderCompare();
          toast(res?.error || "Price check failed", "err");
        }
      };
    }
  }

  function renderLeagues() {
    const sel = $("league-select");
    const cur = state.settings?.league || sel.value;
    sel.innerHTML = (state.leagues.length ? state.leagues : ["Standard"])
      .map((l) => `<option value="${esc(l)}">${esc(l)}</option>`).join("");
    if (cur && state.leagues.includes(cur)) sel.value = cur;
  }

  // ------------------------------------------------------------ Passive Skill Tree
  const TREE_KIND_NAME = ["normal", "notable", "keystone", "jewel", "start"];
  const treeView = {
    tx: 0,
    ty: 0,
    scale: 0.024,
    dragging: false,
    moved: false,
    startX: 0,
    startY: 0,
    hoverId: null,
    pickerNodeId: null,
    lastSyncedAsc: "",
    lastSyncedCls: "",
    nodeMap: new Map(),
    nodeList: [],
    adj: new Map(),
    switchOpts: {},
    unlockReqs: {},
    variantReqs: {},
    variantOpts: {},
    choiceGroups: {},
    ascMeta: [],
    ascMetaMap: new Map(),
    classStarts: [],
    ascByClass: {},
    nearbyIds: new Set(),
    matchIds: new Set(),
    hoverPathNodes: new Set(),
    hoverPathEdgeKeys: new Set(),
    fitted: false,
    wired: false,
  };

  function getAllocatedIds() {
    const raw = state.analysis?.nodes || state.manual?.nodes || [];
    return raw.map((x) => Number(x)).filter((n) => Number.isFinite(n));
  }

  function getAllocatedSet() {
    return new Set(getAllocatedIds());
  }

  function activeNodeVariants() {
    return state.analysis?.node_variants || state.manual?.node_variants || {};
  }

  function resolveActiveClassAsc() {
    const placeholders = new Set(["", "exile", "none", "unknown", "-", "—"]);
    const clean = (v) => {
      const s = String(v || "").trim();
      return placeholders.has(s.toLowerCase()) ? "" : s;
    };
    const stCls = clean(state.analysis?.class_name) || clean(state.manual?.class_name);
    const stAsc = clean(state.analysis?.ascendancy) || clean(state.manual?.ascendancy);
    let rawCls = stCls;
    let rawAsc = stAsc;
    if (!rawCls && !rawAsc) {
      rawCls = clean($("tree-class")?.value);
      rawAsc = clean($("tree-ascendancy")?.value);
    }

    const ascByLower = new Map();
    for (const a of treeView.ascMeta || []) {
      if (a?.name) ascByLower.set(a.name.toLowerCase(), a);
    }
    const clsByLower = new Map();
    for (const c of Object.keys(treeView.ascByClass || {})) {
      clsByLower.set(c.toLowerCase(), c);
    }

    let cls = rawCls;
    let asc = rawAsc;
    let cl = cls.toLowerCase();
    let al = asc.toLowerCase();

    if (al && clsByLower.has(al) && !ascByLower.has(al)) {
      if (!cl || cl === al) cls = clsByLower.get(al);
      asc = "";
      al = "";
      cl = cls.toLowerCase();
    }
    if (cl && ascByLower.has(cl)) {
      const metaCls = ascByLower.get(cl);
      if (al && ascByLower.has(al) && al !== cl) {
        const metaAsc = ascByLower.get(al);
        asc = metaAsc.name;
        cls = metaAsc.class_name || "";
      } else {
        asc = metaCls.name;
        cls = metaCls.class_name || "";
      }
    } else if (al && ascByLower.has(al)) {
      const metaAsc = ascByLower.get(al);
      asc = metaAsc.name;
      if (metaAsc.class_name) cls = metaAsc.class_name;
    } else if (cl && clsByLower.has(cl)) {
      cls = clsByLower.get(cl);
    }

    return { cls, asc };
  }

  function activeTreeClass() {
    return resolveActiveClassAsc().cls;
  }

  function activeTreeAsc() {
    return resolveActiveClassAsc().asc;
  }

  function formatVariantLabel(opt, allOpts) {
    const name = String(opt?.name || "").trim();
    if (!Array.isArray(allOpts) || allOpts.length <= 1) return name;
    const dupCount = allOpts.filter((o) => String(o?.name || "").trim() === name).length;
    if (dupCount <= 1) return name;
    const optStats = (opt?.stats || []).map((s) => String(s || "").trim()).filter(Boolean);
    const otherSets = allOpts
      .filter((o) => o !== opt)
      .map((o) => new Set((o?.stats || []).map((s) => String(s || "").trim()).filter(Boolean)));
    const uniqueStats = optStats.filter((st) => !otherSets.every((set) => set.has(st)));
    for (const st of uniqueStats) {
      if (st.startsWith("Grants Skill:")) {
        const skill = st.slice("Grants Skill:".length).trim();
        if (skill) return name ? `${name} — ${skill}` : skill;
      }
    }
    if (uniqueStats.length) {
      return name ? `${name} — ${uniqueStats[0]}` : uniqueStats[0];
    }
    return name;
  }

  function nodeHasChoices(n) {
    if (!n) return false;
    const nid = String(n.id);
    return (treeView.variantOpts[nid] || []).length > 0 || (treeView.choiceGroups[nid] || []).length > 0;
  }

  function effectiveAscName(n) {
    if (!n || !n.asc) return "";
    const curAsc = activeTreeAsc();
    if (curAsc && nodeBelongsToAsc(n, curAsc)) return curAsc;
    return n.asc;
  }

  function resolveTreeNode(n) {
    if (!n) return { name: "", stats: [], variantOptions: [], selectedEffectId: null };
    let effName = n.name;
    let effStats = Array.isArray(n.stats) ? [...n.stats] : [];
    const opts = treeView.switchOpts[String(n.id)];
    if (opts) {
      const cands = [activeTreeAsc(), activeTreeClass()];
      let matched = false;
      for (const c of cands) {
        if (!c) continue;
        const cl = c.toLowerCase();
        for (const [ok, ov] of Object.entries(opts)) {
          if (ok.toLowerCase() === cl && Array.isArray(ov)) {
            effName = ov[0] || n.name;
            effStats = Array.isArray(ov[1]) ? [...ov[1]] : [...n.stats];
            matched = true;
            break;
          }
        }
        if (matched) break;
      }
    }
    const rawVars = treeView.variantOpts[String(n.id)] || [];
    const baseOpts = rawVars.map((v) => ({
      effectId: Number(v[0]),
      name: String(v[1] || ""),
      stats: Array.isArray(v[2]) ? v[2] : [],
    }));
    const variantOptions = baseOpts.map((o) => ({
      ...o,
      label: formatVariantLabel(o, baseOpts),
    }));
    const varMap = activeNodeVariants();
    const rawSel = varMap[String(n.id)];
    const selectedEffectId = rawSel !== undefined && rawSel !== null && Number.isFinite(Number(rawSel))
      ? Number(rawSel)
      : null;
    if (variantOptions.length) {
      if (selectedEffectId !== null) {
        const chosen = variantOptions.find((o) => o.effectId === selectedEffectId);
        if (chosen) {
          effName = chosen.label || chosen.name || effName;
          const merged = [];
          for (const st of effStats) {
            const sl = String(st || "").trim();
            if (!sl || sl.startsWith("Select ") || sl.startsWith("Enables a set of passives")) continue;
            if (!merged.includes(sl)) merged.push(sl);
          }
          for (const st of chosen.stats) {
            const sl = String(st || "").trim();
            if (sl && !merged.includes(sl)) merged.push(sl);
          }
          effStats = merged;
        }
      } else if (!effStats.length) {
        const names = variantOptions.map((o) => o.label || o.name).filter(Boolean);
        if (names.length) effStats = [`${tr("tree_variant_pick")} ${names.join(" / ")}`];
      }
    }
    return { name: effName, stats: effStats, variantOptions, selectedEffectId };
  }

  function isAscHidden(ascName) {
    if (!ascName) return false;
    const meta = treeView.ascMetaMap.get(ascName);
    if (!meta) return false;
    const curAsc = activeTreeAsc();
    if (meta.replace && curAsc !== ascName) return true;
    if (meta.replace_by && curAsc === meta.replace_by) return true;
    return false;
  }

  function nodeBelongsToAsc(n, ascName) {
    const al = String(ascName || "").trim().toLowerCase();
    if (!al) return !n.asc;
    if (n.asc && n.asc.toLowerCase() === al) return true;
    const opts = treeView.switchOpts[String(n.id)];
    if (opts) {
      return Object.keys(opts).some((k) => k.toLowerCase() === al);
    }
    return false;
  }

  function isNodeUnlocked(n, alloc, hoverId) {
    if (!n) return false;
    const reqs = treeView.unlockReqs[String(n.id)];
    if (!reqs || !reqs.length) return true;
    if (alloc.has(n.id)) return true;
    if (hoverId === 5571 && reqs.includes(5571)) return true;
    return reqs.every((rid) => alloc.has(Number(rid)));
  }

  function isVariantNodeVisible(n, alloc, variants) {
    if (!n) return false;
    const vr = treeView.variantReqs[String(n.id)];
    if (!vr) return true;
    const pid = Number(vr[0]);
    const reqEff = vr[1] === null || vr[1] === undefined ? null : Number(vr[1]);
    const rawSel = alloc.has(pid) ? variants[String(pid)] : undefined;
    const selEff = rawSel !== undefined && rawSel !== null && Number.isFinite(Number(rawSel)) ? Number(rawSel) : null;
    if (reqEff === null) return selEff === null;
    return selEff === reqEff || alloc.has(n.id);
  }

  function isNodeVisibleOnCanvas(n, alloc, curAsc, variants, hoverId) {
    if (!n) return false;
    if (n.kind === "start" && !n.asc) return false;
    if (n.asc) {
      if (!curAsc || !nodeBelongsToAsc(n, curAsc)) return false;
    }
    if (!isNodeUnlocked(n, alloc, hoverId)) return false;
    if (!isVariantNodeVisible(n, alloc, variants)) return false;
    return true;
  }

  function getAscRenderMeta(curAsc, fallbackAsc) {
    if (curAsc && treeView.ascMetaMap.has(curAsc)) return treeView.ascMetaMap.get(curAsc);
    if (fallbackAsc && treeView.ascMetaMap.has(fallbackAsc)) return treeView.ascMetaMap.get(fallbackAsc);
    return null;
  }

  function getNodeRenderPos(n, curAsc = activeTreeAsc()) {
    if (n && n.asc && curAsc && nodeBelongsToAsc(n, curAsc)) {
      const meta = getAscRenderMeta(curAsc, n.asc);
      if (meta && Number.isFinite(meta.x) && Number.isFinite(meta.y)) {
        return { x: n.x - meta.x, y: n.y - meta.y };
      }
    }
    return { x: n.x, y: n.y };
  }

  function getEdgeRenderOffset(na, nb, curAsc) {
    if (curAsc && (nodeBelongsToAsc(na, curAsc) || nodeBelongsToAsc(nb, curAsc))) {
      const meta = getAscRenderMeta(curAsc, na.asc || nb.asc);
      if (meta && Number.isFinite(meta.x) && Number.isFinite(meta.y)) {
        return { dx: -meta.x, dy: -meta.y };
      }
    }
    return { dx: 0, dy: 0 };
  }

  function edgeKey(a, b) {
    return a < b ? `${a}:${b}` : `${b}:${a}`;
  }

  function updateTreeNavPill() {
    const pill = $("nav-tree-pill");
    if (!pill) return;
    const count = getAllocatedSet().size;
    pill.textContent = count > 0 ? `(${count})` : "";
    pill.hidden = count === 0;
  }

  function indexTreePayload(payload) {
    treeView.nodeMap = new Map();
    treeView.nodeList = [];
    treeView.adj = new Map();
    treeView.switchOpts = payload?.switch_opts || {};
    treeView.unlockReqs = payload?.unlock_reqs || {};
    treeView.variantReqs = payload?.variant_reqs || {};
    treeView.variantOpts = payload?.variant_opts || {};
    treeView.choiceGroups = payload?.choice_groups || {};
    treeView.ascMeta = Array.isArray(payload?.ascendancies) ? payload.ascendancies : [];
    treeView.ascMetaMap = new Map(treeView.ascMeta.map((a) => [a.name, a]));
    treeView.classStarts = Array.isArray(payload?.class_starts) ? payload.class_starts : [];
    const ascByClass = {};
    for (const cls of payload?.classes || []) {
      const cname = cls?.name || "";
      if (!cname) continue;
      ascByClass[cname] = (cls.ascendancies || []).map((a) => (typeof a === "string" ? a : a?.name)).filter(Boolean);
    }
    treeView.ascByClass = ascByClass;

    for (const row of payload?.nodes || []) {
      const [id, x, y, kIdx, name, asc, stats, isAttr] = row;
      const nid = Number(id);
      const node = {
        id: nid,
        x: Number(x),
        y: Number(y),
        kind: TREE_KIND_NAME[kIdx] || "normal",
        name: String(name || ""),
        asc: String(asc || ""),
        stats: Array.isArray(stats) ? stats : [],
        isAttr: Boolean(isAttr),
      };
      treeView.nodeMap.set(nid, node);
      treeView.nodeList.push(node);
      treeView.adj.set(nid, []);
    }
    for (const e of payload?.edges || []) {
      const a = Number(e[0]);
      const b = Number(e[1]);
      if (treeView.adj.has(a) && treeView.adj.has(b)) {
        treeView.adj.get(a).push(b);
        treeView.adj.get(b).push(a);
      }
    }
    for (const cs of treeView.classStarts) {
      const hubId = Number(cs.id);
      if (!treeView.adj.has(hubId)) treeView.adj.set(hubId, []);
      for (const lid of cs.linked || []) {
        const lNum = Number(lid);
        if (!treeView.adj.has(lNum)) continue;
        treeView.adj.get(hubId).push(lNum);
        treeView.adj.get(lNum).push(hubId);
      }
    }
    populateTreeClassSelects();
  }

  function populateTreeClassSelects() {
    const clsSel = $("tree-class");
    const ascSel = $("tree-ascendancy");
    if (!clsSel || !ascSel) return;
    const { cls: activeCls, asc: activeAsc } = resolveActiveClassAsc();
    const classes = Object.keys(treeView.ascByClass);
    if (!classes.length) {
      clsSel.innerHTML = `<option value="">${esc(tr("tree_class_any"))}</option>`;
      ascSel.innerHTML = `<option value="">${esc(tr("tree_asc_any"))}</option>`;
      return;
    }
    const clsOpts = [`<option value="">${esc(tr("tree_class_any"))}</option>`];
    for (const cn of classes) {
      clsOpts.push(`<option value="${esc(cn)}">${esc(cn)}</option>`);
    }
    clsSel.innerHTML = clsOpts.join("");
    const matchedCls = classes.find((c) => c.toLowerCase() === activeCls.toLowerCase()) || "";
    clsSel.value = matchedCls;

    const chosenCls = matchedCls || activeCls;
    let ascList = chosenCls && treeView.ascByClass[chosenCls] ? treeView.ascByClass[chosenCls] : [];
    if (!ascList.length) {
      ascList = Array.from(new Set(Object.values(treeView.ascByClass).flat()));
    }
    const ascOpts = [`<option value="">${esc(tr("tree_asc_any"))}</option>`];
    for (const an of ascList) {
      ascOpts.push(`<option value="${esc(an)}">${esc(an)}</option>`);
    }
    ascSel.innerHTML = ascOpts.join("");
    const matchedAsc = ascList.find((a) => a.toLowerCase() === activeAsc.toLowerCase()) || "";
    ascSel.value = matchedAsc;
  }

  function setTreeOverlay(msg) {
    const ov = $("tree-status-overlay");
    if (!ov) return;
    if (!msg) {
      ov.hidden = true;
      ov.textContent = "";
    } else {
      ov.hidden = false;
      ov.textContent = msg;
    }
  }

  async function ensureTreeLoaded(force = false, silent = false) {
    const targetVer = state.analysis?.tree_version || state.manual?.tree_version || "";
    if (state.treeLoading) return;
    if (!force && state.treeData && (!targetVer || state.treeData.version === targetVer)) {
      if (!silent || $("view-passives")?.classList.contains("active")) renderPassives();
      if ($("view-ai")?.classList.contains("active")) renderAiPassivePlan();
      return;
    }
    state.treeLoading = true;
    state.treeError = "";
    if (!silent) setTreeOverlay(tr("tree_loading"));
    try {
      const res = await api().get_passive_tree("");
      if (!res?.ok || !res.tree) {
        state.treeError = res?.error || tr("tree_err_load");
        if (!silent) setTreeOverlay(state.treeError);
        return;
      }
      state.treeData = res.tree;
      state.treeSummary = res.summary || null;
      if (Array.isArray(res.ai_passives)) state.aiPassives = res.ai_passives;
      if (res.node_variants && state.manual) state.manual.node_variants = res.node_variants;
      if (res.class_name && state.manual && !state.manual.class_name) state.manual.class_name = res.class_name;
      if (res.ascendancy && state.manual && !state.manual.ascendancy) state.manual.ascendancy = res.ascendancy;
      indexTreePayload(res.tree);
      setTreeOverlay("");
      if ($("view-passives")?.classList.contains("active")) {
        renderPassives();
        resizeTreeCanvas();
        if (!treeView.fitted) {
          const curAsc = activeTreeAsc();
          if (curAsc) fitCenterAscendancy();
          else fitTreeView();
          treeView.fitted = true;
          treeView.lastSyncedAsc = curAsc;
          treeView.lastSyncedCls = activeTreeClass();
        }
        drawTreeCanvas();
      }
      if ($("view-ai")?.classList.contains("active")) {
        renderAiPassivePlan();
      }
    } catch (e) {
      state.treeError = String(e || tr("tree_err_load"));
      if (!silent) setTreeOverlay(state.treeError);
    } finally {
      state.treeLoading = false;
    }
  }

  function resizeTreeCanvas() {
    const canvas = $("tree-canvas");
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    if (rect.width < 10 || rect.height < 10) return;
    const dpr = Math.max(1, Math.min(2, window.devicePixelRatio || 1));
    const w = Math.round(rect.width * dpr);
    const h = Math.round(rect.height * dpr);
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w;
      canvas.height = h;
    }
    const ctx = canvas.getContext("2d");
    if (ctx) ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function fitCenterAscendancy() {
    const canvas = $("tree-canvas");
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const cw = Math.max(100, rect.width || 720);
    const ch = Math.max(100, rect.height || 580);
    const scale = Math.max(0.010, Math.min(0.45, (Math.min(cw, ch) * 0.78) / 3300));
    treeView.scale = scale;
    treeView.tx = cw / 2;
    treeView.ty = ch / 2;
    drawTreeCanvas();
  }

  function fitTreeView() {
    const canvas = $("tree-canvas");
    if (!canvas || !state.treeData) return;
    const rect = canvas.getBoundingClientRect();
    const cw = Math.max(100, rect.width);
    const ch = Math.max(100, rect.height);
    const alloc = getAllocatedSet();
    const curAsc = activeTreeAsc();
    const variants = activeNodeVariants();
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    const useAlloc = alloc.size > 0;
    if (useAlloc) {
      for (const id of alloc) {
        const n = treeView.nodeMap.get(id);
        if (!n) continue;
        if (n.asc && (!curAsc || !nodeBelongsToAsc(n, curAsc))) continue;
        const p = getNodeRenderPos(n, curAsc);
        if (p.x < minX) minX = p.x;
        if (p.x > maxX) maxX = p.x;
        if (p.y < minY) minY = p.y;
        if (p.y > maxY) maxY = p.y;
      }
      if (alloc.size < 4) {
        const hub = findActiveClassStart();
        if (hub) {
          minX = Math.min(minX, hub.x);
          maxX = Math.max(maxX, hub.x);
          minY = Math.min(minY, hub.y);
          maxY = Math.max(maxY, hub.y);
        }
      }
    } else if (curAsc) {
      fitCenterAscendancy();
      return;
    } else {
      for (const n of treeView.nodeList) {
        if (n.asc) continue;
        if (!isNodeVisibleOnCanvas(n, alloc, curAsc, variants, null)) continue;
        if (n.x < minX) minX = n.x;
        if (n.x > maxX) maxX = n.x;
        if (n.y < minY) minY = n.y;
        if (n.y > maxY) maxY = n.y;
      }
    }
    if (!Number.isFinite(minX)) {
      const b = state.treeData.bounds || {};
      minX = b.min_x ?? -12000;
      maxX = b.max_x ?? 12000;
      minY = b.min_y ?? -12000;
      maxY = b.max_y ?? 12000;
    }
    const spanX = Math.max(400, maxX - minX);
    const spanY = Math.max(400, maxY - minY);
    const pad = useAlloc ? 0.65 : 0.88;
    let scale = Math.min((cw * pad) / spanX, (ch * pad) / spanY);
    scale = Math.max(0.010, Math.min(useAlloc ? 0.24 : 0.90, scale));
    treeView.scale = scale;
    treeView.tx = cw / 2 - ((minX + maxX) / 2) * scale;
    treeView.ty = ch / 2 - ((minY + maxY) / 2) * scale;
    drawTreeCanvas();
  }

  function findActiveClassStart() {
    const cls = activeTreeClass().toLowerCase();
    if (!cls) return null;
    return treeView.classStarts.find((cs) => (cs.classes || []).some((c) => c.toLowerCase() === cls)) || null;
  }

  function panToCoords(x, y, targetScale) {
    const canvas = $("tree-canvas");
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    treeView.scale = Math.max(0.010, Math.min(0.90, targetScale));
    treeView.tx = rect.width / 2 - x * treeView.scale;
    treeView.ty = rect.height / 2 - y * treeView.scale;
    drawTreeCanvas();
  }

  function focusTreeNode(nodeId) {
    const node = treeView.nodeMap.get(Number(nodeId));
    const canvas = $("tree-canvas");
    if (!node || !canvas) return;
    const curAsc = activeTreeAsc();
    if (node.asc && (!curAsc || !nodeBelongsToAsc(node, curAsc))) {
      const targetAsc = node.asc;
      const meta = treeView.ascMetaMap.get(targetAsc);
      const targetCls = activeTreeClass() || meta?.class_name || "";
      setPassiveNodes(getAllocatedIds(), targetCls, targetAsc).then(() => {
        treeView.hoverId = node.id;
        updateHoverPath(node);
        const p = getNodeRenderPos(node, targetAsc);
        panToCoords(p.x, p.y, Math.max(treeView.scale, 0.16));
      });
      return;
    }
    treeView.hoverId = node.id;
    updateHoverPath(node);
    const p = getNodeRenderPos(node, curAsc);
    panToCoords(p.x, p.y, Math.max(treeView.scale, 0.20));
  }

  function computeHoverPath(target) {
    const nodeSet = new Set();
    const edgeKeys = new Set();
    if (!target || !state.treeAutoPath) return { nodeSet, edgeKeys };
    const alloc = getAllocatedSet();
    if (alloc.has(target.id) || target.kind === "start") return { nodeSet, edgeKeys };
    const variants = activeNodeVariants();

    let effAsc = target.asc;
    const curAsc = activeTreeAsc();
    if (curAsc && treeView.switchOpts[String(target.id)] && Object.keys(treeView.switchOpts[String(target.id)]).some((k) => k.toLowerCase() === curAsc.toLowerCase())) {
      effAsc = curAsc;
    }

    let seeds = [];
    if (effAsc) {
      for (const id of alloc) {
        const n = treeView.nodeMap.get(id);
        if (n && nodeBelongsToAsc(n, effAsc)) seeds.push(id);
      }
      const start = treeView.nodeList.find((n) => n.kind === "start" && nodeBelongsToAsc(n, effAsc));
      if (start && !seeds.includes(start.id)) seeds.push(start.id);
    } else {
      for (const id of alloc) {
        const n = treeView.nodeMap.get(id);
        if (n && !n.asc) seeds.push(id);
      }
      const hub = findActiveClassStart();
      if (hub && !seeds.includes(Number(hub.id))) seeds.push(Number(hub.id));
    }
    if (!seeds.length) return { nodeSet, edgeKeys };

    const parent = new Map(seeds.map((s) => [s, null]));
    const q = [...seeds];
    let head = 0;
    let found = false;
    while (head < q.length) {
      const cur = q[head++];
      if (cur === target.id) { found = true; break; }
      for (const nb of treeView.adj.get(cur) || []) {
        if (parent.has(nb)) continue;
        const nn = treeView.nodeMap.get(nb);
        if (!nn || !nodeBelongsToAsc(nn, effAsc)) continue;
        if (!isNodeUnlocked(nn, alloc, null) && !alloc.has(nb)) continue;
        if (!isVariantNodeVisible(nn, alloc, variants) && !alloc.has(nb)) continue;
        parent.set(nb, cur);
        q.push(nb);
      }
    }
    if (!found) return { nodeSet, edgeKeys };
    let cur = target.id;
    while (cur !== null && cur !== undefined) {
      const prev = parent.get(cur);
      if (!alloc.has(cur)) nodeSet.add(cur);
      if (prev !== null && prev !== undefined) edgeKeys.add(edgeKey(prev, cur));
      cur = prev;
    }
    return { nodeSet, edgeKeys };
  }

  function updateHoverPath(node) {
    const res = computeHoverPath(node);
    treeView.hoverPathNodes = res.nodeSet;
    treeView.hoverPathEdgeKeys = res.edgeKeys;
  }

  function computeTreeMatches() {
    const q = String(state.treeSearch || "").trim().toLowerCase();
    const filt = state.treeFilter || "all";
    const alloc = getAllocatedSet();
    const curAsc = activeTreeAsc();
    const variants = activeNodeVariants();
    const kindRank = { keystone: 0, notable: 1, jewel: 2, normal: 3, start: 4 };
    const hits = [];
    for (const n of treeView.nodeList) {
      if (n.kind === "start") continue;
      const isAlloc = alloc.has(n.id);
      if (!isAlloc && !isNodeUnlocked(n, alloc, null)) continue;
      if (!isVariantNodeVisible(n, alloc, variants)) continue;
      if (n.asc && !isAlloc) {
        if (curAsc) {
          if (!nodeBelongsToAsc(n, curAsc) && !q) continue;
          if (isAscHidden(n.asc) && !nodeBelongsToAsc(n, curAsc)) continue;
        } else if (isAscHidden(n.asc)) {
          continue;
        }
      }
      if (filt === "allocated" && !isAlloc) continue;
      if (filt === "keystone" && n.kind !== "keystone") continue;
      if (filt === "notable" && n.kind !== "notable") continue;
      if (filt === "ascendancy" && !n.asc) continue;
      const eff = resolveTreeNode(n);
      const nl = eff.name.toLowerCase();
      const sl = eff.stats.join(" ").toLowerCase();
      const vl = eff.variantOptions.map((o) => `${o.name} ${o.stats.join(" ")}`).join(" ").toLowerCase();
      if (q && !nl.includes(q) && !sl.includes(q) && !vl.includes(q)) continue;
      let mr = 3;
      if (q) {
        if (nl === q) mr = 0;
        else if (nl.startsWith(q)) mr = 1;
        else if (nl.includes(q)) mr = 2;
      }
      hits.push({ n, rank: [mr, n.asc && filt !== "ascendancy" ? 1 : 0, kindRank[n.kind] ?? 4, nl] });
    }
    hits.sort((a, b) => {
      for (let i = 0; i < 4; i++) {
        if (a.rank[i] < b.rank[i]) return -1;
        if (a.rank[i] > b.rank[i]) return 1;
      }
      return 0;
    });
    const out = hits.slice(0, 60).map((h) => h.n);
    treeView.matchIds = new Set(q || filt !== "all" ? out.map((n) => n.id) : []);
    return out;
  }

  function traceTreeEdge(ctx, e, na, nb, s, tx, ty, dx = 0, dy = 0) {
    if (e.length >= 7) {
      const cx = (e[2] + dx) * s + tx;
      const cy = (e[3] + dy) * s + ty;
      const r = e[4] * s;
      const a1 = e[5];
      const a2 = e[6];
      ctx.moveTo(cx + Math.cos(a1) * r, cy + Math.sin(a1) * r);
      ctx.arc(cx, cy, r, a1, a2, false);
    } else {
      ctx.moveTo((na.x + dx) * s + tx, (na.y + dy) * s + ty);
      ctx.lineTo((nb.x + dx) * s + tx, (nb.y + dy) * s + ty);
    }
  }

  function isEdgeAllocated(na, nb, alloc) {
    const aOn = alloc.has(na.id);
    const bOn = alloc.has(nb.id);
    if (aOn && bOn) return true;
    if (aOn && nb.kind === "start" && !!nb.asc) return true;
    if (bOn && na.kind === "start" && !!na.asc) return true;
    return false;
  }

  function computeAiRouteOverlay() {
    const edgeKeys = new Set();
    const directedEdges = [];
    const travelIds = new Set();
    const targetById = new Map();
    const ascRecommended = new Set();
    const list = Array.isArray(state.aiPassives) ? state.aiPassives : [];
    if (!state.showAiRoute || !list.length) {
      return { edgeKeys, directedEdges, travelIds, targetById, ascRecommended };
    }
    const focusId = state.aiRouteFocusId !== null ? Number(state.aiRouteFocusId) : null;
    const alloc = getAllocatedSet();
    const idxMap = new Map();
    list.forEach((item, idx) => {
      if (item && Number.isFinite(Number(item.id))) idxMap.set(Number(item.id), idx + 1);
    });
    const activeItems = list.filter((it) => it && !it.allocated && !alloc.has(Number(it.id)));
    const focusOnly = focusId !== null && activeItems.some((it) => Number(it.id) === focusId);

    for (const item of activeItems) {
      const tid = Number(item.id);
      const isFocused = focusId === tid;
      if (item.ascendancy) ascRecommended.add(String(item.ascendancy));
      if (!focusOnly || isFocused) {
        targetById.set(tid, { num: idxMap.get(tid) || 1, item, focused: isFocused });
        for (const pid of item.path || []) travelIds.add(Number(pid));
        for (const pair of item.edges || []) {
          if (!Array.isArray(pair) || pair.length < 2) continue;
          const u = Number(pair[0]);
          const v = Number(pair[1]);
          const ek = edgeKey(u, v);
          if (!edgeKeys.has(ek)) {
            edgeKeys.add(ek);
            directedEdges.push([u, v, isFocused]);
          }
        }
      }
    }
    return { edgeKeys, directedEdges, travelIds, targetById, ascRecommended };
  }

  function drawEdgeArrow(ctx, e, fromNode, toNode, s, tx, ty, dx, dy, color, size) {
    if (!fromNode || !toNode || size < 3.5) return;
    let mx = 0;
    let my = 0;
    let ang = 0;
    if (e && e.length >= 7) {
      const cxW = e[2] + dx;
      const cyW = e[3] + dy;
      const rW = e[4];
      const a1 = e[5];
      const a2 = e[6];
      const midA = (a1 + a2) / 2;
      mx = (cxW + Math.cos(midA) * rW) * s + tx;
      my = (cyW + Math.sin(midA) * rW) * s + ty;
      const x1 = e[2] + Math.cos(a1) * rW;
      const y1 = e[3] + Math.sin(a1) * rW;
      const x2 = e[2] + Math.cos(a2) * rW;
      const y2 = e[3] + Math.sin(a2) * rW;
      const d1 = Math.hypot(fromNode.x - x1, fromNode.y - y1);
      const d2 = Math.hypot(fromNode.x - x2, fromNode.y - y2);
      ang = d1 <= d2 ? midA + Math.PI / 2 : midA - Math.PI / 2;
    } else {
      mx = ((fromNode.x + toNode.x) / 2 + dx) * s + tx;
      my = ((fromNode.y + toNode.y) / 2 + dy) * s + ty;
      ang = Math.atan2(toNode.y - fromNode.y, toNode.x - fromNode.x);
    }
    ctx.save();
    ctx.translate(mx, my);
    ctx.rotate(ang);
    ctx.beginPath();
    ctx.moveTo(size, 0);
    ctx.lineTo(-size * 0.72, -size * 0.62);
    ctx.lineTo(-size * 0.72, size * 0.62);
    ctx.closePath();
    ctx.fillStyle = color;
    ctx.fill();
    ctx.restore();
  }

  function drawTreeCanvas() {
    const canvas = $("tree-canvas");
    if (!canvas || !state.treeData) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const rect = canvas.getBoundingClientRect();
    const w = rect.width;
    const h = rect.height;
    if (w < 10 || h < 10) return;

    const alloc = getAllocatedSet();
    const near = treeView.nearbyIds;
    const matches = treeView.matchIds;
    const hpNodes = treeView.hoverPathNodes;
    const hpEdges = treeView.hoverPathEdgeKeys;
    const aiOverlay = computeAiRouteOverlay();
    const curAsc = activeTreeAsc();
    const variants = activeNodeVariants();
    const hoverId = treeView.hoverId;
    const hoverNode = hoverId !== null ? treeView.nodeMap.get(hoverId) : null;
    const activeHub = findActiveClassStart();
    const s = treeView.scale;
    const tx = treeView.tx;
    const ty = treeView.ty;
    const toSx = (x) => x * s + tx;
    const toSy = (y) => y * s + ty;

    ctx.fillStyle = "#121215";
    ctx.fillRect(0, 0, w, h);
    const g = ctx.createRadialGradient(toSx(0), toSy(0), 20 * s, toSx(0), toSy(0), 14000 * s);
    g.addColorStop(0, curAsc ? "rgba(143, 147, 240, 0.075)" : "rgba(230, 198, 86, 0.045)");
    g.addColorStop(0.7, "rgba(47, 127, 214, 0.025)");
    g.addColorStop(1, "rgba(18, 18, 21, 0)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);

    // Central ring (6-class ring or active centered Ascendancy medallion at (0, 0))
    ctx.save();
    ctx.beginPath();
    ctx.arc(toSx(0), toSy(0), (curAsc ? 1380 : 1480) * s, 0, Math.PI * 2);
    if (curAsc) {
      ctx.fillStyle = "rgba(143, 147, 240, 0.075)";
      ctx.fill();
      ctx.strokeStyle = "rgba(164, 168, 255, 0.45)";
      ctx.setLineDash([5, 5]);
      ctx.lineWidth = Math.max(1.2, 16 * s);
      ctx.stroke();
    } else {
      ctx.strokeStyle = "rgba(120, 128, 152, 0.20)";
      ctx.lineWidth = Math.max(1, 22 * s);
      ctx.stroke();
    }
    ctx.restore();

    if (curAsc) {
      ctx.save();
      ctx.font = `600 ${Math.max(10, Math.min(14, 260 * s))}px "Inter", "Segoe UI", sans-serif`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillStyle = "rgba(210, 212, 255, 0.78)";
      ctx.fillText(curAsc.toUpperCase(), toSx(0), toSy(0));
      ctx.restore();
    }

    // Batch edges into layers (exact curved orbital arcs + straight lines)
    const layerMain = [];
    const layerAscAct = [];
    const layerHover = [];
    const layerAi = [];
    const layerAllocMain = [];
    const layerAllocAsc = [];
    const edgeLookup = new Map();

    for (const e of state.treeData.edges || []) {
      const a = e[0];
      const b = e[1];
      const na = treeView.nodeMap.get(a);
      const nb = treeView.nodeMap.get(b);
      if (!na || !nb) continue;
      if (!isNodeVisibleOnCanvas(na, alloc, curAsc, variants, hoverId)) continue;
      if (!isNodeVisibleOnCanvas(nb, alloc, curAsc, variants, hoverId)) continue;
      const off = getEdgeRenderOffset(na, nb, curAsc);
      const pa = getNodeRenderPos(na, curAsc);
      const pb = getNodeRenderPos(nb, curAsc);
      const pad = e.length >= 7 ? e[4] * s + 30 : 40;
      const ax = toSx(pa.x), ay = toSy(pa.y), bx = toSx(pb.x), by = toSy(pb.y);
      if (Math.max(ax, bx) < -pad || Math.min(ax, bx) > w + pad || Math.max(ay, by) < -pad || Math.min(ay, by) > h + pad) continue;

      const ek = edgeKey(a, b);
      const isAsc = !!(na.asc || nb.asc);
      edgeLookup.set(ek, [e, off.dx, off.dy]);
      if (isEdgeAllocated(na, nb, alloc)) {
        (isAsc ? layerAllocAsc : layerAllocMain).push([e, na, nb, off.dx, off.dy]);
      } else if (aiOverlay.edgeKeys.has(ek)) {
        layerAi.push([e, na, nb, off.dx, off.dy]);
      } else if (hpEdges.has(ek)) {
        layerHover.push([e, na, nb, off.dx, off.dy]);
      } else if (isAsc) {
        layerAscAct.push([e, na, nb, off.dx, off.dy]);
      } else {
        layerMain.push([e, na, nb, off.dx, off.dy]);
      }
    }

    const strokeLayer = (items, color, width) => {
      if (!items.length) return;
      ctx.strokeStyle = color;
      ctx.lineWidth = width;
      ctx.beginPath();
      for (const [e, na, nb, dx, dy] of items) traceTreeEdge(ctx, e, na, nb, s, tx, ty, dx, dy);
      ctx.stroke();
    };
    const baseW = Math.max(0.75, Math.min(2.6, s * 13));
    let hasAllocInCurAsc = false;
    if (curAsc) {
      for (const id of alloc) {
        const an = treeView.nodeMap.get(id);
        if (an && an.kind !== "start" && an.asc && nodeBelongsToAsc(an, curAsc)) {
          hasAllocInCurAsc = true;
          break;
        }
      }
    }
    strokeLayer(layerMain, "#3a3a46", baseW);
    strokeLayer(layerAscAct, "rgba(116, 122, 174, 0.28)", baseW);

    // Optional hover/allocated connectors for Master at Arms Weapon Mastery (isHideConnection) nodes
    if (curAsc === "Master at Arms" && treeView.nodeMap.has(50042)) {
      const man = treeView.nodeMap.get(50042);
      const mp = getNodeRenderPos(man, curAsc);
      const mNbs = treeView.adj.get(50042) || [];
      ctx.save();
      ctx.setLineDash([4, 4]);
      for (const nbId of mNbs) {
        const nb = treeView.nodeMap.get(nbId);
        if (!nb || !nb.asc) continue;
        const isMaAlloc = alloc.has(50042) && alloc.has(nbId);
        if (hoverId !== 50042 && hoverId !== nbId && !isMaAlloc && !aiOverlay.targetById.has(nbId)) continue;
        const np = getNodeRenderPos(nb, curAsc);
        ctx.beginPath();
        ctx.moveTo(toSx(mp.x), toSy(mp.y));
        ctx.lineTo(toSx(np.x), toSy(np.y));
        ctx.strokeStyle = isMaAlloc ? "rgba(255, 224, 102, 0.85)" : aiOverlay.targetById.has(nbId) ? "rgba(52, 211, 153, 0.85)" : "rgba(143, 147, 240, 0.34)";
        ctx.lineWidth = Math.max(1.2, baseW * (isMaAlloc ? 1.5 : 1.0));
        ctx.stroke();
      }
      ctx.restore();
    }

    // Draw starter spokes from the 6 class start hubs (only light gold when allocated & active!)
    for (const cs of treeView.classStarts) {
      const isAct = activeHub && Number(activeHub.id) === Number(cs.id);
      const hx = toSx(cs.x);
      const hy = toSy(cs.y);
      for (const lid of cs.linked || []) {
        const ln = treeView.nodeMap.get(Number(lid));
        if (!ln) continue;
        const ek = edgeKey(Number(cs.id), Number(lid));
        const isAllocSpoke = alloc.has(Number(lid)) && (!activeHub || isAct);
        const isHoverSpoke = hpEdges.has(ek);
        const isAiSpoke = aiOverlay.edgeKeys.has(ek);
        if (isAllocSpoke) {
          ctx.beginPath();
          ctx.moveTo(hx, hy);
          ctx.lineTo(toSx(ln.x), toSy(ln.y));
          ctx.strokeStyle = "rgba(255, 216, 89, 0.26)";
          ctx.lineWidth = Math.max(4.4, Math.min(8.4, s * 54));
          ctx.stroke();
          ctx.beginPath();
          ctx.moveTo(hx, hy);
          ctx.lineTo(toSx(ln.x), toSy(ln.y));
          ctx.strokeStyle = "#ffe066";
          ctx.lineWidth = Math.max(2.0, Math.min(4.0, s * 26));
          ctx.stroke();
        } else if (isAiSpoke) {
          ctx.save();
          ctx.beginPath();
          ctx.moveTo(hx, hy);
          ctx.lineTo(toSx(ln.x), toSy(ln.y));
          ctx.strokeStyle = "rgba(52, 211, 153, 0.28)";
          ctx.lineWidth = Math.max(4.6, Math.min(8.6, s * 54));
          ctx.stroke();
          ctx.setLineDash([6, 4]);
          ctx.beginPath();
          ctx.moveTo(hx, hy);
          ctx.lineTo(toSx(ln.x), toSy(ln.y));
          ctx.strokeStyle = "#34d399";
          ctx.lineWidth = Math.max(2.0, Math.min(3.8, s * 26));
          ctx.stroke();
          ctx.restore();
        } else if (isHoverSpoke) {
          ctx.beginPath();
          ctx.moveTo(hx, hy);
          ctx.lineTo(toSx(ln.x), toSy(ln.y));
          ctx.strokeStyle = "#38bdf8";
          ctx.lineWidth = Math.max(1.6, Math.min(3.4, s * 22));
          ctx.stroke();
        } else {
          ctx.beginPath();
          ctx.moveTo(hx, hy);
          ctx.lineTo(toSx(ln.x), toSy(ln.y));
          ctx.strokeStyle = "#3a3a46";
          ctx.lineWidth = Math.max(0.8, baseW);
          ctx.stroke();
        }
      }
    }

    // Bridge spoke from active class start hub to centered Ascendancy start node
    if (curAsc && activeHub) {
      const ascStart = treeView.nodeList.find((n) => n.kind === "start" && n.asc && nodeBelongsToAsc(n, curAsc));
      if (ascStart) {
        const asp = getNodeRenderPos(ascStart, curAsc);
        const isHoverAsc = !hasAllocInCurAsc && hpNodes.size > 0 && hoverNode && hoverNode.asc && nodeBelongsToAsc(hoverNode, curAsc);
        const isAiAsc = !hasAllocInCurAsc && aiOverlay.ascRecommended.has(curAsc);
        ctx.save();
        if (hasAllocInCurAsc) {
          ctx.beginPath();
          ctx.moveTo(toSx(activeHub.x), toSy(activeHub.y));
          ctx.lineTo(toSx(asp.x), toSy(asp.y));
          ctx.strokeStyle = "rgba(255, 216, 89, 0.30)";
          ctx.lineWidth = Math.max(5.0, Math.min(9.5, s * 62));
          ctx.stroke();
          ctx.beginPath();
          ctx.moveTo(toSx(activeHub.x), toSy(activeHub.y));
          ctx.lineTo(toSx(asp.x), toSy(asp.y));
          ctx.strokeStyle = "#ffe066";
          ctx.lineWidth = Math.max(2.4, Math.min(4.6, s * 30));
          ctx.stroke();
        } else if (isAiAsc) {
          ctx.setLineDash([6, 4]);
          ctx.beginPath();
          ctx.moveTo(toSx(activeHub.x), toSy(activeHub.y));
          ctx.lineTo(toSx(asp.x), toSy(asp.y));
          ctx.strokeStyle = "rgba(52, 211, 153, 0.85)";
          ctx.lineWidth = Math.max(1.8, Math.min(3.4, s * 22));
          ctx.stroke();
        } else if (isHoverAsc) {
          ctx.beginPath();
          ctx.moveTo(toSx(activeHub.x), toSy(activeHub.y));
          ctx.lineTo(toSx(asp.x), toSy(asp.y));
          ctx.strokeStyle = "#38bdf8";
          ctx.lineWidth = Math.max(1.6, Math.min(3.2, s * 20));
          ctx.stroke();
        } else {
          ctx.beginPath();
          ctx.moveTo(toSx(activeHub.x), toSy(activeHub.y));
          ctx.lineTo(toSx(asp.x), toSy(asp.y));
          ctx.strokeStyle = "rgba(143, 147, 240, 0.34)";
          ctx.lineWidth = Math.max(1.2, Math.min(2.4, s * 16));
          ctx.stroke();
        }
        ctx.restore();
      }
    }

    strokeLayer(layerHover, "#38bdf8", Math.max(1.8, Math.min(3.8, s * 24)));
    // Emerald AI recommended passive route (glow + crisp dashed line + directional arrows)
    if (layerAi.length) {
      strokeLayer(layerAi, "rgba(52, 211, 153, 0.28)", Math.max(4.8, Math.min(9.0, s * 58)));
      ctx.save();
      ctx.setLineDash([6, 4]);
      strokeLayer(layerAi, "#34d399", Math.max(2.1, Math.min(4.0, s * 26)));
      ctx.restore();
    }
    if (aiOverlay.directedEdges.length && s >= 0.032) {
      const arrowSize = Math.max(4.0, Math.min(7.5, s * 52));
      for (const [u, v] of aiOverlay.directedEdges) {
        const na = treeView.nodeMap.get(u);
        const nb = treeView.nodeMap.get(v);
        if (!na || !nb) continue;
        if (!isNodeVisibleOnCanvas(na, alloc, curAsc, variants, hoverId)) continue;
        if (!isNodeVisibleOnCanvas(nb, alloc, curAsc, variants, hoverId)) continue;
        const foundEdge = edgeLookup.get(edgeKey(u, v));
        if (foundEdge) {
          drawEdgeArrow(ctx, foundEdge[0], na, nb, s, tx, ty, foundEdge[1], foundEdge[2], "#6ee7b7", arrowSize);
        } else {
          const off = getEdgeRenderOffset(na, nb, curAsc);
          drawEdgeArrow(ctx, null, na, nb, s, tx, ty, off.dx, off.dy, "#6ee7b7", arrowSize);
        }
      }
    }
    strokeLayer(layerAllocMain, "#f0cf5e", Math.max(2.0, Math.min(4.0, s * 26)));
    // High-contrast golden glow + crisp luminous core on allocated Ascendancy paths
    strokeLayer(layerAllocAsc, "rgba(255, 216, 89, 0.30)", Math.max(5.0, Math.min(9.5, s * 62)));
    strokeLayer(layerAllocAsc, "#ffe066", Math.max(2.4, Math.min(4.6, s * 30)));

    // Draw the 6 central class-pair start medallions
    for (const cs of treeView.classStarts) {
      const hx = toSx(cs.x);
      const hy = toSy(cs.y);
      const r = Math.max(3.8, 70 * s);
      if (hx < -30 || hx > w + 30 || hy < -30 || hy > h + 30) continue;
      const isAct = activeHub && Number(activeHub.id) === Number(cs.id);
      ctx.beginPath();
      ctx.arc(hx, hy, r, 0, Math.PI * 2);
      ctx.fillStyle = isAct ? "#2f7fd6" : "#2b303c";
      ctx.fill();
      ctx.lineWidth = isAct ? 2.2 : 1.4;
      ctx.strokeStyle = isAct ? "#d7ebff" : "#6f7b96";
      ctx.stroke();
      if (isAct || s >= 0.032) {
        ctx.font = `600 ${Math.max(9, Math.min(11, 280 * s))}px "Inter", "Segoe UI", sans-serif`;
        ctx.textAlign = "center";
        ctx.textBaseline = "bottom";
        const lbl = (cs.classes || []).join(" / ");
        ctx.lineWidth = 3;
        ctx.strokeStyle = "rgba(18, 18, 21, 0.9)";
        ctx.strokeText(lbl, hx, hy - r - 4);
        ctx.fillStyle = isAct ? "#ffffff" : "#98a2bd";
        ctx.fillText(lbl, hx, hy - r - 4);
      }
    }

    // Draw nodes with exact PoE2 tree-space proportions (centered ascendancy when active)
    const labelsToDraw = [];
    const aiBadges = [];
    for (const n of treeView.nodeList) {
      if (!isNodeVisibleOnCanvas(n, alloc, curAsc, variants, hoverId)) continue;
      const isAlloc = alloc.has(n.id);
      const pos = getNodeRenderPos(n, curAsc);
      const sx = toSx(pos.x);
      const sy = toSy(pos.y);
      if (sx < -28 || sx > w + 28 || sy < -28 || sy > h + 28) continue;
      const isNear = near.has(n.id);
      const isHit = matches.has(n.id);
      const isHover = hoverId === n.id;
      const isPicked = treeView.pickerNodeId === n.id;
      const isOnHoverPath = hpNodes.has(n.id);
      const isAiTravel = !isAlloc && aiOverlay.travelIds.has(n.id);
      const aiTarget = !isAlloc ? aiOverlay.targetById.get(n.id) : null;
      const hasChoices = nodeHasChoices(n);
      const isUnseenPreview = !isAlloc && hoverId === 5571 && (treeView.unlockReqs[String(n.id)] || []).includes(5571);

      let r = 18 * s;
      if (n.kind === "keystone") r = Math.max(3.0, 42 * s);
      else if (n.kind === "jewel") r = Math.max(2.4, 34 * s);
      else if (n.kind === "notable") r = Math.max(2.0, 28 * s);
      else if (n.kind === "start") r = Math.max(2.8, 36 * s);
      else if (n.isAttr) r = Math.max(1.4, 22 * s);
      else r = Math.max(1.15, 18 * s);

      ctx.save();
      if (isUnseenPreview) ctx.globalAlpha = 0.72;

      if (isAlloc && n.kind !== "start") {
        ctx.beginPath();
        ctx.arc(sx, sy, r + Math.max(n.asc ? 3.5 : 2.5, r * (n.asc ? 0.45 : 0.35)), 0, Math.PI * 2);
        ctx.fillStyle = n.asc ? "rgba(255, 216, 89, 0.34)" : "rgba(230, 198, 86, 0.24)";
        ctx.fill();
      } else if (n.kind === "start" && n.asc && hasAllocInCurAsc) {
        ctx.beginPath();
        ctx.arc(sx, sy, r + 4, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(255, 216, 89, 0.30)";
        ctx.fill();
      }
      if (aiTarget) {
        ctx.beginPath();
        ctx.arc(sx, sy, r + (aiTarget.focused ? 6.5 : 5.0), 0, Math.PI * 2);
        ctx.fillStyle = "rgba(52, 211, 153, 0.26)";
        ctx.fill();
        ctx.strokeStyle = "#34d399";
        ctx.lineWidth = aiTarget.focused ? 2.4 : 1.9;
        ctx.stroke();
      } else if (isAiTravel && !isHover) {
        ctx.beginPath();
        ctx.arc(sx, sy, r + 3.0, 0, Math.PI * 2);
        ctx.strokeStyle = "rgba(52, 211, 153, 0.9)";
        ctx.lineWidth = 1.7;
        ctx.stroke();
      }
      if (isHit && !isHover) {
        ctx.beginPath();
        ctx.arc(sx, sy, r + 3.5, 0, Math.PI * 2);
        ctx.strokeStyle = "#2f7fd6";
        ctx.lineWidth = 2;
        ctx.stroke();
      }
      if (isOnHoverPath && !isAlloc && !isHover) {
        ctx.beginPath();
        ctx.arc(sx, sy, r + 2.8, 0, Math.PI * 2);
        ctx.strokeStyle = "#38bdf8";
        ctx.lineWidth = 1.8;
        ctx.stroke();
      }
      if (isNear && !isAlloc && !aiTarget && s >= 0.025) {
        ctx.save();
        ctx.setLineDash([3, 3]);
        ctx.beginPath();
        ctx.arc(sx, sy, r + 3.5, 0, Math.PI * 2);
        ctx.strokeStyle = "#5b9a62";
        ctx.lineWidth = 1.5;
        ctx.stroke();
        ctx.restore();
      }
      if (hasChoices && s >= 0.025) {
        ctx.save();
        ctx.setLineDash([3, 3]);
        ctx.beginPath();
        ctx.arc(sx, sy, r + 3.2, 0, Math.PI * 2);
        ctx.strokeStyle = "rgba(56, 189, 248, 0.85)";
        ctx.lineWidth = 1.5;
        ctx.stroke();
        ctx.restore();
      }

      ctx.beginPath();
      if (n.kind === "jewel") {
        ctx.moveTo(sx, sy - r);
        ctx.lineTo(sx + r, sy);
        ctx.lineTo(sx, sy + r);
        ctx.lineTo(sx - r, sy);
        ctx.closePath();
      } else {
        ctx.arc(sx, sy, r, 0, Math.PI * 2);
      }

      if (isAlloc) {
        if (n.asc) {
          ctx.fillStyle = n.kind === "keystone" ? "#ff9f43" : "#ffd859";
          ctx.fill();
          ctx.lineWidth = Math.max(2.0, Math.min(3.4, r * 0.32));
          ctx.strokeStyle = "#ffffff";
          ctx.stroke();
        } else {
          ctx.fillStyle = n.kind === "keystone" ? "#e5893d" : n.kind === "jewel" ? "#4db6ac" : "#f0cf5e";
          ctx.fill();
          ctx.lineWidth = Math.max(1.6, Math.min(2.6, r * 0.26));
          ctx.strokeStyle = "#fff6d6";
          ctx.stroke();
        }
        if (n.asc && r >= 4 && (n.kind === "notable" || n.kind === "keystone" || hasChoices)) {
          ctx.beginPath();
          ctx.arc(sx, sy, Math.max(1.6, r * 0.30), 0, Math.PI * 2);
          ctx.fillStyle = "#fffbe6";
          ctx.fill();
        }
      } else if (n.kind === "start") {
        ctx.fillStyle = hasAllocInCurAsc ? "#3a3117" : "#23263a";
        ctx.fill();
        ctx.lineWidth = hasAllocInCurAsc ? 2.4 : 1.6;
        ctx.strokeStyle = hasAllocInCurAsc ? "#ffe066" : "#8f95d6";
        ctx.stroke();
      } else if (n.asc) {
        if (n.kind === "keystone") {
          ctx.fillStyle = "#59361f";
          ctx.fill();
          ctx.lineWidth = 1.5;
          ctx.strokeStyle = "#b56a30";
          ctx.stroke();
        } else if (n.kind === "notable") {
          ctx.fillStyle = "#363b5e";
          ctx.fill();
          ctx.lineWidth = 1.5;
          ctx.strokeStyle = "#7c83be";
          ctx.stroke();
        } else {
          ctx.fillStyle = "#282c44";
          ctx.fill();
          if (r >= 2.0) {
            ctx.lineWidth = 1.2;
            ctx.strokeStyle = "#5a6190";
            ctx.stroke();
          }
        }
      } else {
        if (n.kind === "keystone") {
          ctx.fillStyle = "#8f5425";
          ctx.fill();
          if (r >= 2.2) {
            ctx.lineWidth = 1.0;
            ctx.strokeStyle = "#c2783c";
            ctx.stroke();
          }
        } else if (n.kind === "notable") {
          ctx.fillStyle = "#6d6138";
          ctx.fill();
          if (r >= 2.2) {
            ctx.lineWidth = 0.9;
            ctx.strokeStyle = "#9a8a52";
            ctx.stroke();
          }
        } else if (n.kind === "jewel") {
          ctx.fillStyle = "#2e6e68";
          ctx.fill();
          if (r >= 2.2) {
            ctx.lineWidth = 0.9;
            ctx.strokeStyle = "#4da49b";
            ctx.stroke();
          }
        } else if (n.isAttr) {
          ctx.fillStyle = "#464656";
          ctx.fill();
          if (r >= 2.2) {
            ctx.lineWidth = 0.8;
            ctx.strokeStyle = "#16161a";
            ctx.stroke();
          }
        } else {
          ctx.fillStyle = "#383844";
          ctx.fill();
          if (r >= 2.2) {
            ctx.lineWidth = 0.8;
            ctx.strokeStyle = "#16161a";
            ctx.stroke();
          }
        }
      }

      if (hasChoices && s >= 0.03) {
        ctx.beginPath();
        ctx.arc(sx + r * 0.78, sy + r * 0.78, Math.max(2.4, Math.min(4.0, r * 0.28)), 0, Math.PI * 2);
        ctx.fillStyle = "#38bdf8";
        ctx.fill();
        ctx.lineWidth = 1.2;
        ctx.strokeStyle = "#121215";
        ctx.stroke();
      }

      if (isHover || isPicked) {
        ctx.globalAlpha = 1;
        ctx.beginPath();
        ctx.arc(sx, sy, r + (isPicked ? 5.5 : 4.5), 0, Math.PI * 2);
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = 2;
        ctx.stroke();
      }
      ctx.restore();

      if (aiTarget) {
        aiBadges.push({ sx: sx + r + 5, sy: sy - r - 4, num: aiTarget.num });
      }

      if (
        isHover
        || isPicked
        || !!aiTarget
        || (n.kind === "keystone" && s >= 0.045)
        || (n.asc && isAlloc && n.kind !== "normal" && s >= 0.045)
        || (n.kind === "notable" && ((isAlloc && s >= 0.055) || (n.asc && s >= 0.085) || s >= 0.14))
        || (isHit && s >= 0.05)
      ) {
        const eff = resolveTreeNode(n);
        const lblName = aiTarget?.item?.name || eff.name;
        if (lblName) {
          labelsToDraw.push({
            sx,
            sy: sy - r - 5,
            name: lblName,
            highlight: isHover || isPicked || isHit,
            isAlloc,
            isAi: !!aiTarget,
            isAsc: !!n.asc,
          });
        }
      }
    }

    if (aiBadges.length) {
      ctx.save();
      ctx.font = '700 10px "Inter", "Segoe UI", sans-serif';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      for (const b of aiBadges) {
        ctx.beginPath();
        ctx.arc(b.sx, b.sy, 8.5, 0, Math.PI * 2);
        ctx.fillStyle = "#103b2c";
        ctx.fill();
        ctx.lineWidth = 1.6;
        ctx.strokeStyle = "#34d399";
        ctx.stroke();
        ctx.fillStyle = "#a7f3d0";
        ctx.fillText(String(b.num), b.sx, b.sy + 0.5);
      }
      ctx.restore();
    }

    if (labelsToDraw.length) {
      ctx.textAlign = "center";
      ctx.textBaseline = "bottom";
      for (const lbl of labelsToDraw.slice(0, 80)) {
        ctx.font = `${lbl.isAlloc || lbl.isAi || lbl.highlight ? "600" : "500"} 11px "Inter", "Segoe UI", sans-serif`;
        ctx.lineWidth = lbl.isAlloc || lbl.isAi ? 3.5 : 3;
        ctx.strokeStyle = "rgba(18, 18, 21, 0.94)";
        ctx.strokeText(lbl.name, lbl.sx, lbl.sy);
        ctx.fillStyle = lbl.highlight ? "#ffffff" : lbl.isAi ? "#6ee7b7" : lbl.isAlloc ? "#fff8dc" : lbl.isAsc ? "#a9b0cc" : "#e5e5ea";
        ctx.fillText(lbl.name, lbl.sx, lbl.sy);
      }
    }
  }

  function findHitNode(px, py) {
    const s = treeView.scale;
    const tx = treeView.tx;
    const ty = treeView.ty;
    const alloc = getAllocatedSet();
    const curAsc = activeTreeAsc();
    const variants = activeNodeVariants();
    let best = null;
    let bestDist = Math.max(10, Math.min(22, 46 * s));
    for (const n of treeView.nodeList) {
      if (n.kind === "start") continue;
      if (!isNodeVisibleOnCanvas(n, alloc, curAsc, variants, treeView.hoverId)) continue;
      const p = getNodeRenderPos(n, curAsc);
      const dx = p.x * s + tx - px;
      const dy = p.y * s + ty - py;
      const d = Math.hypot(dx, dy);
      if (d < bestDist - 0.5 || (Math.abs(d - bestDist) <= 0.5 && n.asc && !best?.asc)) {
        bestDist = d;
        best = n;
      }
    }
    return best;
  }

  function closeVariantPicker() {
    treeView.pickerNodeId = null;
    const pop = $("tree-variant-popover");
    if (pop) {
      pop.hidden = true;
      pop.innerHTML = "";
    }
    if ($("view-passives")?.classList.contains("active")) drawTreeCanvas();
  }

  function openVariantPicker(node, px, py) {
    const pop = $("tree-variant-popover");
    const card = pop?.parentElement;
    if (!pop || !card || !node) return;
    const tip = $("tree-tooltip");
    if (tip) tip.hidden = true;

    const alloc = getAllocatedSet();
    const curAsc = activeTreeAsc();
    const eff = resolveTreeNode(node);
    const effAsc = effectiveAscName(node);
    const isAlloc = alloc.has(node.id);
    const choiceIds = treeView.choiceGroups[String(node.id)] || [];
    const choiceKids = choiceIds.map((id) => treeView.nodeMap.get(Number(id))).filter(Boolean);
    const isVarNode = eff.variantOptions.length > 0;
    const isHubNode = !isVarNode && choiceKids.length > 0;
    if (!isVarNode && !isHubNode) return;

    treeView.pickerNodeId = node.id;
    let bodyHtml = "";
    let count = 0;
    let canUnalloc = isAlloc;

    if (isVarNode) {
      count = eff.variantOptions.length;
      bodyHtml = eff.variantOptions.map((o) => {
        const isSel = isAlloc && o.effectId === eff.selectedEffectId;
        const stHtml = (o.stats || []).length
          ? `<div class="tree-vp-opt-stats">${esc(o.stats.slice(0, 6).join(" · "))}</div>`
          : "";
        return `<button type="button" class="tree-vp-opt${isSel ? " active" : ""}" data-vp-eid="${o.effectId}">
          <div class="tree-vp-opt-title"><span>${esc(o.label || o.name || `#${o.effectId}`)}</span>${isSel ? `<span class="tree-vp-opt-check">✓</span>` : ""}</div>
          ${stHtml}
        </button>`;
      }).join("");
    } else {
      count = choiceKids.length;
      if (choiceKids.some((k) => alloc.has(k.id))) canUnalloc = true;
      bodyHtml = choiceKids.map((kid) => {
        const keff = resolveTreeNode(kid);
        const isSel = alloc.has(kid.id);
        const stHtml = (keff.stats || []).length
          ? `<div class="tree-vp-opt-stats">${esc(keff.stats.slice(0, 6).join(" · "))}</div>`
          : "";
        return `<button type="button" class="tree-vp-opt${isSel ? " active" : ""}" data-vp-kid="${kid.id}">
          <div class="tree-vp-opt-title"><span>${esc(keff.name || `#${kid.id}`)}</span>${isSel ? `<span class="tree-vp-opt-check">✓</span>` : ""}</div>
          ${stHtml}
        </button>`;
      }).join("");
    }

    const headTitle = node.name || eff.name || `#${node.id}`;
    const subTxt = `${effAsc ? `${effAsc} · ` : ""}${tr("tree_variant_choose")} (${count})`;
    const footHtml = canUnalloc
      ? `<div class="tree-vp-foot"><button type="button" class="btn-ghost small danger" id="btn-vp-unalloc">${esc(tr("tree_variant_unalloc"))}</button></div>`
      : "";

    pop.innerHTML = `<div class="tree-vp-head">
      <div><div class="tree-vp-title">${esc(headTitle)}</div><div class="tree-vp-sub">${esc(subTxt)}</div></div>
      <button type="button" class="tree-vp-close" id="btn-vp-close" aria-label="Close">×</button>
    </div>
    <div class="tree-vp-list">${bodyHtml}</div>${footHtml}`;
    pop.hidden = false;

    const p = getNodeRenderPos(node, curAsc);
    const sx = Number.isFinite(px) ? px : p.x * treeView.scale + treeView.tx;
    const sy = Number.isFinite(py) ? py : p.y * treeView.scale + treeView.ty;
    const cw = card.clientWidth;
    const ch = card.clientHeight;
    const pw = 272;
    const left = sx + 18 + pw <= cw - 8 ? sx + 18 : Math.max(8, sx - pw - 18);
    const clampedLeft = Math.min(Math.max(8, left), Math.max(8, cw - pw - 8));
    const popH = Math.min(pop.offsetHeight || 240, ch - 20);
    const clampedTop = Math.min(Math.max(8, sy - 24), Math.max(8, ch - popH - 8));
    pop.style.left = `${clampedLeft}px`;
    pop.style.top = `${clampedTop}px`;

    const closeBtn = $("btn-vp-close");
    if (closeBtn) closeBtn.onclick = () => closeVariantPicker();
    const unallocBtn = $("btn-vp-unalloc");
    if (unallocBtn) {
      unallocBtn.onclick = async () => {
        await togglePassiveNode(node.id, false);
        closeVariantPicker();
      };
    }
    pop.querySelectorAll("[data-vp-eid]").forEach((btn) => {
      btn.onclick = async () => {
        await setPassiveVariant(node.id, btn.dataset.vpEid, state.treeAutoPath);
        closeVariantPicker();
      };
    });
    pop.querySelectorAll("[data-vp-kid]").forEach((btn) => {
      btn.onclick = async () => {
        await togglePassiveNode(btn.dataset.vpKid, true);
        closeVariantPicker();
      };
    });
    drawTreeCanvas();
  }

  function showTreeTooltip(node, px, py) {
    const tip = $("tree-tooltip");
    const card = tip?.parentElement;
    if (!tip || !card) return;
    if (!node || treeView.pickerNodeId !== null) {
      tip.hidden = true;
      return;
    }
    const eff = resolveTreeNode(node);
    const effAsc = effectiveAscName(node);
    const kindLbl = effAsc ? `${effAsc} · ${node.kind}` : node.kind;
    const statsHtml = eff.stats.length
      ? `<ul class="tree-tooltip-stats">${eff.stats.slice(0, 6).map((st) => `<li>${esc(st)}</li>`).join("")}</ul>`
      : "";
    const choiceKids = (treeView.choiceGroups[String(node.id)] || []).map((id) => treeView.nodeMap.get(Number(id))).filter(Boolean);
    let choicesHtml = "";
    if (eff.variantOptions.length) {
      const hint = tr("tree_variant_click_hint").replace("{n}", String(eff.variantOptions.length));
      choicesHtml = `<div class="tree-tooltip-meta" style="margin-top:4px;color:#38bdf8">${esc(hint)}</div><div class="tree-tooltip-meta">${esc(eff.variantOptions.map((o) => o.label || o.name).filter(Boolean).join(" / "))}</div>`;
    } else if (choiceKids.length) {
      const hint = tr("tree_variant_click_hint").replace("{n}", String(choiceKids.length));
      choicesHtml = `<div class="tree-tooltip-meta" style="margin-top:4px;color:#38bdf8">${esc(hint)}</div><div class="tree-tooltip-meta">${esc(choiceKids.map((k) => resolveTreeNode(k).name).filter(Boolean).join(" / "))}</div>`;
    }
    tip.innerHTML = `<div class="tree-tooltip-title">${esc(eff.name || `#${node.id}`)}</div><div class="tree-tooltip-meta">${esc(kindLbl)}</div>${statsHtml}${choicesHtml}`;
    tip.hidden = false;
    const cw = card.clientWidth;
    const ch = card.clientHeight;
    const left = Math.min(Math.max(8, px + 14), Math.max(8, cw - 268));
    const top = Math.min(Math.max(8, py + 14), Math.max(8, ch - 130));
    tip.style.left = `${left}px`;
    tip.style.top = `${top}px`;
  }

  async function togglePassiveNode(nodeId, autoPath) {
    const nid = Number(nodeId);
    const node = treeView.nodeMap.get(nid);
    const wasAlloc = getAllocatedSet().has(nid);
    const curAsc = activeTreeAsc();
    let switchedAsc = false;
    if (node && node.asc && (!curAsc || !nodeBelongsToAsc(node, curAsc)) && !wasAlloc) {
      const targetAsc = node.asc;
      const meta = treeView.ascMetaMap.get(targetAsc);
      const targetCls = meta?.class_name || activeTreeClass() || "";
      await setPassiveNodes(getAllocatedIds(), targetCls, targetAsc);
      switchedAsc = true;
    }
    const res = await api().toggle_passive_node(nid, !!autoPath);
    if (!res?.ok) {
      toast(res?.error || "Failed to update node", "err");
      return;
    }
    state.treeSummary = res.summary || null;
    if (Array.isArray(res.ai_passives)) state.aiPassives = res.ai_passives;
    if (res.analysis) state.analysis = res.analysis;
    if (res.manual) state.manual = res.manual;
    if (res.profiles) state.profiles = res.profiles;
    if (res.node_variants && state.manual) state.manual.node_variants = res.node_variants;
    if (wasAlloc) {
      treeView.hoverPathNodes = new Set();
      treeView.hoverPathEdgeKeys = new Set();
    } else {
      updateHoverPath(treeView.hoverId ? treeView.nodeMap.get(treeView.hoverId) : null);
    }
    renderAll();
    if (switchedAsc) fitCenterAscendancy();
  }

  async function setPassiveVariant(nodeId, effectId, autoPath = state.treeAutoPath) {
    const res = await api().set_passive_variant(Number(nodeId), Number(effectId), !!autoPath);
    if (!res?.ok) {
      toast(res?.error || "Failed to update variant", "err");
      return;
    }
    state.treeSummary = res.summary || null;
    if (Array.isArray(res.ai_passives)) state.aiPassives = res.ai_passives;
    if (res.analysis) state.analysis = res.analysis;
    if (res.manual) state.manual = res.manual;
    if (res.profiles) state.profiles = res.profiles;
    if (res.node_variants && state.manual) state.manual.node_variants = res.node_variants;
    updateHoverPath(treeView.hoverId ? treeView.nodeMap.get(treeView.hoverId) : null);
    renderAll();
  }

  async function setPassiveNodes(nodeIds, cls, asc) {
    const res = await api().set_passive_nodes(
      nodeIds,
      cls === undefined ? null : cls,
      asc === undefined ? null : asc
    );
    if (!res?.ok) {
      toast(res?.error || "Failed to update passive tree", "err");
      return;
    }
    state.treeSummary = res.summary || null;
    if (Array.isArray(res.ai_passives)) state.aiPassives = res.ai_passives;
    if (res.analysis) state.analysis = res.analysis;
    if (res.manual) state.manual = res.manual;
    if (res.profiles) state.profiles = res.profiles;
    if (res.node_variants && state.manual) state.manual.node_variants = res.node_variants;
    updateHoverPath(treeView.hoverId ? treeView.nodeMap.get(treeView.hoverId) : null);
    renderAll();
  }

  async function allocateAiRouteStep(item) {
    if (!item) return;
    if (item.variant_effect_id !== null && item.variant_effect_id !== undefined && Number.isFinite(Number(item.variant_effect_id))) {
      await setPassiveVariant(item.id, item.variant_effect_id, true);
    } else {
      await togglePassiveNode(item.id, true);
    }
  }

  function fitBoxOnTreeCanvas(nodeIds) {
    const canvas = $("tree-canvas");
    if (!canvas || !state.treeData) return;
    const rect = canvas.getBoundingClientRect();
    const cw = Math.max(100, rect.width || 720);
    const ch = Math.max(100, rect.height || 520);
    const curAsc = activeTreeAsc();
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    for (const rawId of nodeIds || []) {
      const id = Number(rawId);
      const n = treeView.nodeMap.get(id);
      let p = null;
      if (n) {
        p = getNodeRenderPos(n, curAsc);
      } else {
        const cs = treeView.classStarts.find((x) => Number(x.id) === id);
        if (cs) p = { x: Number(cs.x), y: Number(cs.y) };
      }
      if (!p) continue;
      if (p.x < minX) minX = p.x;
      if (p.x > maxX) maxX = p.x;
      if (p.y < minY) minY = p.y;
      if (p.y > maxY) maxY = p.y;
    }
    if (!Number.isFinite(minX)) {
      if (curAsc) fitCenterAscendancy();
      else fitTreeView();
      return;
    }
    const spanX = Math.max(420, maxX - minX + 460);
    const spanY = Math.max(420, maxY - minY + 460);
    const scale = Math.max(0.015, Math.min(0.32, Math.min((cw * 0.72) / spanX, (ch * 0.72) / spanY)));
    treeView.scale = scale;
    treeView.tx = cw / 2 - ((minX + maxX) / 2) * scale;
    treeView.ty = ch / 2 - ((minY + maxY) / 2) * scale;
    drawTreeCanvas();
  }

  async function focusAiRouteStep(targetId) {
    const tid = Number(targetId);
    const item = (state.aiPassives || []).find((x) => Number(x.id) === tid);
    state.showAiRoute = true;
    state.aiRouteFocusId = Number.isFinite(tid) ? tid : null;
    if (!$("view-passives")?.classList.contains("active")) {
      switchView("passives");
    }
    await ensureTreeLoaded();
    const curAsc = activeTreeAsc();
    if (item && item.ascendancy && (!curAsc || curAsc.toLowerCase() !== String(item.ascendancy).toLowerCase())) {
      const meta = treeView.ascMetaMap.get(item.ascendancy);
      const cls = meta?.class_name || activeTreeClass() || "";
      treeView.lastSyncedAsc = item.ascendancy;
      treeView.lastSyncedCls = cls;
      await setPassiveNodes(getAllocatedIds(), cls, item.ascendancy);
    }
    renderTreeSidebar();
    requestAnimationFrame(() => {
      resizeTreeCanvas();
      if (item && !item.allocated) {
        const ids = [];
        if (item.seed_id !== null && item.seed_id !== undefined) ids.push(item.seed_id);
        for (const pid of item.path || []) ids.push(pid);
        ids.push(item.id);
        fitBoxOnTreeCanvas(ids);
      } else if (Number.isFinite(tid)) {
        focusTreeNode(tid);
      } else {
        drawTreeCanvas();
      }
    });
  }

  function renderAiStepRowHtml(item, idx, compact = false) {
    const isDone = !!item.allocated || getAllocatedSet().has(Number(item.id));
    const ptsTxt = isDone
      ? tr("ai_route_taken")
      : tr("ai_route_pts").replace("{n}", String(item.points ?? (item.path || []).length));
    const allocTxt = tr("ai_route_alloc").replace("{n}", String(item.points ?? (item.path || []).length));
    const trail = !isDone && Array.isArray(item.path_names) && item.path_names.length
      ? `${tr("ai_route_path_lbl")} ${item.path_names.join(" → ")}`
      : "";
    const ascBadge = item.ascendancy ? `<span class="kind-badge ascendancy">${esc(item.ascendancy)}</span>` : "";
    const isFocused = state.aiRouteFocusId !== null && Number(state.aiRouteFocusId) === Number(item.id);
    return `<div class="ai-route-step${isDone ? " is-done" : ""}${isFocused ? " is-focused" : ""}" data-route-step="${item.id}">
      <span class="ai-step-num">${isDone ? "✓" : idx + 1}</span>
      <div class="ai-step-main" data-route-focus="${item.id}">
        <div class="ai-step-title"><span>${esc(item.name || `#${item.id}`)}</span>${ascBadge}<span class="ai-step-pts">${esc(ptsTxt)}</span></div>
        ${!compact && item.reason ? `<div class="ai-step-reason">${esc(item.reason)}</div>` : ""}
        ${trail ? `<div class="ai-step-trail">${esc(trail)}</div>` : ""}
        <div class="ai-step-actions">
          <button type="button" class="btn-secondary small" data-route-locate="${item.id}">${esc(tr("ai_route_locate"))}</button>
          ${!isDone ? `<button type="button" class="btn-secondary small" data-route-alloc="${item.id}">${esc(allocTxt)}</button>` : ""}
        </div>
      </div>
    </div>`;
  }

  function wireAiRouteStepEvents(container, rerenderMini) {
    if (!container) return;
    container.querySelectorAll("[data-route-step]").forEach((row) => {
      row.onmouseenter = () => {
        const nid = Number(row.dataset.routeStep);
        if (state.aiRouteFocusId !== nid) {
          state.aiRouteFocusId = nid;
          if (rerenderMini) drawAiRouteMiniMap();
          if ($("view-passives")?.classList.contains("active")) drawTreeCanvas();
        }
      };
    });
    container.querySelectorAll("[data-route-locate]").forEach((btn) => {
      btn.onclick = (e) => {
        e.stopPropagation();
        focusAiRouteStep(btn.dataset.routeLocate);
      };
    });
    container.querySelectorAll("[data-route-focus]").forEach((el) => {
      el.onclick = (e) => {
        if (e.target.closest("button")) return;
        focusAiRouteStep(el.dataset.routeFocus);
      };
    });
    container.querySelectorAll("[data-route-alloc]").forEach((btn) => {
      btn.onclick = async (e) => {
        e.stopPropagation();
        const item = (state.aiPassives || []).find((x) => Number(x.id) === Number(btn.dataset.routeAlloc));
        if (item) await allocateAiRouteStep(item);
      };
    });
  }

  function drawAiRouteMiniMap() {
    const canvas = $("ai-route-canvas");
    if (!canvas || !state.treeData) return;
    const rect = canvas.getBoundingClientRect();
    const w = rect.width;
    const h = rect.height;
    if (w < 20 || h < 20) return;
    const dpr = Math.max(1, Math.min(2, window.devicePixelRatio || 1));
    const cw = Math.round(w * dpr);
    const ch = Math.round(h * dpr);
    if (canvas.width !== cw || canvas.height !== ch) {
      canvas.width = cw;
      canvas.height = ch;
    }
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const list = Array.isArray(state.aiPassives) ? state.aiPassives : [];
    const alloc = getAllocatedSet();
    const focusId = state.aiRouteFocusId !== null ? Number(state.aiRouteFocusId) : null;
    const activeItems = list.filter((x) => x && !x.allocated && !alloc.has(Number(x.id)));
    const focusItem = focusId !== null ? activeItems.find((x) => Number(x.id) === focusId) : null;
    const targetItem = focusItem || activeItems[0] || null;
    const miniAsc = targetItem?.ascendancy || activeTreeAsc() || "";

    const getPos = (id) => {
      const n = treeView.nodeMap.get(Number(id));
      if (n) {
        if (n.asc && miniAsc && nodeBelongsToAsc(n, miniAsc)) {
          const meta = getAscRenderMeta(miniAsc, n.asc);
          if (meta && Number.isFinite(meta.x) && Number.isFinite(meta.y)) {
            return { x: n.x - meta.x, y: n.y - meta.y };
          }
        }
        return { x: n.x, y: n.y };
      }
      const cs = treeView.classStarts.find((c) => Number(c.id) === Number(id));
      if (cs) return { x: Number(cs.x), y: Number(cs.y) };
      return null;
    };

    const routeIds = new Set();
    const routeEdgeSet = new Set();
    const directed = [];
    const targetBadges = [];
    const itemsToShow = focusItem ? [focusItem] : (
      miniAsc
        ? activeItems.filter((it) => (it.ascendancy || "") === miniAsc)
        : activeItems.filter((it) => !it.ascendancy)
    );
    const effectiveItems = itemsToShow.length ? itemsToShow : activeItems.slice(0, 1);
    for (const item of effectiveItems) {
      const num = list.indexOf(item) + 1;
      if (item.seed_id !== null && item.seed_id !== undefined) routeIds.add(Number(item.seed_id));
      for (const pid of item.path || []) routeIds.add(Number(pid));
      routeIds.add(Number(item.id));
      targetBadges.push({ id: Number(item.id), num, name: item.name || "" });
      for (const pair of item.edges || []) {
        if (!Array.isArray(pair) || pair.length < 2) continue;
        const u = Number(pair[0]), v = Number(pair[1]);
        const ek = edgeKey(u, v);
        if (!routeEdgeSet.has(ek)) {
          routeEdgeSet.add(ek);
          directed.push([u, v]);
        }
      }
    }

    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    for (const id of routeIds) {
      const p = getPos(id);
      if (!p) continue;
      if (p.x < minX) minX = p.x;
      if (p.x > maxX) maxX = p.x;
      if (p.y < minY) minY = p.y;
      if (p.y > maxY) maxY = p.y;
    }
    if (!Number.isFinite(minX)) {
      for (const n of treeView.nodeList) {
        if (miniAsc ? !nodeBelongsToAsc(n, miniAsc) : !!n.asc) continue;
        const p = getPos(n.id);
        if (!p) continue;
        if (p.x < minX) minX = p.x;
        if (p.x > maxX) maxX = p.x;
        if (p.y < minY) minY = p.y;
        if (p.y > maxY) maxY = p.y;
      }
    }
    if (!Number.isFinite(minX)) {
      minX = -500; maxX = 500; minY = -500; maxY = 500;
    }

    const spanX = Math.max(300, maxX - minX + 360);
    const spanY = Math.max(300, maxY - minY + 320);
    const s = Math.max(0.02, Math.min(0.45, Math.min((w * 0.78) / spanX, (h * 0.74) / spanY)));
    const tx = w / 2 - ((minX + maxX) / 2) * s;
    const ty = h / 2 - ((minY + maxY) / 2) * s;
    const toSx = (x) => x * s + tx;
    const toSy = (y) => y * s + ty;

    ctx.fillStyle = "#121215";
    ctx.fillRect(0, 0, w, h);

    // Subtle local context edges & allocated gold context
    const ctxEdges = [];
    const allocEdges = [];
    const routeEdges = [];
    const edgeLookup = new Map();
    const padW = 550;
    for (const e of state.treeData.edges || []) {
      const na = treeView.nodeMap.get(e[0]);
      const nb = treeView.nodeMap.get(e[1]);
      if (!na || !nb) continue;
      if (miniAsc ? (!nodeBelongsToAsc(na, miniAsc) || !nodeBelongsToAsc(nb, miniAsc)) : (na.asc || nb.asc)) continue;
      const pa = getPos(na.id);
      const pb = getPos(nb.id);
      if (!pa || !pb) continue;
      if (Math.max(pa.x, pb.x) < minX - padW || Math.min(pa.x, pb.x) > maxX + padW || Math.max(pa.y, pb.y) < minY - padW || Math.min(pa.y, pb.y) > maxY + padW) continue;
      const off = { dx: pa.x - na.x, dy: pa.y - na.y };
      const ek = edgeKey(na.id, nb.id);
      edgeLookup.set(ek, [e, off.dx, off.dy]);
      if (routeEdgeSet.has(ek)) routeEdges.push([e, na, nb, off.dx, off.dy]);
      else if (isEdgeAllocated(na, nb, alloc)) allocEdges.push([e, na, nb, off.dx, off.dy]);
      else ctxEdges.push([e, na, nb, off.dx, off.dy]);
    }

    const strokeBucket = (items, color, lw) => {
      if (!items.length) return;
      ctx.strokeStyle = color;
      ctx.lineWidth = lw;
      ctx.beginPath();
      for (const [e, na, nb, dx, dy] of items) traceTreeEdge(ctx, e, na, nb, s, tx, ty, dx, dy);
      ctx.stroke();
    };
    strokeBucket(ctxEdges, "rgba(116, 122, 152, 0.28)", Math.max(0.8, Math.min(2.0, s * 10)));
    strokeBucket(allocEdges, "#ffe066", Math.max(1.8, Math.min(3.5, s * 22)));
    // Also draw class start spokes touching visible route
    for (const cs of treeView.classStarts) {
      if (miniAsc) continue;
      for (const lid of cs.linked || []) {
        const ek = edgeKey(Number(cs.id), Number(lid));
        const ln = treeView.nodeMap.get(Number(lid));
        if (!ln) continue;
        if (routeEdgeSet.has(ek)) {
          ctx.save();
          ctx.beginPath();
          ctx.moveTo(toSx(cs.x), toSy(cs.y));
          ctx.lineTo(toSx(ln.x), toSy(ln.y));
          ctx.strokeStyle = "rgba(52, 211, 153, 0.30)";
          ctx.lineWidth = 5.5;
          ctx.stroke();
          ctx.setLineDash([5, 3]);
          ctx.beginPath();
          ctx.moveTo(toSx(cs.x), toSy(cs.y));
          ctx.lineTo(toSx(ln.x), toSy(ln.y));
          ctx.strokeStyle = "#34d399";
          ctx.lineWidth = 2.2;
          ctx.stroke();
          ctx.restore();
        } else if (alloc.has(Number(lid))) {
          ctx.beginPath();
          ctx.moveTo(toSx(cs.x), toSy(cs.y));
          ctx.lineTo(toSx(ln.x), toSy(ln.y));
          ctx.strokeStyle = "#ffe066";
          ctx.lineWidth = 2.0;
          ctx.stroke();
        }
      }
    }

    if (routeEdges.length) {
      strokeBucket(routeEdges, "rgba(52, 211, 153, 0.28)", 5.8);
      ctx.save();
      ctx.setLineDash([5, 3]);
      strokeBucket(routeEdges, "#34d399", 2.3);
      ctx.restore();
    }
    for (const [u, v] of directed) {
      const fromN = treeView.nodeMap.get(u) || treeView.classStarts.find((c) => Number(c.id) === u);
      const toN = treeView.nodeMap.get(v) || treeView.classStarts.find((c) => Number(c.id) === v);
      if (!fromN || !toN) continue;
      const fp = getPos(u);
      const found = edgeLookup.get(edgeKey(u, v));
      const dx = found ? found[1] : (fp ? fp.x - (fromN.x || 0) : 0);
      const dy = found ? found[2] : (fp ? fp.y - (fromN.y || 0) : 0);
      drawEdgeArrow(ctx, found ? found[0] : null, fromN, toN, s, tx, ty, dx, dy, "#6ee7b7", 5.2);
    }

    // Draw local nodes
    for (const n of treeView.nodeList) {
      if (miniAsc ? !nodeBelongsToAsc(n, miniAsc) : !!n.asc) continue;
      const p = getPos(n.id);
      if (!p) continue;
      if (p.x < minX - padW || p.x > maxX + padW || p.y < minY - padW || p.y > maxY + padW) continue;
      const isAlloc = alloc.has(n.id);
      const isRoute = routeIds.has(n.id);
      const isTarget = targetBadges.some((b) => b.id === n.id);
      const sx = toSx(p.x), sy = toSy(p.y);
      const r = isTarget ? 6.5 : n.kind === "start" ? 5.5 : isRoute ? 4.2 : isAlloc ? 3.8 : 2.3;
      ctx.beginPath();
      ctx.arc(sx, sy, r, 0, Math.PI * 2);
      if (isTarget) {
        ctx.fillStyle = "#12362a";
        ctx.fill();
        ctx.lineWidth = 2.2;
        ctx.strokeStyle = "#34d399";
        ctx.stroke();
      } else if (isAlloc) {
        ctx.fillStyle = "#ffd859";
        ctx.fill();
        ctx.lineWidth = 1.2;
        ctx.strokeStyle = "#ffffff";
        ctx.stroke();
      } else if (n.kind === "start") {
        ctx.fillStyle = "#2b303c";
        ctx.fill();
        ctx.lineWidth = 1.4;
        ctx.strokeStyle = "#98a2bd";
        ctx.stroke();
      } else if (isRoute) {
        ctx.fillStyle = "#103b2c";
        ctx.fill();
        ctx.lineWidth = 1.5;
        ctx.strokeStyle = "#34d399";
        ctx.stroke();
      } else {
        ctx.fillStyle = "#383846";
        ctx.fill();
      }
    }

    // Class start hub if visible inside main route
    if (!miniAsc) {
      for (const cs of treeView.classStarts) {
        if (!routeIds.has(Number(cs.id))) continue;
        const sx = toSx(cs.x), sy = toSy(cs.y);
        ctx.beginPath();
        ctx.arc(sx, sy, 6.0, 0, Math.PI * 2);
        ctx.fillStyle = "#2f7fd6";
        ctx.fill();
        ctx.lineWidth = 1.5;
        ctx.strokeStyle = "#d7ebff";
        ctx.stroke();
      }
    }

    // Numbered badges + target labels
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    for (const b of targetBadges) {
      const p = getPos(b.id);
      if (!p) continue;
      const sx = toSx(p.x);
      const sy = toSy(p.y);
      ctx.font = '700 9.5px "Inter", "Segoe UI", sans-serif';
      ctx.fillStyle = "#a7f3d0";
      ctx.fillText(String(b.num), sx, sy + 0.5);
      if (b.name) {
        ctx.font = '600 10.5px "Inter", "Segoe UI", sans-serif';
        ctx.textBaseline = "bottom";
        ctx.lineWidth = 3;
        ctx.strokeStyle = "rgba(18, 18, 21, 0.94)";
        ctx.strokeText(b.name, sx, sy - 9);
        ctx.fillStyle = "#6ee7b7";
        ctx.fillText(b.name, sx, sy - 9);
        ctx.textBaseline = "middle";
      }
    }
    ctx.restore();
  }

  function renderTreeAiRouteCard() {
    const card = $("tree-ai-route-card");
    if (!card) return;
    const list = Array.isArray(state.aiPassives) ? state.aiPassives : [];
    if (!list.length) {
      card.hidden = true;
      card.innerHTML = "";
      return;
    }
    card.hidden = false;
    const toggleLbl = state.showAiRoute ? tr("ai_route_hide") : tr("ai_route_show");
    card.innerHTML = `<div class="card-head" style="margin-bottom:4px">
      <h3><i class="tree-dot ai" style="margin-right:5px;vertical-align:middle"></i>${esc(tr("ai_route_title"))}</h3>
      <div class="btn-row" style="gap:4px">
        <button type="button" class="btn-ghost small" id="btn-tree-ai-toggle">${esc(toggleLbl)}</button>
        <button type="button" class="btn-ghost small danger" id="btn-tree-ai-clear">×</button>
      </div>
    </div>
    <div class="ai-route-steps">${list.map((it, i) => renderAiStepRowHtml(it, i, true)).join("")}</div>`;
    const tog = $("btn-tree-ai-toggle");
    if (tog) {
      tog.onclick = () => {
        state.showAiRoute = !state.showAiRoute;
        renderTreeAiRouteCard();
        drawTreeCanvas();
      };
    }
    const clr = $("btn-tree-ai-clear");
    if (clr) {
      clr.onclick = async () => {
        const res = await api().clear_ai_passives();
        if (res?.ok) {
          state.aiPassives = [];
          state.aiRouteFocusId = null;
          renderTreeAiRouteCard();
          renderAiPassivePlan();
          drawTreeCanvas();
        }
      };
    }
    wireAiRouteStepEvents(card, false);
  }

  function renderAiPassivePlan() {
    const card = $("ai-passive-plan");
    if (!card) return;
    const list = Array.isArray(state.aiPassives) ? state.aiPassives : [];
    if (!list.length) {
      card.hidden = true;
      card.innerHTML = "";
      return;
    }
    card.hidden = false;
    const mapInner = state.treeData
      ? `<canvas id="ai-route-canvas"></canvas><div class="ai-route-map-hint">${esc(tr("ai_route_map_hint"))}</div>`
      : `<div class="tree-overlay">${esc(tr("ai_route_loading"))}</div>`;
    card.innerHTML = `<div class="ai-route-head">
      <div>
        <h3><i class="tree-dot ai"></i>${esc(tr("ai_route_title"))}</h3>
        <p class="ai-route-sub">${esc(tr("ai_route_sub"))}</p>
      </div>
      <div class="btn-row">
        <button type="button" class="btn-secondary small" id="btn-ai-route-open">${esc(tr("ai_route_open_tree"))}</button>
        <button type="button" class="btn-ghost small danger" id="btn-ai-route-clear">${esc(tr("ai_route_clear"))}</button>
      </div>
    </div>
    <div class="ai-route-body">
      <div class="ai-route-map-wrap">${mapInner}</div>
      <div class="ai-route-steps">${list.map((it, i) => renderAiStepRowHtml(it, i, false)).join("")}</div>
    </div>`;

    const openBtn = $("btn-ai-route-open");
    if (openBtn) {
      openBtn.onclick = () => {
        const firstUnalloc = list.find((x) => !x.allocated) || list[0];
        if (firstUnalloc) focusAiRouteStep(firstUnalloc.id);
        else switchView("passives");
      };
    }
    const clrBtn = $("btn-ai-route-clear");
    if (clrBtn) {
      clrBtn.onclick = async () => {
        const res = await api().clear_ai_passives();
        if (res?.ok) {
          state.aiPassives = [];
          state.aiRouteFocusId = null;
          renderAiPassivePlan();
          renderTreeAiRouteCard();
          if ($("view-passives")?.classList.contains("active")) drawTreeCanvas();
        }
      };
    }
    const canvas = $("ai-route-canvas");
    if (canvas) {
      canvas.onclick = () => {
        const target = list.find((x) => Number(x.id) === Number(state.aiRouteFocusId))
          || list.find((x) => !x.allocated)
          || list[0];
        if (target) focusAiRouteStep(target.id);
      };
    }
    wireAiRouteStepEvents(card, true);

    if (!state.treeData && !state.treeLoading) {
      ensureTreeLoaded(false, true);
    } else if (state.treeData) {
      requestAnimationFrame(drawAiRouteMiniMap);
    }
  }

  function renderTreeSidebar() {
    renderTreeAiRouteCard();
    const alloc = getAllocatedSet();
    const matches = computeTreeMatches();
    const countEl = $("tree-results-count");
    if (countEl) countEl.textContent = state.treeData ? String(matches.length) : "";
    const listEl = $("tree-search-results");
    if (listEl) {
      if (!matches.length) {
        listEl.innerHTML = `<p class="muted small">${esc(tr("tree_no_results"))}</p>`;
      } else {
        listEl.innerHTML = matches.map((n) => {
          const eff = resolveTreeNode(n);
          const isAlloc = alloc.has(n.id);
          const effAsc = effectiveAscName(n);
          const badgeKind = effAsc ? "ascendancy" : n.kind;
          const badgeTxt = effAsc || n.kind;
          const varSel = eff.variantOptions.length
            ? `<select class="tree-variant-sel" data-var-nid="${n.id}" aria-label="${esc(tr("tree_variant_pick"))}">${!isAlloc || eff.selectedEffectId === null ? `<option value="" selected disabled>${esc(tr("tree_variant_placeholder"))}</option>` : ""}${eff.variantOptions.map((o) => `<option value="${o.effectId}"${isAlloc && o.effectId === eff.selectedEffectId ? " selected" : ""}>${esc(o.label || o.name)}</option>`).join("")}</select>`
            : "";
          return `<div class="tree-node-row${isAlloc ? " is-alloc" : ""}">
            <div class="tree-node-info" data-focus-nid="${n.id}">
              <div class="tree-node-name"><span>${esc(eff.name || `#${n.id}`)}</span><span class="kind-badge ${esc(badgeKind)}">${esc(badgeTxt)}</span></div>
              ${eff.stats.length ? `<div class="tree-node-desc">${esc(eff.stats.slice(0, 2).join(" · "))}</div>` : ""}
              ${varSel}
            </div>
            <button type="button" class="tree-toggle-btn${isAlloc ? " on" : ""}" data-toggle-nid="${n.id}" title="${isAlloc ? "Remove" : "Add"}">${isAlloc ? "✓" : "+"}</button>
          </div>`;
        }).join("");
        listEl.querySelectorAll("[data-focus-nid]").forEach((el) => {
          el.onclick = (e) => {
            if (e.target.closest(".tree-variant-sel")) return;
            focusTreeNode(el.dataset.focusNid);
          };
        });
        listEl.querySelectorAll("[data-toggle-nid]").forEach((el) => {
          el.onclick = () => togglePassiveNode(el.dataset.toggleNid, state.treeAutoPath);
        });
        listEl.querySelectorAll("[data-var-nid]").forEach((sel) => {
          sel.onchange = (e) => {
            e.stopPropagation();
            if (!sel.value) return;
            setPassiveVariant(sel.dataset.varNid, sel.value, state.treeAutoPath);
          };
        });
      }
    }

    const allocNodes = [];
    const varNodes = [];
    let smallCount = 0;
    let jewelCount = 0;
    for (const id of alloc) {
      const n = treeView.nodeMap.get(id);
      if (!n) continue;
      if (n.kind === "keystone" || n.kind === "notable" || n.asc) {
        allocNodes.push(n);
      } else if (n.kind === "jewel") {
        jewelCount++;
      } else if (n.kind === "normal") {
        smallCount++;
      }
      if ((treeView.variantOpts[String(n.id)] || []).length) {
        varNodes.push(n);
      }
    }
    const allocEl = $("tree-allocated-body");
    if (allocEl) {
      if (!alloc.size) {
        allocEl.innerHTML = `<p class="muted small">${esc(tr("tree_none_alloc"))}</p>`;
      } else {
        const chips = [];
        for (const n of allocNodes) {
          const eff = resolveTreeNode(n);
          const cls = n.kind === "keystone" ? "keystone" : n.asc ? "ascendancy" : "notable";
          chips.push(`<span class="chip tree-chip ${cls}" data-focus-nid="${n.id}">${esc(eff.name || `#${n.id}`)} <button type="button" data-rm-nid="${n.id}" title="Remove">×</button></span>`);
        }
        if (jewelCount) chips.push(`<span class="chip">Jewels: ${jewelCount}</span>`);
        if (smallCount) chips.push(`<span class="chip">Small: ${smallCount}</span>`);
        const varPickers = varNodes.map((n) => {
          const eff = resolveTreeNode(n);
          return `<select class="tree-variant-sel" data-alloc-var-nid="${n.id}" aria-label="${esc(eff.name)}">${eff.variantOptions.map((o) => `<option value="${o.effectId}"${o.effectId === eff.selectedEffectId ? " selected" : ""}>${esc(o.label || o.name)}</option>`).join("")}</select>`;
        }).join("");
        allocEl.innerHTML = `<div class="chip-list">${chips.join("")}</div>${varPickers}`;
        allocEl.querySelectorAll("[data-focus-nid]").forEach((el) => {
          el.onclick = (e) => {
            if (e.target.closest("[data-rm-nid]")) return;
            focusTreeNode(el.dataset.focusNid);
          };
        });
        allocEl.querySelectorAll("[data-rm-nid]").forEach((el) => {
          el.onclick = (e) => {
            e.stopPropagation();
            togglePassiveNode(el.dataset.rmNid, false);
          };
        });
        allocEl.querySelectorAll("[data-alloc-var-nid]").forEach((sel) => {
          sel.onchange = () => setPassiveVariant(sel.dataset.allocVarNid, sel.value, state.treeAutoPath);
        });
      }
    }

    const statsEl = $("tree-stats-body");
    if (statsEl) {
      const summaryStats = state.treeSummary?.stats_summary || state.analysis?.tree?.stats_summary || [];
      if (!summaryStats.length) {
        statsEl.innerHTML = `<p class="muted small" style="margin-top:6px">—</p>`;
      } else {
        statsEl.innerHTML = `<ul class="tree-stat-list">${summaryStats.slice(0, 24).map((st) => `<li><span>${esc(st.text)}</span>${st.count > 1 ? `<b>×${st.count}</b>` : ""}</li>`).join("")}</ul>`;
      }
    }

    const nearby = state.treeSummary?.nearby || state.analysis?.tree?.nearby || [];
    treeView.nearbyIds = new Set(nearby.map((x) => Number(x.id)));
    const nearEl = $("tree-nearby-body");
    if (nearEl) {
      if (!nearby.length) {
        nearEl.innerHTML = `<p class="muted small">—</p>`;
      } else {
        nearEl.innerHTML = nearby.slice(0, 18).map((n) => `
          <div class="tree-node-row">
            <div class="tree-node-info" data-focus-nid="${n.id}">
              <div class="tree-node-name"><span>${esc(n.name)}</span><span class="kind-badge notable">${n.dist}</span></div>
              ${n.stats?.length ? `<div class="tree-node-desc">${esc(n.stats.slice(0, 2).join(" · "))}</div>` : ""}
            </div>
            <button type="button" class="tree-toggle-btn" data-add-near="${n.id}" title="Add with path">+</button>
          </div>`).join("");
        nearEl.querySelectorAll("[data-focus-nid]").forEach((el) => {
          el.onclick = () => focusTreeNode(el.dataset.focusNid);
        });
        nearEl.querySelectorAll("[data-add-near]").forEach((el) => {
          el.onclick = () => togglePassiveNode(el.dataset.addNear, true);
        });
      }
    }
  }

  function renderPassives() {
    updateTreeNavPill();
    populateTreeClassSelects();
    const { cls: activeCls, asc: activeAsc } = resolveActiveClassAsc();
    if (state.treeData && (!treeView.fitted || (activeAsc && treeView.lastSyncedAsc !== activeAsc))) {
      resizeTreeCanvas();
      if (activeAsc) fitCenterAscendancy();
      else fitTreeView();
      treeView.fitted = true;
      treeView.lastSyncedAsc = activeAsc;
      treeView.lastSyncedCls = activeCls;
    }
    const alloc = getAllocatedSet();
    let keyCnt = 0;
    let notCnt = 0;
    for (const id of alloc) {
      const n = treeView.nodeMap.get(id);
      if (!n) continue;
      if (n.kind === "keystone") keyCnt++;
      else if (n.kind === "notable") notCnt++;
    }
    const hud = $("tree-hud-stats");
    if (hud) {
      const src = state.analysis?.source || "manual";
      const clsLbl = activeAsc && activeCls && activeAsc !== activeCls
        ? `${activeAsc} (${activeCls})`
        : (activeAsc || activeCls || "");
      const pills = [
        `<span class="tree-hud-pill"><b>${alloc.size}</b> ${esc(tr("tree_points"))}</span>`,
        `<span class="tree-hud-pill">Keystones: <b>${keyCnt}</b></span>`,
        `<span class="tree-hud-pill">Notables: <b>${notCnt}</b></span>`,
      ];
      if (clsLbl) pills.push(`<span class="tree-hud-pill">${esc(clsLbl)}</span>`);
      pills.push(`<span class="tree-hud-pill">${esc(tr(`tree_src_${src}`))}</span>`);
      hud.innerHTML = pills.join("");
    }
    renderTreeSidebar();
    drawTreeCanvas();
  }

  function wireTreeControls() {
    if (treeView.wired) return;
    treeView.wired = true;
    const canvas = $("tree-canvas");
    if (canvas) {
      canvas.addEventListener("mousedown", (e) => {
        treeView.dragging = true;
        treeView.moved = false;
        treeView.startX = e.clientX;
        treeView.startY = e.clientY;
        canvas.classList.add("dragging");
      });
      window.addEventListener("mousemove", (e) => {
        const rect = canvas.getBoundingClientRect();
        if (treeView.dragging) {
          const dx = e.clientX - treeView.startX;
          const dy = e.clientY - treeView.startY;
          if (Math.hypot(dx, dy) > 3) {
            treeView.moved = true;
            if (treeView.pickerNodeId !== null) closeVariantPicker();
          }
          treeView.tx += dx;
          treeView.ty += dy;
          treeView.startX = e.clientX;
          treeView.startY = e.clientY;
          drawTreeCanvas();
          return;
        }
        if (!$("view-passives")?.classList.contains("active")) return;
        const px = e.clientX - rect.left;
        const py = e.clientY - rect.top;
        if (px < 0 || py < 0 || px > rect.width || py > rect.height) {
          if (treeView.hoverId !== null) {
            treeView.hoverId = null;
            updateHoverPath(null);
            showTreeTooltip(null);
            drawTreeCanvas();
          }
          return;
        }
        const hit = findHitNode(px, py);
        const nextId = hit ? hit.id : null;
        if (nextId !== treeView.hoverId) {
          treeView.hoverId = nextId;
          updateHoverPath(hit);
          drawTreeCanvas();
        }
        showTreeTooltip(hit, px, py);
      });
      window.addEventListener("mouseup", () => {
        if (treeView.dragging) {
          treeView.dragging = false;
          canvas.classList.remove("dragging");
        }
      });
      canvas.addEventListener("mouseleave", () => {
        treeView.hoverId = null;
        updateHoverPath(null);
        showTreeTooltip(null);
        drawTreeCanvas();
      });
      canvas.addEventListener("click", (e) => {
        if (treeView.moved) return;
        const rect = canvas.getBoundingClientRect();
        const px = e.clientX - rect.left;
        const py = e.clientY - rect.top;
        const hit = findHitNode(px, py);
        if (!hit) {
          if (treeView.pickerNodeId !== null) closeVariantPicker();
          return;
        }
        if (nodeHasChoices(hit)) {
          openVariantPicker(hit, px, py);
          return;
        }
        if (treeView.pickerNodeId !== null) closeVariantPicker();
        togglePassiveNode(hit.id, state.treeAutoPath);
      });
      canvas.addEventListener("wheel", (e) => {
        e.preventDefault();
        if (treeView.pickerNodeId !== null) closeVariantPicker();
        const rect = canvas.getBoundingClientRect();
        const px = e.clientX - rect.left;
        const py = e.clientY - rect.top;
        const factor = e.deltaY < 0 ? 1.18 : 1 / 1.18;
        const nextScale = Math.max(0.010, Math.min(0.90, treeView.scale * factor));
        const ratio = nextScale / treeView.scale;
        treeView.tx = px - (px - treeView.tx) * ratio;
        treeView.ty = py - (py - treeView.ty) * ratio;
        treeView.scale = nextScale;
        drawTreeCanvas();
      }, { passive: false });
    }
    document.addEventListener("mousedown", (e) => {
      if (treeView.pickerNodeId === null) return;
      if (e.target.closest("#tree-variant-popover") || e.target.closest("#tree-canvas")) return;
      closeVariantPicker();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && treeView.pickerNodeId !== null) {
        closeVariantPicker();
      }
    });
    const zoomAtCenter = (factor) => {
      if (treeView.pickerNodeId !== null) closeVariantPicker();
      const c = $("tree-canvas");
      if (!c) return;
      const rect = c.getBoundingClientRect();
      const px = rect.width / 2;
      const py = rect.height / 2;
      const nextScale = Math.max(0.010, Math.min(0.90, treeView.scale * factor));
      const ratio = nextScale / treeView.scale;
      treeView.tx = px - (px - treeView.tx) * ratio;
      treeView.ty = py - (py - treeView.ty) * ratio;
      treeView.scale = nextScale;
      drawTreeCanvas();
    };
    if ($("btn-tree-zin")) $("btn-tree-zin").onclick = () => zoomAtCenter(1.3);
    if ($("btn-tree-zout")) $("btn-tree-zout").onclick = () => zoomAtCenter(1 / 1.3);
    if ($("btn-tree-fit")) $("btn-tree-fit").onclick = () => { closeVariantPicker(); fitTreeView(); };
    if ($("btn-tree-clear")) {
      $("btn-tree-clear").onclick = () => {
        closeVariantPicker();
        if (!getAllocatedSet().size) return;
        if (!window.confirm(tr("tree_confirm_clear"))) return;
        setPassiveNodes([]);
      };
    }
    if ($("tree-search")) {
      $("tree-search").oninput = (e) => {
        state.treeSearch = e.target.value || "";
        renderTreeSidebar();
        drawTreeCanvas();
      };
    }
    document.querySelectorAll("#tree-filter-bar .tree-fbtn").forEach((b) => {
      b.onclick = () => {
        state.treeFilter = b.dataset.tfilter || "all";
        document.querySelectorAll("#tree-filter-bar .tree-fbtn").forEach((x) => x.classList.toggle("active", x === b));
        renderTreeSidebar();
        drawTreeCanvas();
      };
    });
    if ($("tree-autopath")) {
      $("tree-autopath").checked = !!state.treeAutoPath;
      $("tree-autopath").onchange = (e) => {
        state.treeAutoPath = !!e.target.checked;
        updateHoverPath(treeView.hoverId ? treeView.nodeMap.get(treeView.hoverId) : null);
        drawTreeCanvas();
      };
    }
    if ($("tree-class")) {
      $("tree-class").onchange = async () => {
        closeVariantPicker();
        const cls = $("tree-class").value || "";
        treeView.lastSyncedCls = cls;
        treeView.lastSyncedAsc = "";
        await setPassiveNodes(getAllocatedIds(), cls, "");
        if (cls && !getAllocatedSet().size) {
          const hub = findActiveClassStart();
          if (hub) panToCoords(hub.x, hub.y, 0.08);
        }
      };
    }
    if ($("tree-ascendancy")) {
      $("tree-ascendancy").onchange = async () => {
        closeVariantPicker();
        const asc = $("tree-ascendancy").value || "";
        let cls = $("tree-class")?.value || state.analysis?.class_name || "";
        if (asc) {
          const meta = treeView.ascMetaMap.get(asc);
          if (meta?.class_name) cls = meta.class_name;
        }
        treeView.lastSyncedAsc = asc;
        treeView.lastSyncedCls = cls;
        await setPassiveNodes(getAllocatedIds(), cls, asc);
        if (asc) {
          fitCenterAscendancy();
        } else {
          fitTreeView();
        }
      };
    }
    window.addEventListener("resize", () => {
      if ($("view-passives")?.classList.contains("active")) {
        resizeTreeCanvas();
        drawTreeCanvas();
      }
      if ($("view-ai")?.classList.contains("active") && state.aiPassives?.length) {
        drawAiRouteMiniMap();
      }
    });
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
    updateTreeNavPill();
    renderOverview();
    renderManual();
    renderClientLog();
    renderOAuth();
    renderChat();
    renderTrade();
    renderCompare();
    renderLeagues();
    if ($("view-passives")?.classList.contains("active")) {
      renderPassives();
    }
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
      state.pcFloor = 0.8;
      state.pcSelected = null;
      renderCompare();
    } else if (type === "price_check_done") {
      if (data?.compare_seq && state.compare?.compare_seq && data.compare_seq !== state.compare.compare_seq) {
        return;
      }
      state.priceCheckLoading = false;
      state.priceCheck = data || null;
      state.pcFloor = Number(data?.floor || 0.8);
      state.pcSelected = Array.isArray(data?.filter_options)
        ? data.filter_options.filter((f) => f.enabled).map((f) => f.id)
        : null;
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
      const prevCls = state.analysis?.class_name || state.manual?.class_name || "";
      const prevAsc = state.analysis?.ascendancy || state.manual?.ascendancy || "";
      state.manual = data.manual;
      if (data.analysis) state.analysis = data.analysis;
      if (data.profiles) state.profiles = data.profiles;
      const nextCls = state.analysis?.class_name || state.manual?.class_name || "";
      const nextAsc = state.analysis?.ascendancy || state.manual?.ascendancy || "";
      if (prevCls !== nextCls || prevAsc !== nextAsc) {
        treeView.fitted = false;
        treeView.lastSyncedAsc = "";
        treeView.lastSyncedCls = "";
      }
      renderProfiles();
      renderBadge();
      renderManual();
      renderClientLog();
      renderOverview();
      if ($("view-passives")?.classList.contains("active")) renderPassives();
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
      if (Array.isArray(data?.ai_passives)) state.aiPassives = data.ai_passives;
      state.aiRouteFocusId = null;
      $("status-text").textContent = "";
      $("btn-analyze").disabled = false;
      renderChat();
      renderTreeAiRouteCard();
      switchView("ai");
    } else if (type === "chat_done") {
      state.aiThinking = false;
      state.aiStreamingText = "";
      state.aiRetryText = "";
      state.aiError = null;
      state.chat = data.full_chat || [];
      if (Array.isArray(data?.ai_passives)) state.aiPassives = data.ai_passives;
      $("status-text").textContent = "";
      renderChat();
      renderTreeAiRouteCard();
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
        const prevCls = state.analysis?.class_name || state.manual?.class_name || "";
        const prevAsc = state.analysis?.ascendancy || state.manual?.ascendancy || "";
        state.manual = res.manual;
        state.analysis = res.analysis;
        if (res.profiles) state.profiles = res.profiles;
        if (
          prevCls !== (state.analysis?.class_name || state.manual?.class_name || "")
          || prevAsc !== (state.analysis?.ascendancy || state.manual?.ascendancy || "")
        ) {
          treeView.fitted = false;
          treeView.lastSyncedAsc = "";
          treeView.lastSyncedCls = "";
        }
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
        state.aiPassives = Array.isArray(res.ai_passives) ? res.ai_passives : [];
        state.aiRouteFocusId = null;
        state.trade = res.trade || [];
        state.priceCheck = null;
        state.priceCheckLoading = false;
        state.selectedSlot = null;
        state.treeSummary = null;
        treeView.fitted = false;
        treeView.lastSyncedAsc = "";
        treeView.lastSyncedCls = "";
        closeVariantPicker();
        $("pob-code").value = res.pob_code || (res.active_profile_id === "default" ? state.settings?.last_pob_code || "" : "");
        renderAll();
        if ($("view-passives")?.classList.contains("active")) ensureTreeLoaded(true);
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
        state.aiPassives = [];
        state.aiRouteFocusId = null;
        state.trade = res.trade || [];
        state.priceCheck = null;
        state.priceCheckLoading = false;
        state.selectedSlot = null;
        state.treeSummary = null;
        treeView.fitted = false;
        treeView.lastSyncedAsc = "";
        treeView.lastSyncedCls = "";
        closeVariantPicker();
        $("pob-code").value = res.pob_code || (res.active_profile_id === "default" ? state.settings?.last_pob_code || "" : "");
        renderAll();
        if ($("view-passives")?.classList.contains("active")) ensureTreeLoaded(true);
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
        state.aiPassives = Array.isArray(res.ai_passives) ? res.ai_passives : [];
        state.aiRouteFocusId = null;
        state.trade = res.trade || [];
        state.priceCheck = null;
        state.priceCheckLoading = false;
        state.selectedSlot = null;
        state.treeSummary = null;
        treeView.fitted = false;
        treeView.lastSyncedAsc = "";
        treeView.lastSyncedCls = "";
        closeVariantPicker();
        $("pob-code").value = res.pob_code || (res.active_profile_id === "default" ? state.settings?.last_pob_code || "" : "");
        renderAll();
        if ($("view-passives")?.classList.contains("active")) ensureTreeLoaded(true);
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
        if (res.synced) {
          if (res.manual) state.manual = res.manual;
          if (res.analysis) state.analysis = res.analysis;
          if (res.profiles) state.profiles = res.profiles;
          treeView.fitted = false;
          treeView.lastSyncedAsc = "";
          treeView.lastSyncedCls = "";
          renderAll();
        } else {
          renderClientLog();
        }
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
      const prevCls = state.analysis?.class_name || state.manual?.class_name || "";
      const prevAsc = state.analysis?.ascendancy || state.manual?.ascendancy || "";
      const stats = {};
      MANUAL_STAT_KEYS.forEach((k) => {
        const inp = $(`m-${k}`);
        if (inp) stats[k] = inp.value;
      });
      const res = await api().update_manual_meta({
        name: $("m-name").value,
        class_name: $("m-class").value,
        ascendancy: $("m-ascendancy") ? $("m-ascendancy").value : "",
        level: Number($("m-level").value) || 1,
        stats,
      });
      if (res.ok) {
        state.manual = res.manual;
        state.analysis = res.analysis;
        if (res.profiles) state.profiles = res.profiles;
        if (
          prevCls !== (state.analysis?.class_name || state.manual?.class_name || "")
          || prevAsc !== (state.analysis?.ascendancy || state.manual?.ascendancy || "")
        ) {
          treeView.fitted = false;
          treeView.lastSyncedAsc = "";
          treeView.lastSyncedCls = "";
        }
        renderAll();
        toast(tr("saved"), "ok");
      }
    };

    // Screenshot paste / clipboard / file
    $("btn-shot-clip").onclick = async () => {
      $("btn-shot-clip").disabled = true;
      $("shot-status").textContent = tr("ai_thinking");
      try {
        const res = await api().import_screenshot_clipboard();
        if (res.ok) {
          const prevCls = state.analysis?.class_name || state.manual?.class_name || "";
          const prevAsc = state.analysis?.ascendancy || state.manual?.ascendancy || "";
          state.manual = res.manual;
          state.analysis = res.analysis;
          if (res.profiles) state.profiles = res.profiles;
          if (
            prevCls !== (state.analysis?.class_name || state.manual?.class_name || "")
            || prevAsc !== (state.analysis?.ascendancy || state.manual?.ascendancy || "")
          ) {
            treeView.fitted = false;
            treeView.lastSyncedAsc = "";
            treeView.lastSyncedCls = "";
          }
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
        state.treeSummary = null;
        treeView.fitted = false;
        treeView.lastSyncedAsc = "";
        treeView.lastSyncedCls = "";
        closeVariantPicker();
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
        state.treeSummary = null;
        treeView.fitted = false;
        treeView.lastSyncedAsc = "";
        treeView.lastSyncedCls = "";
        closeVariantPicker();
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
        state.aiPassives = [];
        state.aiRouteFocusId = null;
        state.aiError = null;
        state.aiStreamingText = "";
        renderChat();
        renderTreeAiRouteCard();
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
        state.pcFloor = 0.8;
        state.pcSelected = null;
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
    wireTreeControls();
    const s = await api().get_init_state();
    state.settings = s.settings;
    state.leagues = s.leagues || [];
    state.manual = s.manual;
    state.analysis = s.analysis;
    state.trade = s.trade || [];
    state.goals = s.goals || [];
    state.chat = s.chat || [];
    state.aiPassives = Array.isArray(s.ai_passives) ? s.ai_passives : [];
    state.aiRouteFocusId = null;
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
