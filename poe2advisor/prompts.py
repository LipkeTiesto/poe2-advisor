"""Prompt construction: turn the parsed build + rule analysis into compact context for the LLM."""
from __future__ import annotations

import json
import logging
import re

from .analysis import Analysis
from .items import STAT_LABELS

log = logging.getLogger(__name__)

LANG_NAMES = {"uk": "Ukrainian (keep in-game terms such as skill, gem, item and stat names in English)",
              "en": "English"}

SYSTEM = """You are an expert Path of Exile 2 build advisor. You receive data exported from \
the player's current character (in-game Ctrl+C/screenshots, Path of Exile OAuth, or Path of Building 2): \
stats, equipped items, skill gems with supports, allocated passives and nearby unallocated notables, plus \
rule-based warnings. Provided character data is the ground truth — trust it over your memory. Your knowledge \
of PoE2 may be outdated (patches change gems, passives and items); if unsure that something exists in the \
current version, say so briefly instead of inventing it. Be concrete and practical: name specific gems, \
supports, notables from the provided list, and item stats. Prioritise by impact per effort/cost. Respect the player's budget. Answer in {language}. \
When you recommend passive tree skills in follow-up chat, end with a single fenced ```json \
block containing `"passives"` (2-5 items, exact English node or variant `name`, `priority` 1-3, \
optional `variant`, and short `reason`)."""

TASK = """Analyse this character and give advice. Use Markdown with these sections:

## 1. Main problems
The 3-5 most important issues, most critical first.
## 2. Skills & supports
What to change in skill gems and supports (swap/add/remove, gem levels), and why.
## 3. Passive tree
Which notables/keystones to take next (prefer the "Nearby unallocated" and "Available Ascendancy passives" lists) and anything worth respeccing.
## 4. Gear: weakest slots
Which slots to upgrade first and exactly what stats to look for.
## 5. Defences & survival
Resistances, life/ES, armour/evasion, recovery.
## 6. Action plan
A short numbered list of steps in priority order (cheap/easy first).

After the Markdown, output ONE fenced ```json block containing ALL THREE:
- `"goals"`: 3-6 prioritized, concrete next steps for the player (in the same language as your answer), with `priority` (1=urgent/first, 2=important, 3=nice-to-have), `category` (`gear`, `skills`, `passives`, `defences`, or `other`), short `title`, short `details`, and optional `slot` (if it relates to a gear slot).
- `"trade"`: trade searches for the 1-3 most important gear upgrades (stat text must be the in-game mod wording with # for numbers; pseudo stats like "+#% total to Fire Resistance", "+# total maximum Life", "+#% total Elemental Resistance" are allowed).
- `"passives"`: 2-5 recommended unallocated notables, keystones, or ascendancy skills in priority order. Use the exact English passive `name` from the tree lists, `priority` (1=first, 2=next, 3=later), optional `variant` (for multi-option Ascendancy skills), and a short `reason` (in the same language as your answer).
Exact shape:
```json
{{"goals": [{{"priority": 1, "category": "gear", "title": "...", "details": "...", "slot": "Boots"}}], "trade": [{{"slot": "Helmet", "reason": "...", "stats": [{{"text": "+# total maximum Life", "min": 60}}]}}], "passives": [{{"name": "Giant's Blood", "priority": 1, "reason": "..."}}, {{"name": "Hulking Form", "priority": 2, "reason": "..."}}]}}
```
Valid slots: Weapon 1, Weapon 2, Helmet, Body Armour, Gloves, Boots, Amulet, Ring 1, Ring 2, Belt. Never suggest blocked slots."""

ISSUE_TEXT = {
    "res_uncapped": "{res} is {value:g}% (cap {cap:g}%, missing {missing:g}%)",
    "chaos_negative": "Chaos resistance is negative ({value:g}%)",
    "low_pool": "Life+ES pool {pool:g} looks low for this level (rough expectation ~{expected:g})",
    "spirit_free": "{value:g} unreserved Spirit — room for another aura/persistent buff",
    "mana_cost": "Main skill mana cost {cost:g} is high relative to unreserved mana",
    "low_accuracy": "Hit chance only {value:g}%",
    "attr_missing": "{attr} {have:g} < required {need:g}",
    "no_supports": "{skill} has no support gems",
    "few_supports": "{skill} has only {have} support gem(s) (target {target}+ via {orb})",
    "empty_sockets": "{slot} has {count} empty rune socket(s)",
    "empty_slot": "{slot} slot is empty",
    "low_rarity": "{slot} is only a {rarity} item",
}

KEY_STATS = ["Life", "EnergyShield", "Mana", "Spirit", "SpiritUnreserved", "TotalEHP",
             "CombinedDPS", "TotalDPS", "FullDPS", "AverageHit", "Speed", "CritChance", "HitChance",
             "Armour", "Evasion", "EvadeChance", "PhysicalDamageReduction", "EffectiveBlockChance",
             "FireResist", "ColdResist", "LightningResist", "ChaosResist",
             "PhysicalMaximumHitTaken", "FireMaximumHitTaken", "ColdMaximumHitTaken",
             "LightningMaximumHitTaken", "ChaosMaximumHitTaken",
             "Str", "ReqStr", "Dex", "ReqDex", "Int", "ReqInt", "ManaCost",
             "LifeRegenRecovery", "EffectiveMovementSpeedMod"]


def issue_line(issue) -> str:
    p = dict(issue.params)
    if "res" in p:
        p["res"] = STAT_LABELS.get(p["res"], p["res"])
        p.setdefault("cap", 75)
    try:
        return ISSUE_TEXT[issue.key].format(**p)
    except Exception:
        return f"{issue.key} {p}"


_DELTA_STATS = (
    "Life", "EnergyShield", "Mana", "Spirit", "SpiritUnreserved", "CombinedDPS",
    "FireResist", "ColdResist", "LightningResist", "ChaosResist",
    "Armour", "Evasion", "Str", "Dex", "Int",
)


def character_snapshot(a: Analysis | None) -> dict | None:
    """Compact serializable snapshot used to detect mid-conversation character changes."""
    if a is None:
        return None
    b = a.build
    stats: dict[str, float] = {}
    for k in _DELTA_STATS:
        if k in b.stats:
            try:
                stats[k] = round(float(b.stats[k]), 1)
            except (TypeError, ValueError):
                pass
    items_map = {
        slot: it.title
        for slot, it in (b.items or {}).items()
        if it is not None
    }
    skills_list = []
    for g in b.skills or []:
        if g.enabled and g.active:
            skills_list.append([g.active[0].name, int(g.active[0].level or 0), len(g.supports)])
    ti = a.tree_info or {}
    return {
        "level": int(b.level or 1),
        "class_name": str(b.class_name or ""),
        "ascendancy": str(b.ascendancy or ""),
        "stats": stats,
        "items": items_map,
        "nodes_count": len(b.nodes or []),
        "keystones": sorted(a.keystones or []),
        "ascendancy_nodes": sorted(n.name for n in (ti.get("ascendancy") or []) if getattr(n, "name", "")),
        "notables": sorted(n.name for n in (ti.get("notable") or []) if getattr(n, "name", "")),
        "tree_stats": [s["text"] for s in (getattr(a, "tree_stats", None) or [])[:15] if isinstance(s, dict) and s.get("text")],
        "skills": skills_list,
    }


def character_delta(prev: dict | None, curr: dict | None) -> str:
    """Return a compact diff summary when character state changed since last AI turn."""
    if not prev or not curr:
        return ""
    changes: list[str] = []
    if curr.get("level") != prev.get("level"):
        changes.append(f"- Level: {prev.get('level')} → {curr.get('level')}")
    if (curr.get("class_name") or "") != (prev.get("class_name") or "") or (curr.get("ascendancy") or "") != (prev.get("ascendancy") or ""):
        p_cls = f"{prev.get('ascendancy')} ({prev.get('class_name')})" if prev.get("ascendancy") and prev.get("class_name") else (prev.get("ascendancy") or prev.get("class_name") or "—")
        c_cls = f"{curr.get('ascendancy')} ({curr.get('class_name')})" if curr.get("ascendancy") and curr.get("class_name") else (curr.get("ascendancy") or curr.get("class_name") or "—")
        changes.append(f"- Class/Ascendancy: {p_cls} → {c_cls}")
    p_stats = prev.get("stats") or {}
    c_stats = curr.get("stats") or {}
    stat_diffs = []
    for k in _DELTA_STATS:
        pv, cv = p_stats.get(k), c_stats.get(k)
        if pv != cv and (pv is not None or cv is not None):
            stat_diffs.append(f"{k}: {pv if pv is not None else '—'} → {cv if cv is not None else '—'}")
    if stat_diffs:
        changes.append("- Stats: " + ", ".join(stat_diffs))

    p_items = prev.get("items") or {}
    c_items = curr.get("items") or {}
    for slot in sorted(set(p_items) | set(c_items)):
        pv, cv = p_items.get(slot), c_items.get(slot)
        if pv != cv:
            changes.append(f"- {slot}: {pv or '(empty)'} → {cv or '(empty)'}")

    nodes_changed = curr.get("nodes_count") != prev.get("nodes_count")
    if nodes_changed:
        changes.append(f"- Passives allocated: {prev.get('nodes_count', 0)} → {curr.get('nodes_count', 0)}")
    if (curr.get("keystones") or []) != (prev.get("keystones") or []):
        old_k = ", ".join(prev.get("keystones") or []) or "none"
        new_k = ", ".join(curr.get("keystones") or []) or "none"
        changes.append(f"- Keystones: {old_k} → {new_k}")

    prev_asc = set(prev.get("ascendancy_nodes") or [])
    curr_asc = set(curr.get("ascendancy_nodes") or [])
    if curr_asc != prev_asc:
        added_asc = sorted(curr_asc - prev_asc)
        removed_asc = sorted(prev_asc - curr_asc)
        if added_asc:
            changes.append("- Ascendancy passives added: " + ", ".join(added_asc))
        if removed_asc:
            changes.append("- Ascendancy passives removed: " + ", ".join(removed_asc))

    prev_not = set(prev.get("notables") or [])
    curr_not = set(curr.get("notables") or [])
    if curr_not != prev_not:
        added_not = sorted(curr_not - prev_not)
        removed_not = sorted(prev_not - curr_not)
        if added_not:
            suffix = f" (+{len(added_not) - 12} more)" if len(added_not) > 12 else ""
            changes.append("- Notables added: " + ", ".join(added_not[:12]) + suffix)
        if removed_not:
            suffix = f" (+{len(removed_not) - 12} more)" if len(removed_not) > 12 else ""
            changes.append("- Notables removed: " + ", ".join(removed_not[:12]) + suffix)

    if (nodes_changed or curr_asc != prev_asc or curr_not != prev_not) and (curr.get("tree_stats") or []) != (prev.get("tree_stats") or []):
        ts = curr.get("tree_stats") or []
        if ts:
            changes.append("- Passive tree bonuses now: " + "; ".join(ts[:12]))

    if (curr.get("skills") or []) != (prev.get("skills") or []):
        sk_txt = ", ".join(f"{n} L{lv} ({sc} sup)" for n, lv, sc in (curr.get("skills") or [])[:6]) or "none"
        changes.append(f"- Skills updated: {sk_txt}")

    if not changes:
        return ""
    return "[Character updated since last message]\n" + "\n".join(changes)


def build_context(a: Analysis, budget: float, currency: str, league: str) -> str:
    b = a.build
    def_type = "Chaos Inoculation (Life=1, Chaos Immune, Energy Shield based)" if a.ci else (
        "Energy Shield based" if a.es_based else "Life based"
    )
    cls_str = (
        f"{b.ascendancy} ({b.class_name})"
        if b.ascendancy and b.class_name and b.ascendancy != b.class_name
        else (b.ascendancy or b.class_name or "Exile")
    )
    name_prefix = f"{b.name} — " if b.name else ""
    L = [f"# Character: {name_prefix}level {b.level} {cls_str}",
         f"League: {league or 'unknown'}; budget for upgrades: {budget:g} {currency}",
         f"Defence type: {def_type}"]
    if a.keystones:
        L.append("Active keystones: " + ", ".join(a.keystones))
    L += ["", "## Character stats"]
    for k in KEY_STATS:
        if k in b.stats:
            try:
                v = float(b.stats[k])
                L.append(f"- {k}: {v:,.1f}".replace(",", " "))
            except ValueError:
                L.append(f"- {k}: {b.stats[k]}")
    if b.full_dps:
        L.append("- Full DPS breakdown: " + "; ".join(f"{n}: {v:,.0f}" for n, v in b.full_dps[:8]))
    L += ["", "## Rule-based warnings"]
    L += [f"- [{'!!!' if i.severity == 3 else '!!' if i.severity == 2 else '!'}] {issue_line(i)}" for i in a.issues] or ["- none"]

    L += ["", "## Skills (active gem + supports)"]
    main = b.main_skill
    for g in b.skills:
        if not g.gems:
            continue
        gems = ", ".join(f"{x.name} L{x.level}{f' Q{x.quality}' if x.quality else ''}{'' if x.enabled else ' (disabled)'}"
                         + (" [support]" if x.support else "") for x in g.gems)
        tag = " <- MAIN SKILL" if g is main else ""
        src = f" (from {g.slot})" if g.slot else ""
        L.append(f"- {'' if g.enabled else '(disabled) '}{gems}{src}{tag}")

    L += ["", "## Equipped items (weakest first by rough rule score)"]
    for ws in a.weapons:
        L.append(f"### {ws.slot}\n{ws.item.to_text() if ws.item else '(empty)'}")
    for ss in a.slots:
        L.append(f"### {ss.slot} (score {ss.score:.0f})\n{ss.item.to_text() if ss.item else '(empty)'}")
    for bslot, reason in a.blocked_slots.items():
        L.append(f"### {bslot} (BLOCKED — {reason}; do NOT suggest equipping or buying anything for this slot)")
    others = [k for k in b.items if k not in {s.slot for s in a.slots + a.weapons} and k not in a.blocked_slots]
    for k in others:
        L.append(f"### {k}\n{b.items[k].to_text()}")

    asc_avail = getattr(a, "asc_available", None) or []
    if a.tree_info or a.nearby or asc_avail:
        L += ["", "## Passive tree"]
        if a.tree_info:
            t = a.tree_info
            asc_small = int(t.get("ascendancy_small") or 0)
            asc_small_txt = f", {asc_small} ascendancy small" if asc_small else ""
            L.append(f"- Allocated: {len(b.nodes)} nodes ({t['small']} small{asc_small_txt}, {t['jewel']} jewel sockets)")
            if t["keystone"]:
                L.append("- Keystones:")
                for n in t["keystone"]:
                    st_txt = f": {' / '.join(n.stats)}" if n.stats else ""
                    L.append(f"  - {n.name}{st_txt}")
            else:
                L.append("- Keystones: none")
            if t["ascendancy"]:
                L.append("- Ascendancy passives:")
                for n in t["ascendancy"]:
                    st_txt = f": {' / '.join(n.stats)}" if n.stats else ""
                    L.append(f"  - {n.name}{st_txt}")
            else:
                L.append("- Ascendancy passives: none")
            L.append("- Notables:")
            for n in t["notable"]:
                st_txt = f": {' / '.join(n.stats)}" if n.stats else ""
                L.append(f"  - {n.name}{st_txt}")
            tree_stats = getattr(a, "tree_stats", None) or []
            if tree_stats:
                L.append("- Total passive tree bonuses: " + "; ".join(s["text"] for s in tree_stats[:20] if isinstance(s, dict) and s.get("text")))
        if a.nearby:
            L.append("- Nearby unallocated notables/keystones (distance in points):")
            for d, n in a.nearby:
                L.append(f"  - [{d}] {n.name}: {' / '.join(n.stats)}")
        if asc_avail:
            L.append("- Available Ascendancy passives (points needed):")
            for d, n in asc_avail:
                L.append(f"  - [{d}] {n.name}: {' / '.join(n.stats)}")
    if b.notes:
        L += ["", "## Player notes", b.notes]
    return "\n".join(L)


def analysis_messages(a: Analysis, budget: float, currency: str, league: str) -> list[dict]:
    return [{"role": "user", "content": build_context(a, budget, currency, league) + "\n\n" + TASK}]


def system_prompt(lang: str) -> str:
    return SYSTEM.format(language=LANG_NAMES.get(lang, "English"))


def compare_prompt(
    a: Analysis | None,
    slot: str,
    new_text: str,
    cur_text: str,
    lang: str,
    item_class: str = "",
) -> list[dict]:
    ctx = build_context(a, 0, "", "") if a else "(no character loaded)"
    cls_hint = f" (Item Class: {item_class})" if item_class else ""
    if not slot:
        q = (
            f"{ctx}\n\n# Question\nThe player pressed Ctrl+C on this item/gem/currency{cls_hint}:\n```\n{new_text}\n```\n"
            "Explain briefly and practically in 3-6 bullet points:\n"
            "1. What this item/gem is for in Path of Exile 2.\n"
            "2. Whether and EXACTLY where/how the player can use it RIGHT NOW on THIS build "
            "(name specific skills, supports, sockets, gear slots, or resist/stat deficits from the data above).\n"
            "3. Finish with a one-line recommendation (Use now / Craft / Save / Sell)."
        )
    else:
        q = (
            f"{ctx}\n\n# Question\nThe player found this item{cls_hint} for slot '{slot}':\n```\n{new_text}\n```\n"
            f"Currently equipped:\n```\n{cur_text or '(empty)'}\n```\n"
            "Is it an upgrade for THIS build? Carefully evaluate special Unique mechanics "
            "(including per-level damage scaling like Agnar, granted skills, crit, penetration, leech), "
            "PoE2 weapon-class skill lock, resist caps, and attribute/level requirements. "
            "Answer in 3-6 short bullet points and finish with a one-line verdict "
            "(Upgrade / Sidegrade / Worse / Keep for craft / Sell)."
        )
    return [{"role": "user", "content": q}]


def extract_structured_all(text: str) -> tuple[str, list, list, list]:
    """Split AI answer into (markdown without json block, trade spec, goals spec, passives spec)."""
    m = list(re.finditer(r"```json\s*(\{.*?\})\s*```", text, re.S))
    if m:
        last = m[-1]
        try:
            parsed = json.loads(last.group(1))
            if isinstance(parsed, dict):
                trade_spec = parsed.get("trade", []) if isinstance(parsed.get("trade"), list) else []
                goals_spec = parsed.get("goals", []) if isinstance(parsed.get("goals"), list) else []
                passives_spec = parsed.get("passives", []) if isinstance(parsed.get("passives"), list) else []
            else:
                trade_spec, goals_spec, passives_spec = [], [], []
        except Exception as exc:
            log.debug("Failed to parse structured JSON block from AI reply: %s", exc)
            trade_spec, goals_spec, passives_spec = [], [], []
        return (text[:last.start()] + text[last.end():]).strip(), trade_spec, goals_spec, passives_spec

    # Fallback: trailing standalone JSON object containing "goals", "trade", or "passives"
    stripped = text.rstrip()
    if stripped.endswith("}"):
        dec = json.JSONDecoder()
        search_from = 0
        found = None
        while True:
            idx = stripped.find("{", search_from)
            if idx == -1:
                break
            try:
                parsed, end_idx = dec.raw_decode(stripped, idx)
                if (
                    end_idx == len(stripped)
                    and isinstance(parsed, dict)
                    and ("goals" in parsed or "trade" in parsed or "passives" in parsed)
                ):
                    found = (idx, parsed)
                    break
            except ValueError:
                pass
            search_from = idx + 1
        if found is not None:
            start_idx, parsed = found
            trade_spec = parsed.get("trade", []) if isinstance(parsed.get("trade"), list) else []
            goals_spec = parsed.get("goals", []) if isinstance(parsed.get("goals"), list) else []
            passives_spec = parsed.get("passives", []) if isinstance(parsed.get("passives"), list) else []
            return stripped[:start_idx].strip(), trade_spec, goals_spec, passives_spec

    return text, [], [], []


def extract_structured_json(text: str) -> tuple[str, list, list]:
    """Split AI answer into (markdown without json block, trade spec list, goals spec list)."""
    md, trade_spec, goals_spec, _passives = extract_structured_all(text)
    return md, trade_spec, goals_spec


def extract_trade_json(text: str) -> tuple[str, list]:
    """Backwards-compatible wrapper returning (markdown without json block, trade spec list)."""
    md, trade_spec, _goals = extract_structured_json(text)
    return md, trade_spec
