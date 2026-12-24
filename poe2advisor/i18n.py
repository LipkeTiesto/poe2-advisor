"""UI strings (Ukrainian / English)."""
from __future__ import annotations

_T = {
    "app_title": ("PoE2 Порадник", "PoE2 Advisor"),
    "pob_placeholder": ("Встав сюди код білда з Path of Building 2 (Import/Export → Generate → Copy) або посилання pobb.in",
                        "Paste a Path of Building 2 build code (Import/Export → Generate → Copy) or a pobb.in link"),
    "paste": ("Вставити", "Paste"),
    "analyze": ("Оновити і проаналізувати", "Refresh & analyze"),
    "settings": ("Налаштування", "Settings"),
    "league": ("Ліга:", "League:"),
    "budget": ("Бюджет:", "Budget:"),
    "tab_overview": ("Огляд", "Overview"),
    "tab_ai": ("Поради AI", "AI advice"),
    "tab_trade": ("Трейд", "Trade"),
    "tab_compare": ("Порівняння (Ctrl+C)", "Compare (Ctrl+C)"),
    "status_ready": ("Готово. Встав код PoB2 і натисни «Оновити і проаналізувати».",
                     "Ready. Paste a PoB2 code and press “Refresh & analyze”."),
    "status_parsing": ("Розбираю білд…", "Parsing build…"),
    "status_ai": ("AI думає… (10–60 с)", "AI is thinking… (10–60 s)"),
    "status_trade": ("Шукаю на трейді…", "Searching trade…"),
    "status_done": ("Готово", "Done"),
    "err_no_code": ("Спочатку встав код білда з PoB2.", "Paste a PoB2 build code first."),
    "err": ("Помилка", "Error"),
    "char": ("Персонаж", "Character"),
    "issues": ("Проблеми (автоперевірка)", "Issues (auto-check)"),
    "no_issues": ("Критичних проблем не знайдено 👍", "No critical issues found 👍"),
    "gear": ("Шмот (від найслабшого)", "Gear (weakest first)"),
    "slot": ("Слот", "Slot"),
    "item": ("Предмет", "Item"),
    "score": ("Оцінка", "Score"),
    "key_stats": ("Ключові стати", "Key stats"),
    "skills": ("Скіли", "Skills"),
    "tree": ("Пасивки", "Passives"),
    "nearby": ("Поруч (не взяті)", "Nearby (unallocated)"),
    "ai_none": ("Натисни «Оновити і проаналізувати», щоб отримати поради.\nAPI-ключ задається в Налаштуваннях.",
                "Press “Refresh & analyze” to get advice.\nSet your API key in Settings."),
    "ai_no_key": ("API-ключ не задано — поради AI пропущено. Відкрий Налаштування.",
                  "No API key — AI advice skipped. Open Settings."),
    "chat_placeholder": ("Постав додаткове питання про білд… (Enter — надіслати)",
                         "Ask a follow-up question about your build… (Enter to send)"),
    "send": ("Надіслати", "Send"),
    "trade_what": ("Що шукаємо", "Looking for"),
    "trade_found": ("Знайдено", "Found"),
    "trade_price": ("Ціна (від–медіана)", "Price (min–median)"),
    "trade_open": ("Відкрити", "Open"),
    "trade_source": ("Джерело", "Source"),
    "trade_hint": ("Пошуки для найслабших слотів з урахуванням рівня і бюджету. Ціни — приблизні (10 найдешевших лотів).",
                   "Searches for weakest slots within your level & budget. Prices are rough (10 cheapest listings)."),
    "compare_hint": ("У грі наведи на предмет і натисни Ctrl+C — тут з'явиться порівняння з тим, що вдягнуто.",
                     "In game, hover an item and press Ctrl+C — the comparison with your equipped item appears here."),
    "compare_new": ("Новий предмет", "New item"),
    "compare_cur": ("Вдягнуто", "Equipped"),
    "compare_stat": ("Стат", "Stat"),
    "compare_diff": ("Різниця", "Diff"),
    "compare_clip": ("Порівняти з буфера", "Compare from clipboard"),
    "compare_not_item": ("У буфері обміну зараз не предмет із PoE2.",
                         "Clipboard does not contain a PoE2 item."),
    "ask_ai": ("Спитати AI", "Ask AI"),
    "quickstart_html": (
        """<h2 style='color:#ffd38a'>Швидкий старт</h2>
<p><b>Path of Building 2 (PoB2)</b> — безкоштовна програма для білдів PoE2.
Вона сама підтягує твого персонажа через офіційний вхід Path of Exile і точно рахує DPS, життя, резисти й пасивки.</p>
<p>Завантажити: <a style='color:#ffd38a' href='https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/releases/latest'>github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/releases/latest</a></p>
<ol>
<li>Відкрий PoB2 → вкладка <b>Import/Export Build</b> → <b>Authorize with Path of Exile</b> → вибери свого персонажа PoE2 → натисни <b>Import Passive Tree</b> та <b>Import Items and Skills</b> → <b>Generate</b> → <b>Copy</b>.</li>
<li>Встав скопійований код у поле вгорі та натисни <b>Оновити і проаналізувати</b>.</li>
<li>Для порад AI відкрий <b>⚙ Налаштування</b> і встав безкоштовний ключ Gemini з <a style='color:#ffd38a' href='https://aistudio.google.com/apikey'>aistudio.google.com/apikey</a> (або вибери OpenAI / Claude / локальний Ollama).</li>
<li>У грі наведи на будь-який предмет і натисни <b>Ctrl+C</b> — апка покаже порівняння з вдягнутим.</li>
</ol>""",
        """<h2 style='color:#ffd38a'>Quick Start</h2>
<p><b>Path of Building 2 (PoB2)</b> is a free build planner for PoE2.
It imports your character via the official Path of Exile sign-in and computes exact DPS, life, resistances, and passives.</p>
<p>Download: <a style='color:#ffd38a' href='https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/releases/latest'>github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/releases/latest</a></p>
<ol>
<li>Open PoB2 → <b>Import/Export Build</b> → <b>Authorize with Path of Exile</b> → select your PoE2 character → click <b>Import Passive Tree</b> and <b>Import Items and Skills</b> → <b>Generate</b> → <b>Copy</b>.</li>
<li>Paste the copied code into the box above and press <b>Refresh &amp; analyze</b>.</li>
<li>For AI advice, open <b>⚙ Settings</b> and enter a free Gemini API key from <a style='color:#ffd38a' href='https://aistudio.google.com/apikey'>aistudio.google.com/apikey</a> (or choose OpenAI / Claude / local Ollama).</li>
<li>In game, hover any item and press <b>Ctrl+C</b> to see how it compares to your equipped slot.</li>
</ol>"""
    ),
    "verdict_up": ("⬆ Схоже на апгрейд", "⬆ Looks like an upgrade"),
    "verdict_side": ("↔ Приблизно те саме", "↔ Roughly the same"),
    "verdict_down": ("⬇ Гірше за поточний", "⬇ Worse than current"),
    "verdict_noslot": ("Цей тип предмета не порівнюється з шмотом", "This item type is not compared with gear"),
    "verdict_nobuild": ("Спершу завантаж білд", "Load a build first"),
    "verdict_blocked": ("⛔ Слот заблоковано ({reason})", "⛔ Slot blocked ({reason})"),
    "s_language": ("Мова інтерфейсу", "Interface language"),
    "s_provider": ("AI-провайдер", "AI provider"),
    "s_key": ("API-ключ", "API key"),
    "s_model": ("Модель", "Model"),
    "s_models_refresh": ("Оновити список", "Refresh list"),
    "s_ollama": ("Адреса Ollama", "Ollama URL"),
    "s_clipboard": ("Стежити за Ctrl+C у грі", "Watch Ctrl+C in game"),
    "s_key_help": ("Ключ Gemini: aistudio.google.com/apikey (є безкоштовний ліміт). Ключ зберігається лише на цьому ПК.",
                   "Gemini key: aistudio.google.com/apikey (has a free tier). The key is stored only on this PC."),
    "s_test": ("Перевірити", "Test"),
    "s_test_ok": ("Працює ✔", "Works ✔"),
    "restart_lang": ("Мову буде змінено після перезапуску.", "Language changes after restart."),
    "life": ("Життя", "Life"),
    "es": ("Енергетичний щит", "Energy Shield"),
    "dps": ("DPS", "DPS"),
    "res": ("Резисти", "Resistances"),
    "spirit": ("Дух", "Spirit"),
    "ehp": ("EHP", "EHP"),
    "issue_res_uncapped": ("{res}: {value:g}% (до капу 75% бракує {missing:g}%)", "{res}: {value:g}% (missing {missing:g}% to 75% cap)"),
    "issue_chaos_negative": ("Хаос-резист від'ємний ({value:g}%)", "Chaos resistance is negative ({value:g}%)"),
    "issue_low_pool": ("Мало Life+ES: {pool:g} (орієнтир для рівня ~{expected:g})", "Low Life+ES: {pool:g} (rough target ~{expected:g})"),
    "issue_spirit_free": ("{value:g} вільного Духу — можна ще одну ауру/баф", "{value:g} free Spirit — room for another aura/buff"),
    "issue_mana_cost": ("Висока вартість мани скіла ({cost:g})", "High skill mana cost ({cost:g})"),
    "issue_low_accuracy": ("Низький шанс влучання: {value:g}%", "Low hit chance: {value:g}%"),
    "issue_attr_missing": ("Бракує атрибута {attr}: {have:g} з {need:g}", "Missing {attr}: {have:g} of {need:g}"),
    "issue_no_supports": ("{skill} без сапортів", "{skill} has no supports"),
    "issue_empty_slot": ("Порожній слот: {slot}", "Empty slot: {slot}"),
    "issue_low_rarity": ("{slot} — лише {rarity} предмет", "{slot} is only a {rarity} item"),
}

_lang = "uk"


def set_lang(lang: str):
    global _lang
    _lang = lang if lang in ("uk", "en") else "uk"


def lang() -> str:
    return _lang


def t(key: str, **kw) -> str:
    pair = _T.get(key)
    if not pair:
        return key
    s = pair[0] if _lang == "uk" else pair[1]
    if kw:
        try:
            return s.format(**kw)
        except Exception:
            return s
    return s
