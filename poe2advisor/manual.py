"""Manual / in-game character builder: Ctrl+C gear capture + AI screenshot parsing."""
from __future__ import annotations

import json
import logging
import re
from dataclasses import asdict, dataclass, field

from . import config, llm, pob
from .items import ITEM_CLASS_MAP, WEAPON_SWAP_SLOTS, Item, extract_stats, parse_game_item
from .tree import normalize_class_ascendancy

log = logging.getLogger(__name__)

STAT_KEYS = (
    "Life", "EnergyShield", "Mana", "Spirit", "SpiritUnreserved", "CombinedDPS",
    "Armour", "Evasion", "FireResist", "ColdResist", "LightningResist", "ChaosResist",
    "Str", "Dex", "Int",
)


@dataclass
class ManualCharacter:
    name: str = ""
    level: int = 1
    class_name: str = ""
    ascendancy: str = ""
    stats: dict = field(default_factory=dict)
    items: dict = field(default_factory=dict)  # slot -> Item
    skills: list = field(default_factory=list)  # [{"active": str, "level": int, "supports": [str]}]
    nodes: list = field(default_factory=list)  # allocated passive node IDs
    node_variants: dict = field(default_factory=dict)  # node_id -> effect_id
    tree_version: str = ""
    notes: str = ""
    _last_ring: str = "Ring 2"


def _item_level_from_props(it: Item) -> int:
    val = str(it.properties.get("Level", ""))
    m = re.search(r"\d+", val)
    return int(m.group()) if m else 1


def _has_mod(it: Item, pattern: str) -> bool:
    rx = re.compile(pattern, re.I)
    return any(rx.search(m) for m in it.mods)


def equip_item(
    char: ManualCharacter,
    item: Item,
    preferred_slot: str | None = None,
) -> tuple[str, Item] | None:
    """Place an already-parsed gear Item onto ManualCharacter with slot-blocking and ring alternation."""
    slots, _cat = ITEM_CLASS_MAP.get(item.item_class, ([], ""))
    if not slots:
        return None

    blocks_other_rings = _has_mod(item, r"(?:can't|cannot)\s+use\s+other\s+rings")
    blocks_body = _has_mod(item, r"(?:can't|cannot)\s+(?:use|equip|wear)\s+body\s+armour")

    if preferred_slot and (
        preferred_slot in slots
        or (preferred_slot == "Weapon 1 Swap" and "Weapon 1" in slots)
        or (preferred_slot == "Weapon 2 Swap" and ("Weapon 2" in slots or "Weapon 1" in slots))
    ):
        slot = preferred_slot
    elif len(slots) == 1:
        slot = slots[0]
    else:
        # If replacing a ring while a "Can't use other Rings" ring is equipped, replace that ring directly
        blocker = (
            next(
                (s for s in slots if (cur := char.items.get(s)) and _has_mod(cur, r"(?:can't|cannot)\s+use\s+other\s+rings")),
                None,
            )
            if slots == ["Ring 1", "Ring 2"]
            else None
        )
        if blocker:
            slot = blocker
        else:
            # Match identical item already stored -> update in place
            same = next(
                (s for s in slots if (cur := char.items.get(s)) and cur.title == item.title and cur.explicits == item.explicits),
                None,
            )
            if same:
                slot = same
            else:
                empty = next((s for s in slots if s not in char.items), None)
                if empty:
                    slot = empty
                else:
                    # Alternate between Ring 1 / Ring 2 (or Charm slots)
                    if slots == ["Ring 1", "Ring 2"]:
                        slot = "Ring 2" if char._last_ring == "Ring 1" else "Ring 1"
                        char._last_ring = slot
                    else:
                        slot = slots[0]

    char.items[slot] = item
    if blocks_other_rings and slot in ("Ring 1", "Ring 2"):
        for other in ("Ring 1", "Ring 2"):
            if other != slot:
                char.items.pop(other, None)
    if blocks_body:
        char.items.pop("Body Armour", None)
    return (slot, item)


def add_clipboard_item(
    char: ManualCharacter,
    text: str,
    preferred_slot: str | None = None,
) -> tuple[str, Item] | None:
    """Parse an in-game Ctrl+C item or gem and store it on ManualCharacter."""
    it = parse_game_item(text)
    if not it:
        return None

    # Skill / Support / Meta gems
    if it.item_class in ("Skill Gems", "Support Gems", "Meta Gems"):
        gname = it.base or it.name
        if it.item_class == "Support Gems":
            if char.skills:
                sups = char.skills[-1].setdefault("supports", [])
                if gname and gname not in sups:
                    sups.append(gname)
            else:
                char.skills.append({"active": "", "level": _item_level_from_props(it), "supports": [gname]})
        else:
            lvl = _item_level_from_props(it)
            existing = next((s for s in char.skills if s.get("active", "").lower() == gname.lower()), None)
            if existing:
                existing["level"] = lvl
            else:
                char.skills.append({"active": gname, "level": lvl, "supports": []})
        return ("Skill", it)

    return equip_item(char, it, preferred_slot=preferred_slot)


def to_build(char: ManualCharacter) -> pob.Build:
    """Convert ManualCharacter to a pob.Build for analysis, trade, and AI advice."""
    cls_name, asc_name = normalize_class_ascendancy(char.class_name, char.ascendancy)
    b = pob.Build(
        name=char.name or "",
        level=max(1, int(char.level or 1)),
        class_name=cls_name or "Exile",
        ascendancy=asc_name,
        stats={},
        items=dict(char.items),
        main_group_index=1,
        tree_version=char.tree_version or "1_0",
        nodes=[int(n) for n in (char.nodes or []) if str(n).isdigit()],
        node_variants={
            int(k): int(v)
            for k, v in (getattr(char, "node_variants", None) or {}).items()
            if str(k).isdigit() and str(v).isdigit()
        },
        notes=char.notes or "",
    )
    for k, v in (char.stats or {}).items():
        if v is not None and v != "":
            b.stats[k] = str(v)

    primary_items = [it for slot, it in b.items.items() if slot not in WEAPON_SWAP_SLOTS]

    # Estimate missing resistances from equipped gear as a helpful fallback
    has_res = any(k in b.stats for k in ("FireResist", "ColdResist", "LightningResist", "ChaosResist"))
    est_notes = []
    if not has_res and primary_items:
        sums = {"fire_res": 0, "cold_res": 0, "lightning_res": 0, "chaos_res": 0}
        for it in primary_items:
            st = extract_stats(it)
            for k in sums:
                sums[k] += st.get(k, 0)
        b.stats.setdefault("FireResist", str(sums["fire_res"]))
        b.stats.setdefault("ColdResist", str(sums["cold_res"]))
        b.stats.setdefault("LightningResist", str(sums["lightning_res"]))
        b.stats.setdefault("ChaosResist", str(sums["chaos_res"]))
        est_notes.append("Resistances are estimated from equipped items only (no PoE2 campaign penalty or passives applied).")

    if not b.stats.get("Life"):
        item_life = sum(extract_stats(it).get("life", 0) for it in primary_items)
        if item_life:
            b.stats["Life"] = str(50 + b.level * 12 + item_life)
            est_notes.append("Life is roughly estimated (no screenshot stats provided).")

    if est_notes:
        extra = " ".join(est_notes)
        b.notes = (b.notes + "\n" + extra).strip() if b.notes else extra

    for sk in char.skills or []:
        gems = []
        active_name = (sk.get("active") or "").strip()
        if active_name:
            gems.append(pob.Gem(name=active_name, level=int(sk.get("level") or 1), support=False))
        for sup in sk.get("supports") or []:
            sup_name = str(sup).strip()
            if sup_name:
                gems.append(pob.Gem(name=sup_name, level=1, support=True))
        if gems:
            b.skills.append(pob.SkillGroup(gems=gems))
    return b


def save(char: ManualCharacter, path=None) -> None:
    payload = {
        "name": char.name,
        "level": char.level,
        "class_name": char.class_name,
        "ascendancy": char.ascendancy,
        "stats": char.stats,
        "items": {slot: asdict(it) for slot, it in char.items.items()},
        "skills": char.skills,
        "nodes": [int(n) for n in (char.nodes or []) if str(n).isdigit()],
        "node_variants": {
            str(k): int(v)
            for k, v in (getattr(char, "node_variants", None) or {}).items()
            if str(k).isdigit() and str(v).isdigit()
        },
        "tree_version": char.tree_version,
        "notes": char.notes,
        "_last_ring": char._last_ring,
    }
    target = path if path is not None else config.manual_profile_path()
    config.atomic_write_text(target, json.dumps(payload, ensure_ascii=False, indent=2))


def load(path=None) -> ManualCharacter:
    p = path if path is not None else config.manual_profile_path()
    if not p.exists():
        return ManualCharacter()
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        raw_items = data.get("items") or {}
        loaded_items = {}
        for slot, idata in raw_items.items():
            if isinstance(idata, dict):
                loaded_items[slot] = Item(**{k: v for k, v in idata.items() if k in Item.__dataclass_fields__})
        raw_vars = data.get("node_variants") or {}
        node_variants = {
            int(k): int(v)
            for k, v in raw_vars.items()
            if isinstance(raw_vars, dict) and str(k).isdigit() and str(v).isdigit()
        } if isinstance(raw_vars, dict) else {}
        raw_cls = str(data.get("class_name") or "")
        raw_asc = str(data.get("ascendancy") or "")
        cls_name, asc_name = normalize_class_ascendancy(raw_cls, raw_asc)
        return ManualCharacter(
            name=str(data.get("name") or ""),
            level=max(1, int(data.get("level") or 1)),
            class_name=cls_name,
            ascendancy=asc_name,
            stats=dict(data.get("stats") or {}),
            items=loaded_items,
            skills=list(data.get("skills") or []),
            nodes=[int(n) for n in (data.get("nodes") or []) if str(n).isdigit()],
            node_variants=node_variants,
            tree_version=str(data.get("tree_version") or ""),
            notes=str(data.get("notes") or ""),
            _last_ring=str(data.get("_last_ring") or "Ring 2"),
        )
    except Exception as exc:
        log.warning("Failed to load manual character from %s: %s", p, exc)
        return ManualCharacter()


_SCREENSHOT_SYSTEM = (
    "You extract Path of Exile 2 character data from screenshots into strict JSON. "
    "Output ONLY a valid JSON object with no markdown prose or commentary."
)

_SCREENSHOT_PROMPT = """Read this Path of Exile 2 screenshot (Character Sheet `C` or Skills panel `G`).
Extract only values that are clearly visible; use null for anything not shown.
Return strictly this JSON structure:
{
  "name": null,
  "level": null,
  "class_name": null,
  "ascendancy": null,
  "stats": {
    "Life": null,
    "EnergyShield": null,
    "Mana": null,
    "Spirit": null,
    "SpiritUnreserved": null,
    "CombinedDPS": null,
    "Armour": null,
    "Evasion": null,
    "FireResist": null,
    "ColdResist": null,
    "LightningResist": null,
    "ChaosResist": null,
    "Str": null,
    "Dex": null,
    "Int": null
  },
  "skills": [
    {"active": "Skill Name", "level": 1, "supports": ["Support Name"]}
  ]
}
If resistances show e.g. "45% (75%)" use the effective value (45). If only an Ascendancy (e.g. Titan, Stormweaver, Lich) is visible, put it in "ascendancy" (or "class_name"). If no skills are visible return "skills": []."""


def _parse_json_reply(text: str) -> dict:
    s = text.strip()
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", s, re.S)
    if m:
        s = m.group(1)
    else:
        start = s.find("{")
        end = s.rfind("}")
        if start != -1 and end != -1 and end > start:
            s = s[start:end + 1]
    return json.loads(s)


def extract_from_screenshot(settings, image_b64: str, mime: str = "image/png") -> dict:
    """Ask the configured multimodal LLM to extract stats/skills from a PoE2 screenshot."""
    reply = llm.chat(
        settings,
        _SCREENSHOT_SYSTEM,
        [{"role": "user", "content": _SCREENSHOT_PROMPT, "images": [(mime, image_b64)]}],
        timeout=90,
    )
    return _parse_json_reply(reply)


def merge_extracted(char: ManualCharacter, data: dict) -> list[str]:
    """Merge non-null screenshot fields into ManualCharacter. Returns list of updated field names."""
    updated: list[str] = []
    if not isinstance(data, dict):
        return updated
    for field_name in ("name", "class_name", "ascendancy"):
        val = data.get(field_name)
        if isinstance(val, str) and val.strip():
            setattr(char, field_name, val.strip())
            updated.append(field_name)
    if "class_name" in updated or "ascendancy" in updated:
        prev_cls, prev_asc = char.class_name, char.ascendancy
        char.class_name, char.ascendancy = normalize_class_ascendancy(char.class_name, char.ascendancy)
        if char.class_name != prev_cls and "class_name" not in updated:
            updated.append("class_name")
        if char.ascendancy != prev_asc and "ascendancy" not in updated:
            updated.append("ascendancy")
    lvl = data.get("level")
    if isinstance(lvl, (int, float)) and lvl >= 1:
        char.level = int(lvl)
        updated.append("level")
    raw_stats = data.get("stats") or {}
    if isinstance(raw_stats, dict):
        for k in STAT_KEYS:
            v = raw_stats.get(k)
            if isinstance(v, (int, float)):
                char.stats[k] = round(v, 1) if isinstance(v, float) and not v.is_integer() else int(v)
                updated.append(k)
            elif isinstance(v, str):
                m = re.search(r"-?\d+(?:\.\d+)?", v.replace(",", ""))
                if m:
                    num = float(m.group())
                    char.stats[k] = int(num) if num.is_integer() else num
                    updated.append(k)
    raw_skills = data.get("skills")
    if isinstance(raw_skills, list) and raw_skills:
        cleaned = []
        for sk in raw_skills:
            if not isinstance(sk, dict):
                continue
            act = str(sk.get("active") or "").strip()
            if not act:
                continue
            try:
                slvl = int(sk.get("level") or 1)
            except (TypeError, ValueError):
                slvl = 1
            sups = [str(x).strip() for x in (sk.get("supports") or []) if str(x).strip()]
            cleaned.append({"active": act, "level": slvl, "supports": sups})
        if cleaned:
            char.skills = cleaned
            updated.append("skills")
    return updated
