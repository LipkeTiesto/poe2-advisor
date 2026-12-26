"""Universal bilingual (uk/en) explainer for PoE2 gems, currency, augments, gear, and endgame items."""
from __future__ import annotations

import re

from . import i18n
from .items import (
    ALL_WEAPON_CLASSES,
    AUGMENT_CLASSES,
    GEM_CLASSES,
    ITEM_CLASS_MAP,
    STAT_LABELS,
    UNCUT_GEM_CLASSES,
    Item,
    extract_stats,
    infer_item_class,
    unmodelled_mods,
    weapon_family,
)

_BADGE_COLORS = {
    "uncut_gem": "#4db6ac",
    "skill_gem": "#4db6ac",
    "support_gem": "#4db6ac",
    "augment": "#b8a77f",
    "omen": "#b8a77f",
    "currency": "#b8a77f",
    "jewel": "#8f93f0",
    "waystone": "#aaaaaa",
    "tablet": "#aaaaaa",
    "trial": "#b8a77f",
    "fragment": "#b8a77f",
    "flask": "#aaaaaa",
    "charm": "#aaaaaa",
    "weapon": "#aaaaaa",
    "gear": "#aaaaaa",
    "other": "#aaaaaa",
}

_BADGES = {
    "uncut_gem": ("Необроблений гем", "Uncut Gem"),
    "skill_gem": ("Гем вміння", "Skill Gem"),
    "support_gem": ("Гем підтримки", "Support Gem"),
    "augment": ("Аугмент / Руна", "Augment / Rune"),
    "omen": ("Омен (Ритуал)", "Omen (Ritual)"),
    "currency": ("Валюта / Крафт", "Currency / Craft"),
    "jewel": ("Самоцвіт (Jewel)", "Jewel"),
    "waystone": ("Waystone (Карта)", "Waystone (Map)"),
    "tablet": ("Табличка Атласу", "Atlas Tablet"),
    "trial": ("Випробування", "Trial Key / Relic"),
    "fragment": ("Фрагмент / Бос", "Fragment / Boss"),
    "flask": ("Флакон", "Flask"),
    "charm": ("Шарм (Charm)", "Charm"),
    "weapon": ("Зброя", "Weapon"),
    "gear": ("Екіпіровка", "Gear"),
    "other": ("Предмет", "Item"),
}

# Canonical substring -> (uk description, en description, use_hint_tag)
_CURRENCY_DB: list[tuple[tuple[str, ...], str, str, str]] = [
    (("orb of transmutation",),
     "Покращує Normal (білий) предмет до Magic (синього) з 1–2 модами.",
     "Upgrades a Normal (white) item to Magic (blue) with 1–2 mods.",
     "craft_base"),
    (("orb of augmentation",),
     "Додає 1 випадковий мод до Magic (синього) предмета, якщо є вільний слот.",
     "Adds 1 random mod to a Magic (blue) item with an open affix.",
     "craft_magic"),
    (("regal orb",),
     "Покращує Magic (синій) предмет до Rare (жовтого) і додає 1 мод.",
     "Upgrades a Magic (blue) item to Rare (yellow) and adds 1 mod.",
     "craft_magic"),
    (("orb of alchemy",),
     "Перетворює Normal (білий) предмет одразу на Rare (жовтий) з 4 модами.",
     "Upgrades a Normal (white) item directly to Rare (yellow) with 4 mods.",
     "craft_base"),
    (("exalted orb",),
     "Додає 1 випадковий мод до Rare предмета — також основна валюта для торгівлі.",
     "Adds 1 random mod to a Rare item — also a core trade currency.",
     "exalt"),
    (("chaos orb",),
     "Замінює 1 випадковий мод на Rare предметі іншим модом.",
     "Removes 1 random mod on a Rare item and replaces it with a new one.",
     "chaos"),
    (("orb of annulment",),
     "Видаляє 1 випадковий мод з Magic або Rare предмета.",
     "Removes 1 random mod from a Magic or Rare item.",
     "valuable"),
    (("divine orb",),
     "Перекручує числові значення модів (роли) на предметі. Дуже дорога валюта!",
     "Rerolls numeric values of existing mods on an item. Very valuable currency!",
     "divine"),
    (("mirror of kalandra",),
     "Створює дзеркальну копію предмета. Найдорожча валюта в усій грі!",
     "Creates a mirrored copy of an item. The rarest currency in PoE2!",
     "mirror"),
    (("vaal orb",),
     "Незворотно коруптит предмет (може дати +1 рівень/слот, змінити моди або зіпсувати).",
     "Unpredictably corrupts an item (can add power, socket, +1 level, or brick it).",
     "vaal"),
    (("orb of chance",),
     "Перетворює Normal предмет на випадковий Unique того ж базового типу (або знищує його).",
     "Turns a Normal item into a Unique of the same base type (or destroys it).",
     "chance"),
    (("fracturing orb",),
     "Фіксує (fracture) 1 випадковий мод на Rare предметі з 4+ модами назавжди. Дорога валюта!",
     "Permanently locks (fractures) 1 random mod on a 4+ mod Rare. Very valuable!",
     "valuable"),
    (("artificer's shard",),
     "Збери 10 уламків, щоб отримати Artificer's Orb (відкриває сокет для руни).",
     "Combine 10 shards into an Artificer's Orb (adds an augment socket).",
     "shard"),
    (("artificer's orb",),
     "Відкриває сокет для руни / Soul Core на зброї або броні.",
     "Adds a Rune / Soul Core augment socket to a weapon or armour piece.",
     "socket_item"),
    (("perfect jeweller's orb",),
     "Збільшує кількість сокетів підтримки на гемі вміння до максимуму (5 сапортів). Дуже цінний!",
     "Expands a skill gem to the maximum 5 support sockets. Very valuable!",
     "jeweller_hi"),
    (("greater jeweller's orb",),
     "Збільшує кількість сокетів підтримки на гемі вміння до 4.",
     "Expands a skill gem to 4 support sockets.",
     "jeweller_hi"),
    (("lesser jeweller's orb",),
     "Збільшує кількість сокетів підтримки на гемі вміння до 3.",
     "Expands a skill gem to 3 support sockets.",
     "jeweller_lo"),
    (("jeweller's orb",),
     "Додає сокети підтримки на гем вміння для додаткових сапортів.",
     "Adds support sockets to a skill gem so you can link more supports.",
     "jeweller_lo"),
    (("gemcutter's prism",),
     "Підвищує якість (Quality) гему вміння (до 20%).",
     "Increases the Quality of a skill gem (up to 20%).",
     "gcp"),
    (("blacksmith's whetstone",),
     "Підвищує якість (Quality) зброї — прямо збільшує її базову шкоду.",
     "Increases a weapon's Quality — directly boosts its physical damage.",
     "whetstone"),
    (("armourer's scrap",),
     "Підвищує якість (Quality) броні — збільшує Armour / Evasion / ES.",
     "Increases armour Quality — boosts its Armour / Evasion / ES.",
     "scrap"),
    (("arcanist's etcher",),
     "Підвищує якість (Quality) палиць (Wand / Staff / Sceptre).",
     "Increases Quality of caster weapons (Wand / Staff / Sceptre).",
     "etcher"),
    (("glassblower's bauble",),
     "Підвищує якість (Quality) флакона Life або Mana.",
     "Increases Quality of a Life or Mana Flask.",
     "bauble"),
    (("scroll of wisdom",),
     "Ідентифікує нерозпізнаний предмет, показуючи його справжні моди.",
     "Identifies an unidentified item to reveal its modifiers.",
     "wisdom"),
    (("essence of",),
     "Крафтить предмет із гарантованим модом певного типу (залежно від класу предмета).",
     "Crafts an item with a guaranteed modifier type based on the item class.",
     "craft_weak"),
    (("catalyst",),
     "Підвищує якість кільця або амулета під конкретну групу модів (Life, Res, Attributes тощо).",
     "Improves Ring or Amulet quality to scale a specific group of mods.",
     "jewellery"),
    (("distilled ", "liquid "),
     "Валюта Delirium: застосовується до амулетів (анойнт пасивки) або карт для додаткової нагороди.",
     "Delirium currency: anoints a notable passive onto an Amulet or layers Waystones.",
     "delirium"),
    (("rib", "collarbone", "cranium", "vertebrae"),
     "Abyssal кістка для Desecration-крафту: додає спеціальний мод на Rare предмети.",
     "Abyssal crafting bone used for Desecration mods on Rare items.",
     "craft_weak"),
    (("splinter", "shard"),
     "Збирається у стек, щоб створити ключ до боса або повноцінну сферу.",
     "Collect enough pieces to combine into a boss key or full currency orb.",
     "shard"),
]

_WAYSTONE_HAZARDS: list[tuple[str, str, str, str]] = [
    (r"elemental penetration|penetrate\s+\d+%?\s+elemental resistances?", "all",
     "Увага: модифікатор пробиття резистів (Elemental Penetration) — дуже небезпечно!",
     "Danger: monsters penetrate Elemental Resistances on this Waystone!"),
    (r"reduced maximum player resistances", "all",
     "Увага: знижує твій максимальний кап резистів — високий ризик ваншоту.",
     "Danger: lowers your maximum resistance caps — high one-shot risk."),
    (r"cannot leech", "attack",
     "Увага: вимикає Leech — небезпечно, якщо виживання залежить від вампіризму.",
     "Warning: disables Leech — dangerous if your sustain relies on leech."),
    (r"extra chaos damage", "neg_chaos",
     "Увага: додаткова Chaos шкода при твоєму від'ємному Chaos Res!",
     "Warning: extra Chaos damage while your Chaos Resistance is negative!"),
    (r"less recovery rate of energy shield", "es",
     "Увага: ріже відновлення Energy Shield (ти ES-білд).",
     "Warning: lowers Energy Shield recovery rate on your ES-based build."),
    (r"less recovery rate of life", "life",
     "Увага: знижує відновлення Life на цій карті.",
     "Warning: lowers Life recovery rate on this Waystone."),
]


def _t(lang: str, uk: str, en: str) -> str:
    return uk if lang == "uk" else en


def _parse_level_from_item(item: Item) -> int:
    for src in (
        item.properties.get("Level"),
        item.properties.get("Gem Level"),
        item.properties.get("Tier"),
        item.properties.get("Waystone Tier"),
    ):
        if src:
            m = re.search(r"\d+", str(src))
            if m:
                return int(m.group())
    for txt in (item.name, item.base):
        m = re.search(r"\((?:level|tier)\s*(\d+)\)", txt or "", re.I)
        if m:
            return int(m.group(1))
    return item.item_level or 0


def _first_clean_desc(item: Item) -> str:
    for line in item.description:
        s = line.strip()
        if s and not s.lower().startswith(("right click", "left click", "ctrl+click", "shift click")):
            return s[:160]
    return ""


def _build_main_skill_name(analysis) -> str:
    if not analysis or not analysis.build:
        return ""
    ms = analysis.build.main_skill
    if ms and ms.active:
        return ms.active[0].name
    for g in analysis.build.skills:
        if g.enabled and g.active:
            return g.active[0].name
    return ""


def _weakest_slot_name(analysis) -> str:
    if not analysis or not analysis.slots:
        return ""
    return analysis.slots[0].slot


def _weapon1_info(analysis) -> tuple[object | None, str]:
    if not analysis or not analysis.build:
        return None, ""
    w1 = analysis.build.items.get("Weapon 1")
    if not w1:
        return None, ""
    return w1, w1.item_class or infer_item_class(w1)


def _format_res_deficits(analysis) -> list[str]:
    if not analysis:
        return []
    out = []
    for k, label in (
        ("fire_res", "Fire"),
        ("cold_res", "Cold"),
        ("lightning_res", "Lightning"),
        ("chaos_res", "Chaos"),
    ):
        miss = analysis.deficits.get(k, 0)
        if miss > 0 and (k != "chaos_res" or not analysis.ci):
            out.append(f"{label} (-{miss:g}%)")
    return out


def classify_item(item: Item) -> str:
    """Classify any PoE2 item into a semantic category before checking rarity."""
    cls = item.item_class or infer_item_class(item)
    cls_l = cls.lower()
    name_l = (item.name or "").lower()
    base_l = (item.base or "").lower()
    combined = f"{name_l} {base_l}"

    if cls in UNCUT_GEM_CLASSES or name_l.startswith("uncut ") or base_l.startswith("uncut "):
        return "uncut_gem"
    if cls == "Support Gems" or ("support" in cls_l and "gem" in cls_l):
        return "support_gem"
    if cls in GEM_CLASSES or item.rarity == "Gem":
        return "skill_gem"
    if cls in AUGMENT_CLASSES or any(kw in combined for kw in ("rune of ", "soul core", "idol of ")) or base_l.endswith(" rune"):
        if cls not in ALL_WEAPON_CLASSES:
            return "augment"
    if cls_l in ("omen", "omens") or name_l.startswith("omen of ") or base_l.startswith("omen of "):
        return "omen"
    if cls in ("Waystones", "Maps") or "waystone" in cls_l or "waystone" in base_l:
        return "waystone"
    if cls in ("Tablet", "Tablets") or "tablet" in cls_l or "tablet" in base_l:
        return "tablet"
    if any(kw in combined for kw in ("djinn barya", "inscribed ultimatum")) or cls_l in ("relics", "relic", "trial coins"):
        return "trial"
    if cls in ("Map Fragments", "Expedition Logbooks", "Logbooks") or "logbook" in base_l:
        return "fragment"
    if cls == "Jewels" or "jewel" in cls_l:
        return "jewel"
    if cls in ("Life Flasks", "Mana Flasks", "Flasks") or "flask" in cls_l:
        return "flask"
    if cls == "Charms" or "charm" in cls_l:
        return "charm"
    if cls in ("Stackable Currency", "Currency") or item.rarity == "Currency":
        return "currency"
    if cls in ALL_WEAPON_CLASSES:
        return "weapon"
    if cls in ITEM_CLASS_MAP:
        return "gear"
    if any(kw in base_l for kw in ("talisman of ",)):
        return "augment"
    return "other"


def _explain_uncut_gem(item: Item, analysis, lang: str) -> tuple[str, str, list[str]]:
    lvl = _parse_level_from_item(item)
    combined = f"{item.item_class} {item.name} {item.base}".lower()
    tips: list[str] = []
    if "support" in combined:
        what = _t(
            lang,
            "Заготовка для вирізання будь-якого Support-гему (підсилення активного вміння).",
            "Blank gem used to engrave a Support Gem that modifies an active skill.",
        )
        if analysis and analysis.build.skills:
            no_sup = [g.active[0].name for g in analysis.build.skills if g.enabled and g.active and not g.supports]
            main = _build_main_skill_name(analysis)
            if no_sup:
                where = _t(
                    lang,
                    f"ПКМ у грі → виріж сапорт для скіла без підтримки: {', '.join(no_sup[:3])}.",
                    f"Right-click in game → engrave a support for unlinked skill(s): {', '.join(no_sup[:3])}.",
                )
            elif main:
                where = _t(
                    lang,
                    f"ПКМ у грі → підбери сильніший сапорт для основного скіла ({main}) або залиш на трейд/альта.",
                    f"Right-click in game → cut a stronger support for your main skill ({main}), or stash/sell.",
                )
            else:
                where = _t(lang, "ПКМ у грі → виріж потрібний Support-гем.", "Right-click in game → engrave a Support Gem.")
        else:
            where = _t(lang, "ПКМ у грі → виріж потрібний Support-гем для своїх активних скілів.", "Right-click in game → engrave a Support Gem for your active skills.")
        return what, where, tips

    if "spirit" in combined:
        what = _t(
            lang,
            f"Заготовка для вирізання Spirit/Persistent-гему (аури, бафи, Herald){f' рівня {lvl}' if lvl else ''}.",
            f"Blank gem used to engrave or upgrade a persistent Spirit buff/aura{f' (Level {lvl})' if lvl else ''}.",
        )
        if analysis:
            free_sp = analysis.build.stat("SpiritUnreserved")
            if free_sp >= 30:
                where = _t(
                    lang,
                    f"У тебе вільно {free_sp:g} Spirit — ПКМ і постав ауру/Herald/баф прямо зараз!",
                    f"You have {free_sp:g} free Spirit — right-click to cut an aura/Herald/buff right now!",
                )
            else:
                upgradable = [
                    f"{g.active[0].name} (Lv {g.active[0].level}→{lvl})"
                    for g in analysis.build.skills
                    if lvl and g.enabled and g.active and g.active[0].level < lvl and g.active[0].level > 0
                ]
                if upgradable:
                    where = _t(
                        lang,
                        f"Вільного Spirit мало ({free_sp:g}). Можна апнути вже наявний скіл: {', '.join(upgradable[:3])}, або продати.",
                        f"Low free Spirit ({free_sp:g}). Upgrade an existing gem ({', '.join(upgradable[:3])}) or sell it.",
                    )
                else:
                    where = _t(
                        lang,
                        f"Вільного Spirit мало ({free_sp:g}) — збережи до появи Spirit на речах або продай на Currency Exchange.",
                        f"Low free Spirit ({free_sp:g}) — save until you gain more Spirit on gear, or sell on Currency Exchange.",
                    )
        else:
            where = _t(lang, "ПКМ у грі → виріж ауру/баф, якщо є вільний Spirit.", "Right-click in game → engrave an aura/buff if you have free Spirit.")
        return what, where, tips

    # Uncut Skill Gem
    what = _t(
        lang,
        f"Заготовка для створення нового або покращення наявного активного скіла{f' до Lv {lvl}' if lvl else ''}.",
        f"Blank gem to engrave a new active skill or upgrade an existing one{f' to Lv {lvl}' if lvl else ''}.",
    )
    if analysis and analysis.build.skills and lvl:
        upgradable = []
        for g in analysis.build.skills:
            if not g.enabled:
                continue
            for gem in g.active:
                if 0 < gem.level < lvl:
                    upgradable.append(f"{gem.name} (Lv {gem.level} → {lvl})")
        if upgradable:
            where = _t(
                lang,
                f"ПКМ у грі: можна прямо зараз підняти рівень: {', '.join(upgradable[:4])}, або вирізати новий скіл.",
                f"Right-click in game: upgrade right now: {', '.join(upgradable[:4])}, or cut a new skill.",
            )
        else:
            where = _t(
                lang,
                f"Усі активні скіли вже Lv ≥ {lvl}. Залиш на новий скіл/альта або продай на Currency Exchange.",
                f"Your active skills are already Lv ≥ {lvl}. Save for an alt/new skill or sell on Currency Exchange.",
            )
    else:
        where = _t(
            lang,
            "ПКМ у грі → обери потрібний активний скіл або підвищ рівень поточного.",
            "Right-click in game → cut a new active skill or level up an existing one.",
        )
    return what, where, tips


def _explain_skill_gem(item: Item, analysis, lang: str) -> tuple[str, str, list[str]]:
    gname = item.base or item.name
    lvl = _parse_level_from_item(item)
    tags = ", ".join(item.tags[:6])
    desc = _first_clean_desc(item)
    parts = []
    if lvl:
        parts.append(f"Lv {lvl}")
    if tags:
        parts.append(tags)
    res_val = item.properties.get("Reservation") or item.properties.get("Spirit")
    if res_val:
        parts.append(f"Spirit: {res_val}")
    meta = f" ({' · '.join(parts)})" if parts else ""
    what = _t(
        lang,
        f"Активний скіл {gname}{meta}.{f' {desc}' if desc else ''}",
        f"Active skill {gname}{meta}.{f' {desc}' if desc else ''}",
    )
    tips: list[str] = []
    if not analysis:
        where = _t(
            lang,
            "Імпортуй персонажа, щоб перевірити сумісність. У грі відкрий Skills (G) і встав у слот.",
            "Import a character to check fit. In game, open Skills (G) to equip it.",
        )
        return what, where, tips

    # Check if already equipped
    for g in analysis.build.skills:
        for gem in g.active:
            if gem.name.lower() == gname.lower():
                if lvl and gem.level and lvl > gem.level:
                    return what, _t(
                        lang,
                        f"Прямий апгрейд! У тебе зараз {gname} Lv {gem.level} — заміни на Lv {lvl} у панелі Skills (G).",
                        f"Direct upgrade! You have {gname} Lv {gem.level} — swap in Lv {lvl} in Skills (G).",
                    ), tips
                return what, _t(
                    lang,
                    f"Вже є в білді ({gname} Lv {gem.level}). Можна залишити як копію під Vaal Orb або продати.",
                    f"Already equipped ({gname} Lv {gem.level}). Keep as a Vaal Orb candidate or sell.",
                ), tips

    # Check weapon requirement mismatch
    req_w = str(item.requirements.get("weapon") or "")
    w1, w1_cls = _weapon1_info(analysis)
    if req_w and w1_cls:
        req_l = req_w.lower()
        w1_fam = weapon_family(w1_cls)
        if w1_fam and all(tok not in req_l for tok in (w1_fam[:-1] if w1_fam.endswith("s") else w1_fam, "martial", "any", "melee")):
            tips.append(_t(
                lang,
                f"Потребує «{req_w}», а в тебе екіпіровано {w1_cls}.",
                f"Requires '{req_w}', but you have {w1_cls} equipped.",
            ))

    # Persistent/Spirit check
    is_spirit = any(t.lower() in ("persistent", "aura", "buff", "herald") for t in item.tags) or bool(res_val)
    if is_spirit:
        free_sp = analysis.build.stat("SpiritUnreserved")
        need_sp = 0
        if res_val:
            m = re.search(r"\d+", str(res_val))
            need_sp = int(m.group()) if m else 0
        if free_sp >= max(30, need_sp):
            where = _t(
                lang,
                f"Вільно {free_sp:g} Spirit — можна увімкнути в панелі Skills (G) прямо зараз!",
                f"You have {free_sp:g} free Spirit — you can enable this in Skills (G) right now!",
            )
        else:
            where = _t(
                lang,
                f"Spirit-баф: зараз вільно лише {free_sp:g} Spirit. Треба більше Spirit або вимкнути іншу ауру.",
                f"Persistent Spirit skill: only {free_sp:g} Spirit free. Free up or add Spirit to run it.",
            )
        return what, where, tips

    where = _t(
        lang,
        "Можеш протестувати у вільному слоті панелі Skills (G), якщо пасує під твій білд, або продати/відкласти на альта.",
        "Socket into an open slot in Skills (G) if it fits your build, or save for an alt / sell.",
    )
    return what, where, tips


def _explain_support_gem(item: Item, analysis, lang: str) -> tuple[str, str, list[str]]:
    gname = item.base or item.name
    tags = ", ".join(item.tags[:6])
    cost_mult = item.properties.get("Cost Multiplier")
    desc = _first_clean_desc(item) or (item.explicits[0] if item.explicits else "")
    extra = []
    if tags:
        extra.append(tags)
    if cost_mult:
        extra.append(f"Cost: {cost_mult}")
    meta = f" ({' · '.join(extra)})" if extra else ""
    what = _t(
        lang,
        f"Support-гем {gname}{meta} — вставляється в сокет активного скіла.{f' {desc}' if desc else ''}",
        f"Support Gem {gname}{meta} — links into an active skill's socket.{f' {desc}' if desc else ''}",
    )
    tips: list[str] = []
    if not analysis or not analysis.build.skills:
        return what, _t(
            lang,
            "Відкрий Skills (G) і встав у вільний сапорт-сокет підходящого активного скіла.",
            "Open Skills (G) and socket it into a matching active skill.",
        ), tips

    already = [g.active[0].name for g in analysis.build.skills if g.active and any(s.name.lower() == gname.lower() for s in g.supports)]
    if already:
        tips.append(_t(
            lang,
            f"Вже підключено до: {', '.join(already[:3])}.",
            f"Already linked to: {', '.join(already[:3])}.",
        ))
    enabled_groups = [g for g in analysis.build.skills if g.enabled and g.active]
    enabled_groups.sort(key=lambda g: (len(g.supports), 0 if g is analysis.build.main_skill else 1))
    targets = [f"{g.active[0].name} ({len(g.supports)})" for g in enabled_groups[:3]]
    if targets:
        where = _t(
            lang,
            f"Skills (G) — найперші кандидати (в дужках число сапортів): {', '.join(targets)}.",
            f"Skills (G) — best candidates (current supports in parens): {', '.join(targets)}.",
        )
    else:
        where = _t(lang, "Встав у вільний сокет у панелі Skills (G).", "Socket into an open slot in Skills (G).")
    return what, where, tips


def _explain_currency(item: Item, analysis, lang: str) -> tuple[str, str, list[str]]:
    name_l = f"{item.name} {item.base}".lower()
    matched_desc = ""
    hint_tag = ""
    for keys, uk_d, en_d, tag in _CURRENCY_DB:
        if any(k in name_l for k in keys):
            matched_desc = _t(lang, uk_d, en_d)
            hint_tag = tag
            break
    if not matched_desc:
        desc = _first_clean_desc(item) or ("; ".join(item.explicits[:2]))
        matched_desc = desc or _t(
            lang,
            "Крафтова або торгова валюта Path of Exile 2.",
            "Path of Exile 2 crafting or trade currency.",
        )

    main = _build_main_skill_name(analysis)
    weak = _weakest_slot_name(analysis)
    w1, _w1_cls = _weapon1_info(analysis)
    w1_name = w1.title if w1 else _t(lang, "поточна зброя", "your weapon")
    tips: list[str] = []

    if hint_tag == "jeweller_lo":
        where = _t(
            lang,
            f"Встав у основний скіл{f' ({main})' if main else ''} через ПКМ у панелі Skills (G), щоб відкрити 3-й сокет підтримки.",
            f"Apply to your main skill{f' ({main})' if main else ''} in Skills (G) to open a 3rd support socket.",
        )
    elif hint_tag == "jeweller_hi":
        where = _t(
            lang,
            f"Застосовуй тільки до фінального основного скіла{f' ({main})' if main else ''} або продай на Currency Exchange!",
            f"Save for your endgame main skill{f' ({main})' if main else ''}, or sell on Currency Exchange!",
        )
    elif hint_tag == "gcp":
        where = _t(
            lang,
            f"Натисни ПКМ на основний скіл{f' ({main})' if main else ''} або продай за Exalted/Divine.",
            f"Use on your main skill{f' ({main})' if main else ''} or sell for Exalted/Divine.",
        )
    elif hint_tag == "whetstone":
        where = _t(
            lang,
            f"Використай на зброю ({w1_name}), якщо це вже хороша база надовго.",
            f"Use on {w1_name} if you plan to keep it for a while.",
        )
    elif hint_tag == "scrap":
        where = _t(
            lang,
            f"Покращуй найкращу броню (особливо Body Armour) для +Armour/Evasion/ES.",
            "Apply to your best armour piece (especially Body Armour) for extra defences.",
        )
    elif hint_tag == "etcher":
        where = _t(
            lang,
            "Використай на основний Wand / Staff / Sceptre високої якості.",
            "Apply to your main Wand / Staff / Sceptre.",
        )
    elif hint_tag == "bauble":
        where = _t(
            lang,
            "Використай на свій найкращий Life або Mana Flask.",
            "Apply to your best Life or Mana Flask.",
        )
    elif hint_tag == "socket_item":
        where = _t(
            lang,
            f"Додай сокет у {w1_name} або у найкращий шмот (наприклад, {weak or 'Body Armour'}), щоб вставити руну.",
            f"Add a socket to {w1_name} or your best gear ({weak or 'Body Armour'}) to fit a Rune/Soul Core.",
        )
    elif hint_tag == "divine":
        where = _t(
            lang,
            "Не витрачай на прохідний шмот! Залиш для купівлі апгрейдів на трейді або для топових уніків/рарок.",
            "Do NOT waste on leveling gear! Save to trade for upgrades or reroll endgame uniques/rares.",
        )
    elif hint_tag == "mirror":
        where = _t(
            lang,
            "НЕ витрачай на звичайні речі! Збережи або продай — вистачить на весь білд.",
            "Do NOT spend casually! Save or trade it — it funds an entire endgame build.",
        )
    elif hint_tag == "valuable":
        where = _t(
            lang,
            "Цінна ендгейм-валюта: збережи для фінального крафту або продай на Currency Exchange.",
            "High-value endgame currency: save for serious crafting or sell on Currency Exchange.",
        )
    elif hint_tag == "exalt":
        where = _t(
            lang,
            f"Докрути сильний Rare із вільним модом (напр. {weak or 'слабкий слот'}) або тримай як валюту для трейду.",
            f"Slam onto a strong Rare with an open mod (e.g. {weak or 'weak slot'}), or hold for trading.",
        )
    elif hint_tag == "vaal":
        where = _t(
            lang,
            "Лише на дублікати або предмети, які не шкода зіпсувати (ризик незворотний).",
            "Only use on duplicates or items you can afford to brick (irreversible).",
        )
    elif hint_tag == "craft_base":
        where = _t(
            lang,
            f"Кидай на хороші білі бази під твій рівень{f' (слабкий слот: {weak})' if weak else ''}.",
            f"Use on good Normal bases for your level{f' (weakest slot: {weak})' if weak else ''}.",
        )
    elif hint_tag == "craft_magic":
        where = _t(
            lang,
            f"Докрути сильний синій предмет із корисними модами{f' (слабкий слот: {weak})' if weak else ''}.",
            f"Upgrade a promising Magic item with good starter mods{f' (weakest slot: {weak})' if weak else ''}.",
        )
    elif hint_tag == "craft_weak":
        where = _t(
            lang,
            f"Крафт на хорошу базу для слабкого слота ({weak or 'шмот'}) або продаж на трейді.",
            f"Craft a good base for a weak slot ({weak or 'gear'}) or sell on trade.",
        )
    elif hint_tag == "jewellery":
        where = _t(
            lang,
            "Використай на фінальне кільце/амулет (особливо на резисти або Life/ES).",
            "Use on an endgame Ring or Amulet (especially for resists or Life/ES).",
        )
    elif hint_tag == "delirium":
        where = _t(
            lang,
            "Збережи для анойнту амулета (потрібна комбінація 3 банок) або посилення Waystones.",
            "Save to anoint a notable on your Amulet (needs 3 matching liquids) or juice Waystones.",
        )
    elif hint_tag == "wisdom":
        where = _t(lang, "ПКМ по неідентифікованому предмету.", "Right-click an unidentified item.")
    elif hint_tag == "chance":
        where = _t(
            lang,
            "Використовуй лише на цільових білих базах дорогих уніків або продай.",
            "Only use on Normal bases of valuable target Uniques, or sell.",
        )
    elif hint_tag == "shard":
        where = _t(lang, "Збирай у стеку в stash — автоматично з'єднається в цілий предмет.", "Keep stacking in stash until it combines into a full item.")
    else:
        where = _t(lang, "Збережи у stash або перевір ціну на Currency Exchange / трейді.", "Keep in stash or check price on Currency Exchange / trade.")

    if "perfect" in name_l and hint_tag not in ("jeweller_hi", "divine", "mirror"):
        tips.append(_t(lang, "Рідкісний Perfect-варіант — бережи лише під ендгейм крафт!", "Rare Perfect tier — save strictly for endgame items!"))
    return matched_desc, where, tips


def _explain_augment(item: Item, analysis, lang: str) -> tuple[str, str, list[str]]:
    raw_lines = item.explicits + item.description
    summary = " · ".join(raw_lines[:3]) if raw_lines else _t(
        lang, "Вставляється у вільний augment-сокет на зброї або броні.",
        "Sockets into an open augment socket on weapons or armour.",
    )
    what = _t(
        lang,
        f"Аугмент для сокетів ({item.base or item.name}): {summary}",
        f"Socketable augment ({item.base or item.name}): {summary}",
    )
    tips: list[str] = []
    joined = " ".join(raw_lines).lower()
    if analysis:
        def_res = _format_res_deficits(analysis)
        hits = []
        for el, label in (("fire resistance", "Fire"), ("cold resistance", "Cold"),
                          ("lightning resistance", "Lightning"), ("chaos resistance", "Chaos")):
            if el in joined and any(d.startswith(label) for d in def_res):
                hits.append(label)
        if hits:
            where = _t(
                lang,
                f"Встав в Armour-сокет прямо зараз — закриє дефіцит резистів ({', '.join(hits)})!",
                f"Socket into Armour right now — helps fix your missing {'/'.join(hits)} resistance!",
            )
            return what, where, tips
        if "martial weapon" in joined or "attack" in joined or "physical damage" in joined:
            w1, _ = _weapon1_info(analysis)
            if w1 and analysis.archetype in ("attack", "hybrid"):
                where = _t(
                    lang,
                    f"Встав у вільний сокет зброї ({w1.title}) для бусту DPS.",
                    f"Socket into your weapon ({w1.title}) for a direct DPS boost.",
                )
                return what, where, tips
        if "energy shield" in joined and analysis.es_based:
            where = _t(lang, "Чудово підходить у броню твого ES-білда!", "Great fit for an Armour socket on your ES build!")
            return what, where, tips
        if "maximum life" in joined and not analysis.ci:
            where = _t(lang, "Можна вставити в сокет броні для додаткового Life.", "Good fit in an Armour socket for extra maximum Life.")
            return what, where, tips

    where = _t(
        lang,
        "Встав у вільний сокет зброї або броні (якщо сокета ще немає — відкрий Artificer's Orb).",
        "Place into an open weapon or armour socket (use an Artificer's Orb if needed).",
    )
    return what, where, tips


def _explain_omen(item: Item, analysis, lang: str) -> tuple[str, str, list[str]]:
    raw = " ".join(item.explicits + item.description)
    what = _t(
        lang,
        f"Омен (Ритуал) — спрацьовує автоматично з інвентарю, коли активовано. {raw[:140]}",
        f"Ritual Omen — triggers automatically when kept active in your inventory. {raw[:140]}",
    )
    low = raw.lower()
    if any(k in low for k in ("remove", "reroll", "highest", "lowest", "prefix", "suffix", "unique", "exalt", "chaos", "annul")):
        where = _t(
            lang,
            "Крафтовий омен (може коштувати дорого!) — перевір ціну на трейді перед використанням.",
            "Crafting Omen (can be very valuable!) — price check before using.",
        )
    else:
        where = _t(
            lang,
            "Тримай у інвентарі та активуй ПКМ для захисту/ефекту в бою, або продай.",
            "Keep active in your inventory via right-click to trigger automatically, or sell.",
        )
    return what, where, []


def _explain_jewel(item: Item, analysis, lang: str) -> tuple[str, str, list[str]]:
    what = _t(
        lang,
        "Самоцвіт для сокету в пасивному дереві (Passive Tree, клавіша P).",
        "Jewel that slots into a Jewel Socket on your Passive Tree (P).",
    )
    tips: list[str] = []
    st = extract_stats(item)
    useful = [f"{STAT_LABELS.get(k, k)} {v:+g}" for k, v in st.items() if v and k not in ("total_ele_res",)]
    if analysis and analysis.tree_info:
        j_cnt = analysis.tree_info.get("jewel", 0)
        where = _t(
            lang,
            f"Відкрий дерево пасивок (P) — у тебе вже відкрито {j_cnt} jewel-сокетів. {'Корисні стати: ' + ', '.join(useful[:4]) if useful else 'Оціни моди під свій білд.'}",
            f"Open Passive Tree (P) — you have {j_cnt} allocated jewel socket(s). {'Key stats: ' + ', '.join(useful[:4]) if useful else 'Check mods for build synergy.'}",
        )
    else:
        where = _t(
            lang,
            f"Встав у jewel-сокет у дереві (P) або продай.{' Моди: ' + ', '.join(useful[:4]) if useful else ''}",
            f"Socket into a Jewel Socket on your Passive Tree (P), or sell.{' Stats: ' + ', '.join(useful[:4]) if useful else ''}",
        )
    return what, where, tips


def _explain_waystone(item: Item, analysis, lang: str) -> tuple[str, str, list[str]]:
    tier = _parse_level_from_item(item)
    what = _t(
        lang,
        f"Waystone{f' T{tier}' if tier else ''} — ключ для запуску ендгейм-мапи в Map Device.",
        f"Waystone{f' Tier {tier}' if tier else ''} — map key used in your Atlas Map Device.",
    )
    tips: list[str] = []
    if analysis:
        mods_l = " ".join(item.explicits).lower()
        for phrase, cond, uk_w, en_w in _WAYSTONE_HAZARDS:
            if not re.search(phrase, mods_l, re.I):
                continue
            if (
                cond == "all"
                or (cond == "attack" and analysis.archetype == "attack")
                or (cond == "neg_chaos" and not analysis.ci and analysis.res.get("chaos_res", 0) < 0)
                or (cond == "es" and analysis.es_based)
                or (cond == "life" and not analysis.es_based)
            ):
                tips.append(_t(lang, uk_w, en_w))
    where = _t(
        lang,
        "Встав у Map Device на Атласі. Якщо є попередження нижче — краще перекрутити або продати.",
        "Insert into your Map Device on the Atlas. Reroll or sell if danger warnings appear below.",
    )
    return what, where, tips


def _explain_trial(item: Item, lang: str) -> tuple[str, str, list[str]]:
    combined = f"{item.item_class} {item.name} {item.base}".lower()
    if "ultimatum" in combined:
        return (
            _t(lang, "Ключ до Trial of Chaos (нагороди, Soul Cores та Ascendancy).",
               "Key to the Trial of Chaos (currency, Soul Cores, and Ascendancy points)."),
            _t(lang, "Використай у Temple of Chaos в Акті 3 / ендгеймі.",
               "Use at the Temple of Chaos in Act 3 or endgame."),
            [],
        )
    if "relic" in combined:
        return (
            _t(lang, "Реліквія для підсилення проходжень Trial of the Sekhemas.",
               "Relic that buffs your Trial of the Sekhemas runs."),
            _t(lang, "Поклади в Relic Altar перед початком Trial of the Sekhemas.",
               "Place into the Relic Altar before starting a Trial of the Sekhemas."),
            [],
        )
    return (
        _t(lang, "Ключ до Trial of the Sekhemas (очки Ascendancy та лут).",
           "Key to the Trial of the Sekhemas (Ascendancy points and rewards)."),
        _t(lang, "Використай у Relic Altar у Trial of the Sekhemas (Акт 2 / ендгейм).",
           "Insert at the Relic Altar in Trial of the Sekhemas (Act 2 or endgame)."),
        [],
    )


def _explain_gear_or_weapon(item: Item, analysis, comp, lang: str) -> tuple[str, str, list[str]]:
    cls = item.item_class or infer_item_class(item)
    slot = getattr(comp, "slot", "") if comp else ""
    slot_uk = i18n.SLOTS_UK.get(slot, slot)
    verdict = getattr(comp, "verdict", "") if comp else ""
    tips: list[str] = []

    if item.unidentified:
        return (
            _t(lang, f"Неідентифікований {item.rarity} {cls or 'предмет'} — справжні моди ще приховані.",
               f"Unidentified {item.rarity} {cls or 'item'} — mods are hidden."),
            _t(lang, "Ідентифікуй через Scroll of Wisdom або Hooded One, потім знову натисни Ctrl+C.",
               "Identify with a Scroll of Wisdom or The Hooded One, then press Ctrl+C again."),
            tips,
        )

    if cls in ALL_WEAPON_CLASSES:
        what = _t(
            lang,
            f"Зброя ({cls}, {item.rarity}{f', ilvl {item.item_level}' if item.item_level else ''}).",
            f"Weapon ({cls}, {item.rarity}{f', ilvl {item.item_level}' if item.item_level else ''}).",
        )
    else:
        what = _t(
            lang,
            f"Екіпіровка ({cls or 'Gear'}, {item.rarity}{f', ilvl {item.item_level}' if item.item_level else ''}).",
            f"Equipment ({cls or 'Gear'}, {item.rarity}{f', ilvl {item.item_level}' if item.item_level else ''}).",
        )

    if item.rarity in ("Unique", "Relic"):
        umods = unmodelled_mods(item)
        if umods:
            what += _t(
                lang,
                f" Особливі механіки: {'; '.join(umods[:2])}.",
                f" Special mechanics: {'; '.join(umods[:2])}.",
            )

    if verdict == "nobuild":
        where = _t(lang, "Імпортуй персонажа, щоб порівняти з поточним слотом.", "Import a character to compare against your equipped slot.")
    elif verdict == "blocked":
        where = _t(lang, f"Слот «{slot_uk}» зараз заблоковано — екіпірувати не можна ({comp.blocked_reason}).",
                   f"Slot {slot} is currently blocked ({comp.blocked_reason}).")
    elif verdict == "mismatch":
        nc, cc = comp.mismatch_classes if comp and comp.mismatch_classes else (cls, "?")
        where = _t(lang, f"Інший тип зброї ({nc} замість {cc}) — скіли PoE2 прив'язані до типу зброї. Залиш для іншого білда або продай.",
                   f"Different weapon class ({nc} vs {cc}) — PoE2 skills are weapon-locked. Save for another build or sell.")
    elif verdict == "check_unique":
        where = _t(lang, "Унік має особливі ефекти, які не видно в простих цифрах — натисни «Спитати AI» перед заміною!",
                   "This Unique has special mechanics beyond raw numbers — click Ask AI before swapping!")
    elif verdict == "up_unmet":
        req_txt = "; ".join(getattr(comp, "unmet_requirements", None) or [])
        where = _t(
            lang,
            f"Предмет сильніший за річ у слоті «{slot_uk}», але зараз вдягнути не можна — не виконано вимоги ({req_txt}). Збережи на виріст.",
            f"Stronger than your {slot}, but you can't equip it right now — requirements not met ({req_txt}). Save it for later.",
        )
    elif verdict == "up":
        where = _t(lang, f"Можна вдягати в слот «{slot_uk}» прямо зараз — виглядає краще за поточне!",
                   f"Equip in {slot} — looks like a real upgrade over your current item!")
    elif verdict == "side":
        where = _t(lang, f"Схоже по силі на річ у слоті «{slot_uk}». Порівняй резисти, шкоду і вимоги або натисни «Спитати AI».",
                   f"Roughly equal to your {slot}. Check resists, DPS, and requirements or Ask AI.")
        if getattr(comp, "unmet_requirements", None):
            tips.append(_t(lang, "Увага: вимоги ще не виконано — зараз вдягнути не можна.",
                           "Note: requirements are not met yet — cannot be equipped right now."))
    elif verdict == "down":
        if item.rarity == "Normal" and item.item_level >= 50:
            where = _t(lang, "Порожня біла база високого ilvl — годиться під крафт (Transmute/Alchemy/Essence) або продаж.",
                       "High-ilvl Normal crafting base — consider crafting (Transmute/Alchemy/Essence) or sell.")
        else:
            where = _t(lang, f"Гірше за річ у слоті «{slot_uk}» — краще продати, розібрати на Salvage або Disenchant.",
                       f"Worse than your {slot} — vendor, salvage, or disenchant it.")
    else:
        where = _t(lang, "Натисни «Спитати AI» або оціни ціну на трейді.", "Click Ask AI or check its trade price.")
    if verdict == "check_unique" and getattr(comp, "unmet_requirements", None):
        tips.append(_t(lang, "Увага: вимоги ще не виконано — зараз вдягнути не можна.",
                       "Note: requirements are not met yet — cannot be equipped right now."))
    return what, where, tips


def explain_item(item: Item, analysis, comp=None, lang: str = "uk") -> dict:
    """Return structured purpose + current build-aware usage guidance for any copied PoE2 item."""
    cat = classify_item(item)
    b_uk, b_en = _BADGES.get(cat, _BADGES["other"])
    badge = _t(lang, b_uk, b_en)
    color = _BADGE_COLORS.get(cat, "#aaaaaa")

    if cat == "uncut_gem":
        what, where, tips = _explain_uncut_gem(item, analysis, lang)
    elif cat == "skill_gem":
        what, where, tips = _explain_skill_gem(item, analysis, lang)
    elif cat == "support_gem":
        what, where, tips = _explain_support_gem(item, analysis, lang)
    elif cat == "currency":
        what, where, tips = _explain_currency(item, analysis, lang)
    elif cat == "augment":
        what, where, tips = _explain_augment(item, analysis, lang)
    elif cat == "omen":
        what, where, tips = _explain_omen(item, analysis, lang)
    elif cat == "jewel":
        what, where, tips = _explain_jewel(item, analysis, lang)
    elif cat == "waystone":
        what, where, tips = _explain_waystone(item, analysis, lang)
    elif cat == "tablet":
        desc = "; ".join(item.explicits[:2]) or _first_clean_desc(item)
        what = _t(lang, f"Табличка Атласу — додає ліга-механіки та бонуси до мап.{f' {desc}' if desc else ''}",
                  f"Atlas Tablet — adds league mechanics and bonuses to maps.{f' {desc}' if desc else ''}")
        where = _t(lang, "Вставляй у Map Device разом із Waystone для кращого луту/досвіду.",
                   "Slot into the Map Device alongside a Waystone for better loot and XP.")
        tips = []
    elif cat == "trial":
        what, where, tips = _explain_trial(item, lang)
    elif cat == "fragment":
        desc = _first_clean_desc(item)
        what = _t(lang, f"Ендгейм-фрагмент або логбук для спеціального боса / Expedition.{f' {desc}' if desc else ''}",
                  f"Endgame boss fragment or Expedition logbook.{f' {desc}' if desc else ''}")
        where = _t(lang, "Фрагменти — у Map Device; Logbook — віддай NPC Dannig для запуску Expedition.",
                   "Fragments go into the Map Device; take Logbooks to Dannig for Expedition.")
        tips = []
    elif cat == "flask":
        rec = item.properties.get("Recovers", "")
        what = _t(lang, f"Флакон відновлення ({item.item_class or 'Flask'}){f': {rec}' if rec else ''}.",
                  f"Recovery Flask ({item.item_class or 'Flask'}){f': {rec}' if rec else ''}.")
        where = _t(lang, "Постав у слот Life/Mana Flask, якщо відновлює більше або має кращі моди.",
                   "Equip in your Life/Mana Flask slot if it recovers more or has better mods.")
        tips = []
    elif cat == "charm":
        desc = "; ".join(item.explicits[:2]) or _first_clean_desc(item)
        what = _t(lang, f"Шарм — спрацьовує автоматично проти небезпечних ефектів.{f' {desc}' if desc else ''}",
                  f"Charm — auto-triggers against dangerous ailments or hits.{f' {desc}' if desc else ''}")
        where = _t(lang, "Встав у вільний слот Charm на поясі (Belt).",
                   "Slot into an open Charm slot on your Belt.")
        tips = []
    elif cat in ("weapon", "gear"):
        what, where, tips = _explain_gear_or_weapon(item, analysis, comp, lang)
    else:
        raw = "; ".join((item.explicits + item.description)[:2])
        what = _t(
            lang,
            f"Предмет класу «{item.item_class or item.rarity or 'Item'}».{f' {raw}' if raw else ''}",
            f"Item of class '{item.item_class or item.rarity or 'Item'}'.{f' {raw}' if raw else ''}",
        )
        where = _t(lang, "Натисни «Спитати AI», щоб отримати детальну пораду під твій білд.",
                   "Click Ask AI for tailored advice for your build.")
        tips = []

    return {
        "category": cat,
        "badge": badge,
        "badge_color": color,
        "what_it_is": what,
        "where_to_use": where,
        "tips": tips,
    }
