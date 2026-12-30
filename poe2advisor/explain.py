"""Universal bilingual (uk/en) explainer for PoE2 gems, currency, augments, gear, and endgame items."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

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


def _data_dir() -> Path:
    here = Path(__file__).resolve().parent / "data"
    if here.is_dir():
        return here
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "poe2advisor" / "data"
    return here


def _load_json(filename: str) -> dict:
    path = _data_dir() / filename
    return json.loads(path.read_text(encoding="utf-8"))


_BADGES_DATA = _load_json("explain_badges.json")
_CURRENCY_DATA = _load_json("explain_currency.json")
_ITEMS_DATA = _load_json("explain_items.json")
_GEMS_DATA = _load_json("explain_gems.json")

_BADGE_COLORS: dict[str, str] = {k: str(v["color"]) for k, v in _BADGES_DATA.items()}
_BADGES: dict[str, tuple[str, str]] = {k: (str(v["uk"]), str(v["en"])) for k, v in _BADGES_DATA.items()}

# Canonical substring -> (uk description, en description, use_hint_tag)
_CURRENCY_DB: list[tuple[tuple[str, ...], str, str, str]] = [
    (tuple(e["keys"]), str(e["uk"]), str(e["en"]), str(e["tag"]))
    for e in _CURRENCY_DATA["entries"]
]

_CURRENCY_HINTS: dict[str, dict[str, str]] = _CURRENCY_DATA["hints"]

_WAYSTONE_HAZARDS: list[tuple[str, str, str, str]] = [
    (str(h["pattern"]), str(h["cond"]), str(h["uk"]), str(h["en"]))
    for h in _ITEMS_DATA["waystone_hazards"]
]


def _t(lang: str, uk: str, en: str) -> str:
    return uk if lang == "uk" else en


def _tpl(pair: dict[str, str], lang: str, **kw) -> str:
    text = str(pair["uk"] if lang == "uk" else pair["en"])
    return text.format(**kw) if kw else text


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
        sec = _GEMS_DATA["uncut_support"]
        what = _tpl(sec["what"], lang)
        if analysis and analysis.build.skills:
            no_sup = [g.active[0].name for g in analysis.build.skills if g.enabled and g.active and not g.supports]
            main = _build_main_skill_name(analysis)
            if no_sup:
                where = _tpl(sec["where_unlinked"], lang, skills=", ".join(no_sup[:3]))
            elif main:
                where = _tpl(sec["where_main"], lang, main=main)
            else:
                where = _tpl(sec["where_has_skills"], lang)
        else:
            where = _tpl(sec["where_default"], lang)
        return what, where, tips

    if "spirit" in combined:
        sec = _GEMS_DATA["uncut_spirit"]
        what = _tpl(
            sec["what"],
            lang,
            lvl_uk=f" рівня {lvl}" if lvl else "",
            lvl_en=f" (Level {lvl})" if lvl else "",
        )
        if analysis:
            free_sp = analysis.build.stat("SpiritUnreserved")
            if free_sp >= 30:
                where = _tpl(sec["where_free"], lang, free_sp=free_sp)
            else:
                upgradable = [
                    f"{g.active[0].name} (Lv {g.active[0].level}→{lvl})"
                    for g in analysis.build.skills
                    if lvl and g.enabled and g.active and 0 < g.active[0].level < lvl
                ]
                if upgradable:
                    where = _tpl(sec["where_upgrade"], lang, free_sp=free_sp, skills=", ".join(upgradable[:3]))
                else:
                    where = _tpl(sec["where_low"], lang, free_sp=free_sp)
        else:
            where = _tpl(sec["where_default"], lang)
        return what, where, tips

    sec = _GEMS_DATA["uncut_skill"]
    what = _tpl(
        sec["what"],
        lang,
        lvl_uk=f" до Lv {lvl}" if lvl else "",
        lvl_en=f" to Lv {lvl}" if lvl else "",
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
            where = _tpl(sec["where_upgrade"], lang, skills=", ".join(upgradable[:4]))
        else:
            where = _tpl(sec["where_maxed"], lang, lvl=lvl)
    else:
        where = _tpl(sec["where_default"], lang)
    return what, where, tips


def _explain_skill_gem(item: Item, analysis, lang: str) -> tuple[str, str, list[str]]:
    sec = _GEMS_DATA["skill_gem"]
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
    what = _tpl(sec["what"], lang, gname=gname, meta=meta, desc_suffix=f" {desc}" if desc else "")
    tips: list[str] = []
    if not analysis:
        return what, _tpl(sec["where_no_build"], lang), tips

    for g in analysis.build.skills:
        for gem in g.active:
            if gem.name.lower() == gname.lower():
                if lvl and gem.level and lvl > gem.level:
                    return what, _tpl(sec["where_upgrade"], lang, gname=gname, cur_lvl=gem.level, lvl=lvl), tips
                return what, _tpl(sec["where_equipped"], lang, gname=gname, cur_lvl=gem.level), tips

    req_w = str(item.requirements.get("weapon") or "")
    _w1, w1_cls = _weapon1_info(analysis)
    if req_w and w1_cls:
        req_l = req_w.lower()
        w1_fam = weapon_family(w1_cls)
        if w1_fam and all(tok not in req_l for tok in (w1_fam.removesuffix("s"), "martial", "any", "melee")):
            tips.append(_tpl(sec["tip_weapon_mismatch"], lang, req_w=req_w, w1_cls=w1_cls))

    is_spirit = any(t.lower() in ("persistent", "aura", "buff", "herald") for t in item.tags) or bool(res_val)
    if is_spirit:
        free_sp = analysis.build.stat("SpiritUnreserved")
        need_sp = 0
        if res_val:
            m = re.search(r"\d+", str(res_val))
            need_sp = int(m.group()) if m else 0
        if free_sp >= max(30, need_sp):
            where = _tpl(sec["where_spirit_free"], lang, free_sp=free_sp)
        else:
            where = _tpl(sec["where_spirit_low"], lang, free_sp=free_sp)
        return what, where, tips

    return what, _tpl(sec["where_default"], lang), tips


def _explain_support_gem(item: Item, analysis, lang: str) -> tuple[str, str, list[str]]:
    sec = _GEMS_DATA["support_gem"]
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
    what = _tpl(sec["what"], lang, gname=gname, meta=meta, desc_suffix=f" {desc}" if desc else "")
    tips: list[str] = []
    if not analysis or not analysis.build.skills:
        return what, _tpl(sec["where_no_skills"], lang), tips

    already = [g.active[0].name for g in analysis.build.skills if g.active and any(s.name.lower() == gname.lower() for s in g.supports)]
    if already:
        tips.append(_tpl(sec["tip_already"], lang, skills=", ".join(already[:3])))
    enabled_groups = [g for g in analysis.build.skills if g.enabled and g.active]
    enabled_groups.sort(key=lambda g: (len(g.supports), 0 if g is analysis.build.main_skill else 1))
    targets = [f"{g.active[0].name} ({len(g.supports)})" for g in enabled_groups[:3]]
    if targets:
        where = _tpl(sec["where_targets"], lang, targets=", ".join(targets))
    else:
        where = _tpl(sec["where_default"], lang)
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
        matched_desc = desc or _tpl(_CURRENCY_DATA["fallback_desc"], lang)

    main = _build_main_skill_name(analysis)
    weak = _weakest_slot_name(analysis)
    w1, _w1_cls = _weapon1_info(analysis)
    w1_name = w1.title if w1 else _t(lang, "поточна зброя", "your weapon")
    tips: list[str] = []

    hint_pair = _CURRENCY_HINTS.get(hint_tag) or _CURRENCY_HINTS["default"]
    where = _tpl(
        hint_pair,
        lang,
        main_paren=f" ({main})" if main else "",
        w1_name=w1_name,
        weak_or_body=weak or "Body Armour",
        weak_or_slot=weak or "слабкий слот",
        weak_or_slot_en=weak or "weak slot",
        weak_paren=f" (слабкий слот: {weak})" if weak else "",
        weak_paren_en=f" (weakest slot: {weak})" if weak else "",
        weak_or_gear=weak or "шмот",
        weak_or_gear_en=weak or "gear",
    )

    if "perfect" in name_l and hint_tag not in ("jeweller_hi", "divine", "mirror"):
        tips.append(_tpl(_CURRENCY_DATA["perfect_tip"], lang))
    return matched_desc, where, tips


def _explain_augment(item: Item, analysis, lang: str) -> tuple[str, str, list[str]]:
    sec = _ITEMS_DATA["static_categories"]["augment"]
    raw_lines = item.explicits + item.description
    summary = " · ".join(raw_lines[:3]) if raw_lines else _tpl(sec["default_summary"], lang)
    what = _tpl(sec["what"], lang, base=item.base or item.name, summary=summary)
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
            return what, _tpl(sec["where_res"], lang, hits=", ".join(hits), hits_slash="/".join(hits)), tips
        if "martial weapon" in joined or "attack" in joined or "physical damage" in joined:
            w1, _ = _weapon1_info(analysis)
            if w1 and analysis.archetype in ("attack", "hybrid"):
                return what, _tpl(sec["where_weapon"], lang, weapon=w1.title), tips
        if "energy shield" in joined and analysis.es_based:
            return what, _tpl(sec["where_es"], lang), tips
        if "maximum life" in joined and not analysis.ci:
            return what, _tpl(sec["where_life"], lang), tips

    return what, _tpl(sec["where_default"], lang), tips


def _explain_omen(item: Item, analysis, lang: str) -> tuple[str, str, list[str]]:
    sec = _ITEMS_DATA["static_categories"]["omen"]
    raw = " ".join(item.explicits + item.description)
    what = _tpl(sec["what"], lang, raw=raw[:140])
    low = raw.lower()
    if any(k in low for k in ("remove", "reroll", "highest", "lowest", "prefix", "suffix", "unique", "exalt", "chaos", "annul")):
        where = _tpl(sec["where_craft"], lang)
    else:
        where = _tpl(sec["where_default"], lang)
    return what, where, []


def _explain_jewel(item: Item, analysis, lang: str) -> tuple[str, str, list[str]]:
    sec = _ITEMS_DATA["static_categories"]["jewel"]
    what = _tpl(sec["what"], lang)
    tips: list[str] = []
    st = extract_stats(item)
    useful = [f"{STAT_LABELS.get(k, k)} {v:+g}" for k, v in st.items() if v and k != "total_ele_res"]
    if analysis and analysis.tree_info:
        j_cnt = analysis.tree_info.get("jewel", 0)
        stats_note = (
            _t(lang, "Корисні стати: ", "Key stats: ") + ", ".join(useful[:4])
            if useful
            else _t(lang, "Оціни моди під свій білд.", "Check mods for build synergy.")
        )
        where = _tpl(sec["where_tree"], lang, count=j_cnt, stats_note=stats_note)
    else:
        stats_suffix = (
            _t(lang, " Моди: ", " Stats: ") + ", ".join(useful[:4])
            if useful
            else ""
        )
        where = _tpl(sec["where_default"], lang, stats_suffix=stats_suffix)
    return what, where, tips


def _explain_waystone(item: Item, analysis, lang: str) -> tuple[str, str, list[str]]:
    sec = _ITEMS_DATA["static_categories"]["waystone"]
    tier = _parse_level_from_item(item)
    what = _tpl(
        sec["what"],
        lang,
        tier_suffix=f" T{tier}" if tier else "",
        tier_suffix_en=f" Tier {tier}" if tier else "",
    )
    tips: list[str] = []
    if analysis:
        mods_l = " ".join(item.explicits).lower()
        for phrase, cond, uk_w, en_w in _WAYSTONE_HAZARDS:
            if not re.search(phrase, mods_l, re.IGNORECASE):
                continue
            if (
                cond == "all"
                or (cond == "attack" and analysis.archetype == "attack")
                or (cond == "neg_chaos" and not analysis.ci and analysis.res.get("chaos_res", 0) < 0)
                or (cond == "es" and analysis.es_based)
                or (cond == "life" and not analysis.es_based)
            ):
                tips.append(_t(lang, uk_w, en_w))
    return what, _tpl(sec["where"], lang), tips


def _explain_trial(item: Item, lang: str) -> tuple[str, str, list[str]]:
    combined = f"{item.item_class} {item.name} {item.base}".lower()
    trials = _ITEMS_DATA["trials"]
    if "ultimatum" in combined:
        t_data = trials["ultimatum"]
    elif "relic" in combined:
        t_data = trials["relic"]
    else:
        t_data = trials["sekhemas"]
    return _tpl(t_data["what"], lang), _tpl(t_data["where"], lang), []


def _explain_gear_or_weapon(item: Item, analysis, comp, lang: str) -> tuple[str, str, list[str]]:
    gv = _ITEMS_DATA["static_categories"]["gear_verdicts"]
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

    ilvl_sfx = f", ilvl {item.item_level}" if item.item_level else ""
    if cls in ALL_WEAPON_CLASSES:
        what = _t(lang, f"Зброя ({cls}, {item.rarity}{ilvl_sfx}).", f"Weapon ({cls}, {item.rarity}{ilvl_sfx}).")
    else:
        what = _t(lang, f"Екіпіровка ({cls or 'Gear'}, {item.rarity}{ilvl_sfx}).", f"Equipment ({cls or 'Gear'}, {item.rarity}{ilvl_sfx}).")

    if item.rarity in ("Unique", "Relic"):
        umods = unmodelled_mods(item)
        if umods:
            what += _t(lang, f" Особливі механіки: {'; '.join(umods[:2])}.", f" Special mechanics: {'; '.join(umods[:2])}.")

    if verdict == "nobuild":
        where = _tpl(gv["nobuild"], lang)
    elif verdict == "blocked":
        where = _tpl(gv["blocked"], lang, slot_uk=slot_uk, slot=slot, reason=comp.blocked_reason)
    elif verdict == "mismatch":
        nc, cc = comp.mismatch_classes if comp and comp.mismatch_classes else (cls, "?")
        where = _tpl(gv["mismatch"], lang, nc=nc, cc=cc)
    elif verdict == "check_unique":
        where = _tpl(gv["check_unique"], lang)
    elif verdict == "up_unmet":
        req_txt = "; ".join(getattr(comp, "unmet_requirements", None) or [])
        where = _tpl(gv["up_unmet"], lang, slot_uk=slot_uk, slot=slot, req_txt=req_txt)
    elif verdict == "up":
        where = _tpl(gv["up"], lang, slot_uk=slot_uk, slot=slot)
    elif verdict == "side":
        where = _tpl(gv["side"], lang, slot_uk=slot_uk, slot=slot)
        if getattr(comp, "unmet_requirements", None):
            tips.append(_tpl(gv["unmet_tip"], lang))
    elif verdict == "down":
        if item.rarity == "Normal" and item.item_level >= 50:
            where = _tpl(gv["down_normal_high"], lang)
        else:
            where = _tpl(gv["down"], lang, slot_uk=slot_uk, slot=slot)
    else:
        where = _tpl(gv["default"], lang)
    if verdict == "check_unique" and getattr(comp, "unmet_requirements", None):
        tips.append(_tpl(gv["unmet_tip"], lang))
    return what, where, tips


def explain_item(item: Item, analysis, comp=None, lang: str = "uk") -> dict:
    """Return structured purpose + current build-aware usage guidance for any copied PoE2 item."""
    cat = classify_item(item)
    b_uk, b_en = _BADGES.get(cat, _BADGES["other"])
    badge = _t(lang, b_uk, b_en)
    color = _BADGE_COLORS.get(cat, "#aaaaaa")
    sc = _ITEMS_DATA["static_categories"]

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
        what = _tpl(sc["tablet"]["what"], lang, desc_suffix=f" {desc}" if desc else "")
        where = _tpl(sc["tablet"]["where"], lang)
        tips = []
    elif cat == "trial":
        what, where, tips = _explain_trial(item, lang)
    elif cat == "fragment":
        desc = _first_clean_desc(item)
        what = _tpl(sc["fragment"]["what"], lang, desc_suffix=f" {desc}" if desc else "")
        where = _tpl(sc["fragment"]["where"], lang)
        tips = []
    elif cat == "flask":
        rec = item.properties.get("Recovers", "")
        what = _tpl(sc["flask"]["what"], lang, cls=item.item_class or "Flask", rec_suffix=f": {rec}" if rec else "")
        where = _tpl(sc["flask"]["where"], lang)
        tips = []
    elif cat == "charm":
        desc = "; ".join(item.explicits[:2]) or _first_clean_desc(item)
        what = _tpl(sc["charm"]["what"], lang, desc_suffix=f" {desc}" if desc else "")
        where = _tpl(sc["charm"]["where"], lang)
        tips = []
    elif cat in ("weapon", "gear"):
        what, where, tips = _explain_gear_or_weapon(item, analysis, comp, lang)
    else:
        raw = "; ".join((item.explicits + item.description)[:2])
        what = _tpl(sc["other"]["what"], lang, cls=item.item_class or item.rarity or "Item", desc_suffix=f" {raw}" if raw else "")
        where = _tpl(sc["other"]["where"], lang)
        tips = []

    return {
        "category": cat,
        "badge": badge,
        "badge_color": color,
        "what_it_is": what,
        "where_to_use": where,
        "tips": tips,
    }
