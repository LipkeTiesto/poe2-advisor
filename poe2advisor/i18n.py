"""UI strings (Ukrainian / English)."""
from __future__ import annotations

import logging

log = logging.getLogger(__name__)

# The web UI keeps the same names in app.js (I18N.uk.slots)
SLOTS_UK = {
    "Weapon 1": "Зброя 1", "Weapon 2": "Зброя 2",
    "Weapon 1 Swap": "Зброя 1 (Набір II)", "Weapon 2 Swap": "Зброя 2 (Набір II)",
    "Helmet": "Шолом", "Body Armour": "Обладунок", "Gloves": "Рукавиці",
    "Boots": "Черевики", "Amulet": "Амулет", "Ring 1": "Перстень 1", "Ring 2": "Перстень 2", "Belt": "Пояс",
}

_T = {
    "err_no_code": ("Спочатку встав код білда з PoB2.", "Paste a PoB2 build code first."),
    "ai_no_key": ("API-ключ не задано — поради AI пропущено. Відкрий Налаштування.",
                  "No API key — AI advice skipped. Open Settings."),
    "ai_busy": ("AI ще обробляє попередній запит. Зачекай завершення.",
                "AI is still processing the previous request. Please wait."),
    "compare_not_item": ("У буфері обміну зараз не предмет із PoE2.",
                         "Clipboard does not contain a PoE2 item."),
    "price_line": ("Ціна: {text}", "Price: {text}"),
    "verdict_up": ("Схоже на апгрейд", "Looks like an upgrade"),
    "verdict_up_unmet": ("Апгрейд (вимоги не виконано)", "Upgrade (requirements not met)"),
    "verdict_side": ("Приблизно те саме", "Roughly the same"),
    "verdict_down": ("Гірше за поточний", "Worse than current"),
    "verdict_noslot": ("Цей тип предмета не порівнюється з шмотом", "This item type is not compared with gear"),
    "verdict_nobuild": ("Спершу завантаж білд", "Load a build first"),
    "verdict_blocked": ("Слот заблоковано ({reason})", "Slot blocked ({reason})"),
    "verdict_check_unique": ("Унік з особливими механіками — перевір через AI", "Unique mechanics — verify with AI"),
    "verdict_mismatch": ("Інший тип зброї ({new_cls} ≠ {cur_cls})", "Different weapon class ({new_cls} ≠ {cur_cls})"),
    "verdict_unid": ("Неідентифікований предмет", "Unidentified item"),
    "issue_res_uncapped": ("{res}: {value:g}% (до капу {cap:g}% бракує {missing:g}%)", "{res}: {value:g}% (missing {missing:g}% to {cap:g}% cap)"),
    "issue_chaos_negative": ("Хаос-резист від'ємний ({value:g}%)", "Chaos resistance is negative ({value:g}%)"),
    "issue_low_pool": ("Мало Life+ES: {pool:g} (орієнтир для рівня ~{expected:g})", "Low Life+ES: {pool:g} (rough target ~{expected:g})"),
    "issue_spirit_free": ("{value:g} вільного Духу — можна ще одну ауру/баф", "{value:g} free Spirit — room for another aura/buff"),
    "issue_mana_cost": ("Висока вартість мани скіла ({cost:g})", "High skill mana cost ({cost:g})"),
    "issue_low_accuracy": ("Низький шанс влучання: {value:g}%", "Low hit chance: {value:g}%"),
    "issue_attr_missing": ("Бракує атрибута {attr}: {have:g} з {need:g}", "Missing {attr}: {have:g} of {need:g}"),
    "issue_no_supports": ("{skill} без сапортів", "{skill} has no supports"),
    "issue_few_supports": ("{skill}: лише {have} сапортів (ціль {target}+ через {orb})", "{skill}: only {have} supports (aim for {target}+ via {orb})"),
    "issue_empty_sockets": ("Порожні сокети під руни ({count}): {slot}", "{slot}: {count} empty rune socket(s)"),
    "issue_empty_slot": ("Порожній слот: {slot}", "Empty slot: {slot}"),
    "issue_low_rarity": ("{slot} — лише {rarity} предмет", "{slot} is only a {rarity} item"),
    "backup_invalid": ("Некоректний файл резервної копії.", "Invalid backup file."),
    "backup_empty": ("У файлі резервної копії немає профілів.", "No profiles found in backup file."),
    "backup_write_err": ("Не вдалося зберегти резервну копію: {err}", "Failed to save backup: {err}"),
    "logs_open_err": ("Не вдалося відкрити папку логів: {err}", "Failed to open logs folder: {err}"),
}

_lang = "uk"


def set_lang(lang: str):
    global _lang
    _lang = lang if lang in ("uk", "en") else "uk"


def lang() -> str:
    return _lang


def slot(name: str) -> str:
    return SLOTS_UK.get(name, name) if _lang == "uk" else name


def t(key: str, **kw) -> str:
    pair = _T.get(key)
    if not pair:
        return key
    s = pair[0] if _lang == "uk" else pair[1]
    if kw:
        try:
            return s.format(**kw)
        except Exception as exc:
            log.debug("i18n format error for key %r: %s", key, exc)
            return s
    return s
