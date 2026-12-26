"""Compare an item copied in-game with the currently equipped one and explain any item."""
from __future__ import annotations

from dataclasses import dataclass, field

from . import explain as explain_mod
from . import i18n
from .analysis import ONE_HAND_2H_CLASSES, RES_CAP, TWO_HANDED_BLOCKING_CLASSES, Analysis, weights_for
from .items import (
    ALL_WEAPON_CLASSES,
    ITEM_CLASS_MAP,
    WEAPON_SWAP_SLOTS,
    Item,
    empty_sockets,
    extract_stats,
    infer_item_class,
    score,
    socket_count,
    unmodelled_mods,
    weapon_family,
)


@dataclass
class Comparison:
    new: Item
    slot: str = ""
    current: Item | None = None
    diff: list = field(default_factory=list)  # [(key, new, cur, delta)]
    delta_score: float = 0.0
    verdict: str = "noslot"  # up | up_unmet | side | down | check_unique | mismatch | unid | noslot | nobuild | blocked
    blocked_reason: str = ""
    mismatch_classes: tuple = ()  # (new_class, cur_class)
    category: str = ""
    badge: str = ""
    badge_color: str = "#aaaaaa"
    what_it_is: str = ""
    where_to_use: str = ""
    notes: list = field(default_factory=list)
    unmet_requirements: list = field(default_factory=list)


def _fmt_num(val):
    if isinstance(val, float):
        return round(val, 2)
    return val


def _attach_explanation(c: Comparison, analysis: Analysis | None, lang: str) -> Comparison:
    info = explain_mod.explain_item(c.new, analysis, c, lang=lang)
    c.category = info["category"]
    c.badge = info["badge"]
    c.badge_color = info["badge_color"]
    c.what_it_is = info["what_it_is"]
    c.where_to_use = info["where_to_use"]
    for tip in info.get("tips") or []:
        if tip and tip not in c.notes:
            c.notes.append(tip)
    return c


def _check_requirements(item: Item, plvl: int, attrs: dict, lang: str) -> list[str]:
    reqs = item.requirements or {}
    notes: list[str] = []
    req_lvl = int(reqs.get("level") or 0)
    if req_lvl > plvl > 0:
        notes.append(
            f"Потрібен Lv {req_lvl} (у тебе Lv {plvl})." if lang == "uk"
            else f"Requires Level {req_lvl} (you are Lv {plvl})."
        )
    for key, label in (("str", "Str"), ("dex", "Dex"), ("int", "Int")):
        need = int(reqs.get(key) or 0)
        have = float(attrs.get(key) or 0)
        if need > have > 0:
            notes.append(
                f"Бракує {label}: потрібно {need}, у тебе {have:g}." if lang == "uk"
                else f"Missing {label}: requires {need}, you have {have:g}."
            )
    return notes


def _populate_diff(c: Comparison, new_stats: dict, cur_stats: dict) -> None:
    c.diff.clear()
    keys = [k for k in dict.fromkeys(list(new_stats) + list(cur_stats))
            if k != "total_ele_res" and k != "flat_dmg_per_level" and (new_stats.get(k) or cur_stats.get(k))]
    if new_stats.get("total_ele_res") or cur_stats.get("total_ele_res"):
        keys.append("total_ele_res")
    for k in keys:
        n = _fmt_num(new_stats.get(k, 0))
        o = _fmt_num(cur_stats.get(k, 0))
        c.diff.append((k, n, o, _fmt_num(n - o)))


def compare(item: Item, analysis: Analysis | None, lang: str | None = None) -> Comparison:
    eff_lang = lang or i18n.lang()
    c = Comparison(new=item)
    new_cls = item.item_class or infer_item_class(item)
    slots, _cat = ITEM_CLASS_MAP.get(new_cls, ([], ""))
    if not slots:
        return _attach_explanation(c, analysis, eff_lang)
    if item.unidentified:
        c.slot = slots[0]
        c.verdict = "unid"
        return _attach_explanation(c, analysis, eff_lang)
    if analysis is None:
        c.slot = slots[0]
        c.verdict = "nobuild"
        return _attach_explanation(c, analysis, eff_lang)

    if (
        slots == ["Weapon 1"]
        and new_cls not in TWO_HANDED_BLOCKING_CLASSES
        and new_cls != "Bows"
        and "Weapon 2" not in analysis.blocked_slots
    ):
        w2 = analysis.build.items.get("Weapon 2")
        if w2:
            w2_cls = w2.item_class or infer_item_class(w2)
            w2_slots, _ = ITEM_CLASS_MAP.get(w2_cls, ([], ""))
            if w2_slots == ["Weapon 1"]:
                slots = ["Weapon 1", "Weapon 2"]

    usable_slots = [s for s in slots if s not in analysis.blocked_slots]
    if not usable_slots:
        c.slot = slots[0]
        c.verdict = "blocked"
        c.blocked_reason = analysis.blocked_slots.get(slots[0], "")
        return _attach_explanation(c, analysis, eff_lang)

    plvl = analysis.build.level
    attrs = {
        "str": analysis.build.stat("Str"),
        "dex": analysis.build.stat("Dex"),
        "int": analysis.build.stat("Int"),
    }
    w = weights_for(
        analysis.build,
        analysis.deficits,
        ci=analysis.ci,
        no_crit="Resolute Technique" in analysis.keystones,
        archetype=getattr(analysis, "archetype", "hybrid"),
        blood_magic=getattr(analysis, "blood_magic", False),
        mom=getattr(analysis, "mom", False),
    )
    new_stats = extract_stats(item, player_level=plvl, attrs=attrs)
    new_score = score(new_stats, w)
    # choose the unblocked slot whose current item is worst (e.g. the weaker ring)
    best = None
    for s in usable_slots:
        cur = analysis.build.items.get(s)
        cs = score(extract_stats(cur, player_level=plvl, attrs=attrs), w) if cur else 0.0
        if best is None or cs < best[1]:
            best = (s, cs, cur)
    c.slot, cur_score, c.current = best
    cur_stats = extract_stats(c.current, player_level=plvl, attrs=attrs)
    _populate_diff(c, new_stats, cur_stats)
    c.delta_score = new_score - cur_score

    # Check item requirements
    unmet = _check_requirements(item, plvl, attrs, eff_lang)
    c.unmet_requirements = list(unmet)
    c.notes.extend(unmet)

    # Empty sockets note on candidate item
    new_empty_socks = empty_sockets(item)
    if new_empty_socks > 0:
        c.notes.append(
            f"Є порожні сокети під руни: {new_empty_socks}." if eff_lang == "uk"
            else f"Has {new_empty_socks} empty rune socket(s)."
        )

    # Weapon-class mismatch (with Weapon Set II fallback) & 2H vs dual-wield comparison
    if c.slot.startswith("Weapon") and c.current is not None:
        cur_cls = c.current.item_class or infer_item_class(c.current)
        if new_cls in ALL_WEAPON_CLASSES and cur_cls in ALL_WEAPON_CLASSES:
            if weapon_family(new_cls) != weapon_family(cur_cls):
                swap_match = None
                for sw_slot in WEAPON_SWAP_SLOTS:
                    sw_it = analysis.build.items.get(sw_slot)
                    if not sw_it:
                        continue
                    sw_cls = sw_it.item_class or infer_item_class(sw_it)
                    if sw_cls in ALL_WEAPON_CLASSES and weapon_family(new_cls) == weapon_family(sw_cls):
                        swap_match = (sw_slot, sw_it)
                        break
                if swap_match is not None:
                    c.slot, c.current = swap_match
                    cur_stats = extract_stats(c.current, player_level=plvl, attrs=attrs)
                    cur_score = score(cur_stats, w)
                    _populate_diff(c, new_stats, cur_stats)
                    c.delta_score = new_score - cur_score
                    c.notes.append(
                        f"Порівняно з набором зброї II ({c.slot})." if eff_lang == "uk"
                        else f"Matched against Weapon Set II ({c.slot})."
                    )
                else:
                    c.verdict = "mismatch"
                    c.mismatch_classes = (new_cls, cur_cls)
                    return _attach_explanation(c, analysis, eff_lang)
            w2_partner_slot = "Weapon 2 Swap" if c.slot == "Weapon 1 Swap" else "Weapon 2"
            w2_cur = analysis.build.items.get(w2_partner_slot)
            cur_eff_cls = c.current.item_class or infer_item_class(c.current)
            can_1h_2h = "Giant's Blood" in analysis.keystones or any(
                "wield two-handed" in m.lower()
                for eq in analysis.build.items.values() if eq
                for m in eq.mods
            )
            if (
                c.slot in ("Weapon 1", "Weapon 1 Swap")
                and new_cls in TWO_HANDED_BLOCKING_CLASSES
                and cur_eff_cls not in TWO_HANDED_BLOCKING_CLASSES
                and w2_cur is not None
                and not (new_cls in ONE_HAND_2H_CLASSES and can_1h_2h)
            ):
                w2_score = score(extract_stats(w2_cur, player_level=plvl, attrs=attrs), w)
                cur_score += w2_score
                c.delta_score = new_score - cur_score
                c.notes.append(
                    f"Дворучна зброя зніме твій offhand ({w2_cur.title})." if eff_lang == "uk"
                    else f"Equipping this two-handed weapon will remove your offhand ({w2_cur.title})."
                )
        elif new_cls not in ALL_WEAPON_CLASSES and c.slot == "Weapon 2":
            sw_it = analysis.build.items.get("Weapon 2 Swap")
            if sw_it and (sw_it.item_class or infer_item_class(sw_it)) == new_cls and cur_cls != new_cls:
                c.slot, c.current = "Weapon 2 Swap", sw_it
                cur_stats = extract_stats(c.current, player_level=plvl, attrs=attrs)
                cur_score = score(cur_stats, w)
                _populate_diff(c, new_stats, cur_stats)
                c.delta_score = new_score - cur_score
                c.notes.append(
                    f"Порівняно з набором зброї II ({c.slot})." if eff_lang == "uk"
                    else f"Matched against Weapon Set II ({c.slot})."
                )

    # Separate socketed runes when comparing a rune-less socketed item against a runed item
    eval_cur_score = cur_score
    eval_delta_score = c.delta_score
    eval_cur_stats = cur_stats
    if c.current is not None and c.current.runes:
        cur_runes_txt = "; ".join(c.current.runes[:3])
        if not item.runes and socket_count(item) > 0:
            cur_base_stats = extract_stats(c.current, player_level=plvl, attrs=attrs, exclude_runes=True)
            cur_base_score = score(cur_base_stats, w)
            if new_score > cur_base_score:
                eval_cur_score = cur_base_score
                eval_delta_score = new_score - cur_base_score
                eval_cur_stats = cur_base_stats
                c.notes.append(
                    f"Поточна річ має вставлені руни ({cur_runes_txt}); порівняно базові стати без рун." if eff_lang == "uk"
                    else f"Equipped item has socketed runes ({cur_runes_txt}); evaluated base stats excluding runes."
                )
            else:
                c.notes.append(
                    f"У поточній речі є руни ({cur_runes_txt}) — їх можна переставити у нову річ." if eff_lang == "uk"
                    else f"Equipped item has socketed runes ({cur_runes_txt})."
                )
        else:
            c.notes.append(
                f"У поточній речі вставлено руни: {cur_runes_txt}." if eff_lang == "uk"
                else f"Equipped item has socketed runes: {cur_runes_txt}."
            )
    if item.runes:
        new_runes_txt = "; ".join(item.runes[:3])
        c.notes.append(
            f"У новій речі вставлено руни: {new_runes_txt}." if eff_lang == "uk"
            else f"New item has socketed runes: {new_runes_txt}."
        )

    rel = eval_delta_score / max(eval_cur_score, 40.0)
    # Account for PoB2 overcap, dynamic max res cap, and penalize big drops on uncapped resistances
    overcap = getattr(analysis, "overcap", None) or {}
    res_caps = getattr(analysis, "res_caps", None) or {}
    res_loss = False
    for k in ("fire_res", "cold_res", "lightning_res"):
        cap = float(res_caps.get(k, RES_CAP))
        cur_r = analysis.res.get(k, cap)
        eff_r = cur_r + overcap.get(k, 0.0)
        loss = eval_cur_stats.get(k, 0) - new_stats.get(k, 0)
        if loss > 0:
            if eff_r >= cap and eff_r - loss < cap:
                res_loss = True
            elif cur_r < cap and loss >= 10:
                res_loss = True

    ms_drop = eval_cur_stats.get("move_speed", 0) - new_stats.get("move_speed", 0)
    ms_loss = c.slot == "Boots" and ms_drop >= 10
    if ms_loss:
        c.notes.append(
            f"Втрата швидкості руху: -{ms_drop:g}% MS." if eff_lang == "uk"
            else f"Movement Speed drop: -{ms_drop:g}% MS."
        )

    normal_downgrade = (
        item.rarity == "Normal"
        and not item.explicits
        and c.current is not None
        and c.current.rarity != "Normal"
        and not c.slot.startswith("Weapon")
    )

    if normal_downgrade:
        raw_verdict = "down"
    elif rel > 0.15 and eval_delta_score >= 8.0 and not res_loss and (not ms_loss or rel > 0.45):
        raw_verdict = "up"
    elif rel < -0.12 or res_loss or (ms_loss and rel < 0.2):
        raw_verdict = "down"
    else:
        raw_verdict = "side"

    # Unique mechanics guard so strong uniques (e.g. Agnar) aren't falsely replaced
    cur_unmod = unmodelled_mods(c.current) if c.current else []
    new_unmod = unmodelled_mods(item)
    if (
        c.current is not None
        and c.current.rarity in ("Unique", "Relic")
        and len(cur_unmod) >= 1
        and item.name != c.current.name
        and (raw_verdict == "up" or (raw_verdict == "side" and eval_delta_score > 0))
    ):
        c.verdict = "check_unique"
        lost_preview = "; ".join(cur_unmod[:3])
        c.notes.append(
            f"Поточний унік ({c.current.name}) має особливі ефекти: {lost_preview}." if eff_lang == "uk"
            else f"Equipped Unique ({c.current.name}) has special mechanics: {lost_preview}."
        )
    elif (
        item.rarity in ("Unique", "Relic")
        and (len(new_unmod) >= 2 or "Grants Skill" in item.properties)
        and raw_verdict == "down"
        and (c.current is None or item.name != c.current.name)
    ):
        c.verdict = "check_unique"
        new_preview = "; ".join(new_unmod[:3])
        c.notes.append(
            f"Унік має особливі ефекти: {new_preview}." if eff_lang == "uk"
            else f"Unique has special mechanics: {new_preview}."
        )
    else:
        c.verdict = raw_verdict

    if c.unmet_requirements and c.verdict == "up":
        c.verdict = "up_unmet"

    return _attach_explanation(c, analysis, eff_lang)


def res_after(c: Comparison, analysis: Analysis | None) -> dict:
    """Character resistances that change if the new item replaces the current one."""
    if analysis is None:
        return {}
    res_caps = getattr(analysis, "res_caps", None) or {}
    out = {}
    for k, _new, _cur, delta in c.diff:
        if not delta or k not in analysis.res or (k == "chaos_res" and analysis.ci):
            continue
        cur = analysis.res[k]
        cap = float(res_caps.get(k, RES_CAP))
        # ponytail: without PoB2 the overcap is unknown, so a capped res may read lower than in game
        raw = cur + analysis.overcap.get(k, 0.0) + delta
        out[k] = min(max(cap, cur), raw)
    return out
