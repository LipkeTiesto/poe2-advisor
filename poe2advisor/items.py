"""Item text parsing (PoB raw format and in-game Ctrl+C format) and stat extraction."""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field

SEPARATOR = "--------"

# In-game "Item Class" -> (PoB slot candidates, trade category)
ITEM_CLASS_MAP = {
    "Helmets": (["Helmet"], "armour.helmet"),
    "Body Armours": (["Body Armour"], "armour.chest"),
    "Gloves": (["Gloves"], "armour.gloves"),
    "Boots": (["Boots"], "armour.boots"),
    "Amulets": (["Amulet"], "accessory.amulet"),
    "Rings": (["Ring 1", "Ring 2"], "accessory.ring"),
    "Belts": (["Belt"], "accessory.belt"),
    "Shields": (["Weapon 2"], "armour.shield"),
    "Tower Shields": (["Weapon 2"], "armour.shield"),
    "Crest Shields": (["Weapon 2"], "armour.shield"),
    "Targes": (["Weapon 2"], "armour.shield"),
    "Bucklers": (["Weapon 2"], "armour.buckler"),
    "Foci": (["Weapon 2"], "armour.focus"),
    "Quivers": (["Weapon 2"], "armour.quiver"),
    "Life Flasks": (["Flask 1"], "flask.life"),
    "Mana Flasks": (["Flask 2"], "flask.mana"),
    "Charms": (["Charm 1", "Charm 2", "Charm 3"], "flask.charm"),
    "Jewels": ([], "jewel"),
    "Claws": (["Weapon 1"], "weapon.claw"),
    "Daggers": (["Weapon 1"], "weapon.dagger"),
    "One Hand Swords": (["Weapon 1"], "weapon.onesword"),
    "One Hand Axes": (["Weapon 1"], "weapon.oneaxe"),
    "One Hand Maces": (["Weapon 1"], "weapon.onemace"),
    "Spears": (["Weapon 1"], "weapon.spear"),
    "Flails": (["Weapon 1"], "weapon.flail"),
    "Two Hand Swords": (["Weapon 1"], "weapon.twosword"),
    "Two Hand Axes": (["Weapon 1"], "weapon.twoaxe"),
    "Two Hand Maces": (["Weapon 1"], "weapon.twomace"),
    "Quarterstaves": (["Weapon 1"], "weapon.warstaff"),
    "Talismans": (["Weapon 1"], "weapon.talisman"),
    "Bows": (["Weapon 1"], "weapon.bow"),
    "Crossbows": (["Weapon 1"], "weapon.crossbow"),
    "Traps": (["Weapon 1"], "weapon.trap"),
    "Wands": (["Weapon 1"], "weapon.wand"),
    "Sceptres": (["Weapon 1"], "weapon.sceptre"),
    "Staves": (["Weapon 1"], "weapon.staff"),
}

MARTIAL_WEAPON_CLASSES = {
    "Claws", "Daggers", "One Hand Swords", "One Hand Axes", "One Hand Maces",
    "Spears", "Flails", "Two Hand Swords", "Two Hand Axes", "Two Hand Maces",
    "Quarterstaves", "Talismans", "Bows", "Crossbows", "Traps",
}
CASTER_WEAPON_CLASSES = {"Wands", "Sceptres", "Staves"}
ALL_WEAPON_CLASSES = MARTIAL_WEAPON_CLASSES | CASTER_WEAPON_CLASSES
OFFHAND_CLASSES = {
    "Shields", "Tower Shields", "Crest Shields", "Targes",
    "Bucklers", "Foci", "Quivers",
}
GEM_CLASSES = {"Skill Gems", "Support Gems", "Meta Gems", "Active Skill Gems", "Spirit Gems"}
UNCUT_GEM_CLASSES = {"Uncut Skill Gems", "Uncut Support Gems", "Uncut Spirit Gems"}
AUGMENT_CLASSES = {"Socketable", "Augment", "Augments"}

_WEAPON_FAMILIES = {
    "One Hand Swords": "swords",
    "Two Hand Swords": "swords",
    "One Hand Axes": "axes",
    "Two Hand Axes": "axes",
    "One Hand Maces": "maces",
    "Two Hand Maces": "maces",
    "Bows": "bows",
    "Crossbows": "crossbows",
    "Quarterstaves": "quarterstaves",
    "Spears": "spears",
    "Daggers": "daggers",
    "Claws": "claws",
    "Flails": "flails",
    "Talismans": "talismans",
    "Traps": "traps",
    "Wands": "wands",
    "Staves": "staves",
    "Sceptres": "sceptres",
}


def weapon_family(item_class: str) -> str:
    """Return canonical weapon family name for class-lock comparison."""
    return _WEAPON_FAMILIES.get(item_class, "")


SLOT_CATEGORY = {
    "Weapon 1": "weapon",
    "Weapon 2": "armour.shield",
    "Helmet": "armour.helmet",
    "Body Armour": "armour.chest",
    "Gloves": "armour.gloves",
    "Boots": "armour.boots",
    "Amulet": "accessory.amulet",
    "Ring 1": "accessory.ring",
    "Ring 2": "accessory.ring",
    "Belt": "accessory.belt",
}

GEAR_SLOTS = ["Weapon 1", "Weapon 2", "Helmet", "Body Armour", "Gloves", "Boots",
              "Amulet", "Ring 1", "Ring 2", "Belt"]
WEAPON_SWAP_SLOTS = ["Weapon 1 Swap", "Weapon 2 Swap"]
ALL_EQUIP_SLOTS = GEAR_SLOTS + WEAPON_SWAP_SLOTS

_RANGE_RE = re.compile(r"\(\-?\d+(?:\.\d+)?\-\-?\d+(?:\.\d+)?\)")
_POB_RANGE_RE = re.compile(r"(?<!\d)\((-?\d+(?:\.\d+)?)-(-?\d+(?:\.\d+)?)\)")
_POB_ROLL_RE = re.compile(r"\{range:(\d+(?:\.\d+)?)\}")
_BRACE_RE = re.compile(r"\{[^}]*\}")
_SUFFIX_RE = re.compile(r"\s*\((implicit|rune|enchant|crafted|desecrated|fractured|augmented|unmet)\)\s*$")


@dataclass
class Item:
    rarity: str = ""
    name: str = ""
    base: str = ""
    item_class: str = ""
    item_level: int = 0
    properties: dict = field(default_factory=dict)  # Armour/Evasion/ES/Spirit etc.
    implicits: list = field(default_factory=list)
    explicits: list = field(default_factory=list)
    corrupted: bool = False
    unidentified: bool = False
    requirements: dict = field(default_factory=dict)  # level, str, dex, int, weapon
    tags: list = field(default_factory=list)
    description: list = field(default_factory=list)
    sockets: str = ""
    runes: list = field(default_factory=list)

    @property
    def mods(self) -> list:
        return self.implicits + self.explicits

    @property
    def title(self) -> str:
        if self.name and self.name != self.base:
            return f"{self.name} ({self.base})"
        return self.base or self.name

    def to_text(self) -> str:
        lines = [f"{self.rarity} {self.title}".strip()]
        if self.tags:
            lines.append(", ".join(self.tags))
        if self.properties:
            lines.append(", ".join(f"{k}: {v}" for k, v in self.properties.items()))
        for m in self.implicits:
            lines.append(f"  (implicit) {m}")
        for m in self.explicits:
            lines.append(f"  {m}")
        is_non_gear = (
            self.item_class in GEM_CLASSES | UNCUT_GEM_CLASSES | AUGMENT_CLASSES
            or self.rarity in ("Currency", "Gem")
        )
        if self.description and (is_non_gear or not self.explicits):
            for d in self.description:
                lines.append(f"  {d}")
        if self.unidentified:
            lines.append("  Unidentified")
        if self.corrupted:
            lines.append("  Corrupted")
        return "\n".join(lines)


def socket_count(item: Item | None) -> int:
    """Count rune sockets present in item.sockets."""
    if not item or not item.sockets:
        return 0
    return len(re.findall(r"[SRGBWA]", str(item.sockets)))


def empty_sockets(item: Item | None) -> int:
    """Return number of empty rune sockets on an item."""
    if not item:
        return 0
    return max(0, socket_count(item) - len(item.runes or []))


def _clean_mod(line: str) -> str:
    line = _BRACE_RE.sub("", line)
    line = _RANGE_RE.sub("", line)
    return line.strip()


def _apply_pob_roll(line: str) -> str:
    """Turn PoB's '{range:0.5}+(60-80) to Life' into the rolled value, '+70 to Life'."""
    roll = _POB_ROLL_RE.search(line)
    pos = float(roll.group(1)) if roll else 0.5

    def value(m: re.Match) -> str:
        lo, hi = float(m.group(1)), float(m.group(2))
        val = lo + (hi - lo) * pos
        return f"{val:.2f}".rstrip("0").rstrip(".") if "." in m.group(0) else str(math.floor(val + 0.5))

    return _POB_RANGE_RE.sub(value, line).replace("+-", "-")


_PROP_KEYS = {
    "Armour", "Evasion", "Evasion Rating", "Energy Shield", "Spirit", "Runic Ward",
    "Physical Damage", "Elemental Damage", "Fire Damage", "Cold Damage", "Lightning Damage",
    "Chaos Damage", "Critical Hit Chance", "Attacks per Second", "Block chance",
    "Reload Time", "Level", "Grants Skill", "Stack Size", "Waystone Tier",
    "Waystone Drop Chance", "Monster Pack Size", "Item Rarity", "Area Level",
    "Gem Level", "Quality", "Cost", "Mana Cost", "Life Cost", "Reservation",
    "Cost Multiplier", "Cooldown Time", "Cast Time", "Attack Speed", "Attack Damage",
    "Effectiveness of Added Damage", "Weapon Range", "Supports", "Requires",
    "Radius", "Limited to", "Charm Slots", "Charges", "Duration", "Recovers", "Tier",
}

_PROP_CLASS_MAP = {
    "Two Handed Mace": "Two Hand Maces",
    "Two Hand Mace": "Two Hand Maces",
    "Two Handed Sword": "Two Hand Swords",
    "Two Hand Sword": "Two Hand Swords",
    "Two Handed Axe": "Two Hand Axes",
    "Two Hand Axe": "Two Hand Axes",
    "Quarterstaff": "Quarterstaves",
    "Crossbow": "Crossbows",
    "Staff": "Staves",
    "Talisman": "Talismans",
    "Bow": "Bows",
    "One Handed Mace": "One Hand Maces",
    "One Hand Mace": "One Hand Maces",
    "One Handed Sword": "One Hand Swords",
    "One Hand Sword": "One Hand Swords",
    "One Handed Axe": "One Hand Axes",
    "One Hand Axe": "One Hand Axes",
    "Spear": "Spears",
    "Flail": "Flails",
    "Wand": "Wands",
    "Sceptre": "Sceptres",
    "Dagger": "Daggers",
    "Claw": "Claws",
    "Trap": "Traps",
    "Tower Shield": "Tower Shields",
    "Crest Shield": "Crest Shields",
    "Targe": "Targes",
    "Shield": "Shields",
    "Buckler": "Bucklers",
    "Focus": "Foci",
    "Quiver": "Quivers",
}

_BASE_CLASS_RULES: list[tuple[tuple[str, ...], str]] = [
    (("crossbow",), "Crossbows"),
    (("quarterstaff", "pillar", "crescent staff", "longstaff"), "Quarterstaves"),
    (("great maul", "greathammer", "two-hand mace", "two hand mace", "war maul", "maul"), "Two Hand Maces"),
    (("greatsword", "greatblade", "two-hand sword", "two hand sword", "vampiric longsword",
      "longsword", "bastard sword", "arced blade", "cursed blade", "covetous blade"), "Two Hand Swords"),
    (("greataxe", "great axe", "two-hand axe", "two hand axe", "halberd"), "Two Hand Axes"),
    (("bow",), "Bows"),
    (("staff",), "Staves"),
    (("talisman",), "Talismans"),
    (("tower shield",), "Tower Shields"),
    (("crest shield",), "Crest Shields"),
    (("targe",), "Targes"),
    (("buckler",), "Bucklers"),
    (("shield",), "Shields"),
    (("focus",), "Foci"),
    (("quiver",), "Quivers"),
    (("wand",), "Wands"),
    (("sceptre",), "Sceptres"),
    (("spear",), "Spears"),
    (("flail",), "Flails"),
    (("dagger",), "Daggers"),
    (("claw",), "Claws"),
    (("trap",), "Traps"),
    (("sword", "blade"), "One Hand Swords"),
    (("axe",), "One Hand Axes"),
    (("mace", "club", "hammer"), "One Hand Maces"),
]


def infer_item_class(item: Item) -> str:
    """Infer canonical PoE2 item class from item_class, properties, or base name."""
    if item.item_class in ITEM_CLASS_MAP:
        return item.item_class
    for pk in item.properties:
        if pk in _PROP_CLASS_MAP:
            return _PROP_CLASS_MAP[pk]
    base_l = (item.base or "").lower()
    if base_l:
        for keywords, cls in _BASE_CLASS_RULES:
            if any(kw in base_l for kw in keywords):
                return cls
    return ""


def parse_pob_item(raw: str) -> Item:
    """Parse PoB2's internal item text."""
    lines = [ln.strip() for ln in raw.strip().splitlines() if ln.strip()]
    it = Item()
    if not lines:
        return it
    i = 0
    if lines[0].startswith("Rarity:"):
        it.rarity = lines[0].split(":", 1)[1].strip().title()
        i = 1
    if it.rarity in ("Rare", "Unique", "Relic") and i + 1 < len(lines):
        it.name, it.base = lines[i], lines[i + 1]
        i += 2
    elif i < len(lines):
        it.name = it.base = lines[i]
        i += 1
    implicit_count = None
    mods: list[str] = []
    for line in lines[i:]:
        m = re.match(r"^([A-Za-z ]+):\s*(.*)$", line)
        if m and implicit_count is None:
            key, val = m.group(1), m.group(2)
            if key == "Implicits":
                implicit_count = int(val or 0)
                continue
            if key == "Item Level":
                it.item_level = int(re.sub(r"\D", "", val) or 0)
                continue
            if key in _PROP_KEYS:
                it.properties[key] = val
                continue
            if key == "Sockets":
                it.sockets = val.strip()
                continue
            if key in ("Unique ID", "League", "Base Type Id", "Quality", "LevelReq",
                       "Prefix", "Suffix", "Crafted", "Rune", "Charm Slots", "Selected Variant",
                       "Variant", "Has Alt Variant", "Talisman Tier", "Catalyst", "CatalystQuality",
                       "Radius", "Limited to", "Requires Level"):
                continue
        if line == "Corrupted":
            it.corrupted = True
            continue
        if implicit_count is None:
            continue
        is_rune = "{rune}" in line.lower()
        cleaned = _clean_mod(_apply_pob_roll(line))
        mods.append(cleaned)
        if is_rune and cleaned:
            it.runes.append(cleaned)
    n = implicit_count or 0
    it.implicits = [m for m in mods[:n] if m]
    it.explicits = [m for m in mods[n:] if m]
    if not it.item_class:
        it.item_class = infer_item_class(it)
    return it


_INSTRUCTION_PREFIXES = (
    "right click", "left click", "place into", "shift click",
    "use in", "travel to", "can be socketed", "ctrl+click",
)

_KNOWN_GEM_TAGS = {
    "attack", "spell", "aoe", "melee", "projectile", "slam", "strike", "channelling",
    "persistent", "buff", "aura", "minion", "duration", "physical", "fire", "cold",
    "lightning", "chaos", "nova", "totem", "trap", "mine", "trigger", "meta",
    "warcry", "curse", "mark", "hazard", "travel", "movement", "herald", "companion",
    "shapeshift", "payoff", "combo", "command", "remnant", "grenade", "ammunition",
}

_REQ_KEY_MAP = {
    "level": "level",
    "str": "str", "strength": "str",
    "dex": "dex", "dexterity": "dex",
    "int": "int", "intelligence": "int",
}


def _parse_requirements_sec(sec: list[str], reqs: dict) -> None:
    for line in sec:
        if line.lower().startswith("requirements"):
            rest = line.split(":", 1)[1].strip() if ":" in line else ""
            if rest:
                _parse_req_inline(rest, reqs)
            continue
        clean = _SUFFIX_RE.sub("", line).strip()
        if clean.lower().startswith("requires:"):
            _parse_req_inline(clean.split(":", 1)[1].strip(), reqs)
            continue
        m = re.match(r"^([A-Za-z ]+):\s*(.*)$", clean)
        if m:
            k_low = m.group(1).strip().lower()
            val = m.group(2).strip()
            if k_low in _REQ_KEY_MAP:
                num = re.search(r"\d+", val)
                if num:
                    reqs[_REQ_KEY_MAP[k_low]] = int(num.group())
            elif val:
                reqs["weapon"] = val
        elif clean:
            _parse_req_inline(clean, reqs)


def _parse_req_inline(text: str, reqs: dict) -> None:
    parts = [p.strip() for p in _SUFFIX_RE.sub("", text).split(",") if p.strip()]
    for part in parts:
        p_clean = _SUFFIX_RE.sub("", part).strip()
        m_lvl = re.match(r"^level\s+(\d+)$", p_clean, re.I)
        if m_lvl:
            reqs["level"] = int(m_lvl.group(1))
            continue
        m_attr = re.match(r"^(\d+)\s+(str|strength|dex|dexterity|int|intelligence)$", p_clean, re.I)
        if m_attr:
            reqs[_REQ_KEY_MAP[m_attr.group(2).lower()]] = int(m_attr.group(1))
            continue
        m_attr2 = re.match(r"^(str|strength|dex|dexterity|int|intelligence):?\s*(\d+)$", p_clean, re.I)
        if m_attr2:
            reqs[_REQ_KEY_MAP[m_attr2.group(1).lower()]] = int(m_attr2.group(2))
            continue
        if p_clean and not re.search(r"\d", p_clean):
            reqs["weapon"] = p_clean


def _looks_like_tags_line(line: str, is_gem: bool = False) -> bool:
    if ":" in line:
        return False
    parts = [p.strip() for p in line.split(",") if p.strip()]
    if not parts:
        return False
    if is_gem and all(re.match(r"^[A-Z][A-Za-z -]+$", p) for p in parts):
        return True
    if len(parts) >= 2 and all(re.match(r"^[A-Z][A-Za-z]+$", p) for p in parts):
        if any(p.lower() in _KNOWN_GEM_TAGS for p in parts):
            return True
    return False


_MECHANIC_KEYWORDS_RE = re.compile(
    r"\b(?:can't|cannot|hits?|skills?|attacks?|spells?|damage|leech(?:es|ed|ing)?|"
    r"resistances?|life|mana|energy shield|charges?|freeze|frozen|chill(?:ed)?|"
    r"ignite[sd]?|shock(?:ed)?|poison(?:ed)?|bleed(?:ing)?|crit(?:ical)?|block|"
    r"armour|evasion|spirit|curses?|auras?|minions?|flasks?|charms?|sockets?|"
    r"corrupted|triggers?|gains?|deals?|takes?|recovers?|regenerates?|immune|"
    r"unaffected|penetrates?|converts?|lucky|inevitable|wield|blood|zealot|"
    r"chaos|presence|enemies|allies|speed|cooldown|duration|reservation|"
    r"buildup|immobilisation|accuracy|rarity|movement|attributes?|strength|"
    r"dexterity|intelligence|levels?|increased|reduced|more|less|additional|"
    r"maximum|minimum|stun|blind|maim|cull|impale|overkill|explode|reflect)\b",
    re.I,
)


def _is_flavour_section(sec: list[str]) -> bool:
    joined = " ".join(sec)
    if re.search(r"\d", joined):
        return False
    return _MECHANIC_KEYWORDS_RE.search(joined) is None


_AUGMENT_PREFIX_RE = re.compile(
    r"^(?:Martial|Caster|One[- ]Handed|Two[- ]Handed)?\s*Weapons?:|"
    r"^(?:Armour|Helmets?|Body Armours?|Gloves|Boots|Shields?|Bucklers?|Foci|Quivers?|Wands?|Staves|Sceptres?|Bows?|Crossbows?):\s*"
    r"(?:[+-]\d|\d+%|Adds\b|Gain\b|Regenerate\b)",
    re.I,
)


def parse_game_item(text: str) -> Item | None:
    """Parse text copied in-game with Ctrl+C (or Ctrl+Alt+C)."""
    text = text.replace("\r\n", "\n").strip()
    if "Rarity:" not in text or (SEPARATOR not in text and "Item Class:" not in text):
        return None
    sections = [[ln.strip() for ln in s.strip().split("\n") if ln.strip()] for s in text.split(SEPARATOR)]
    sections = [s for s in sections if s]
    head = sections[0]
    it = Item()
    rest_head = []
    for line in head:
        if line.startswith("Item Class:"):
            it.item_class = line.split(":", 1)[1].strip()
        elif line.startswith("Rarity:"):
            it.rarity = line.split(":", 1)[1].strip().title()
        else:
            rest_head.append(line)
    if len(rest_head) >= 2:
        it.name, it.base = rest_head[0], rest_head[1]
    elif rest_head:
        it.name = it.base = rest_head[0]
    is_gem = (it.rarity == "Gem") or (it.item_class in GEM_CLASSES)
    is_augment = it.item_class in AUGMENT_CLASSES
    for sec in sections[1:]:
        first = sec[0]
        if first.startswith("Requirements"):
            _parse_requirements_sec(sec, it.requirements)
            continue
        if first.startswith("Sockets:"):
            it.sockets = first.split(":", 1)[1].strip()
            continue
        if first.startswith("Note:"):
            continue
        if first.startswith("Item Level:"):
            it.item_level = int(re.sub(r"\D", "", first) or 0)
            continue
        if all(ln in ("Corrupted", "Unidentified", "Mirrored", "Sanctified") for ln in sec):
            if "Corrupted" in sec:
                it.corrupted = True
            if "Unidentified" in sec:
                it.unidentified = True
            continue
        if len(sec) == 1 and _looks_like_tags_line(sec[0], is_gem=is_gem):
            it.tags.extend(p.strip() for p in sec[0].split(",") if p.strip())
            continue
        has_augment_effect = is_augment or any(_AUGMENT_PREFIX_RE.match(ln) for ln in sec)
        prop_like = sum(1 for ln in sec if re.match(r"^[A-Za-z ]+: ", ln))
        if (
            not has_augment_effect
            and prop_like
            and prop_like >= len(sec) - 1
            and not any(_SUFFIX_RE.search(ln) and "implicit" in ln for ln in sec)
        ):
            for ln in sec:
                m = re.match(r"^([A-Za-z ]+): (.*)$", ln)
                if m:
                    key, val = m.group(1), _SUFFIX_RE.sub("", m.group(2)).strip()
                    if key == "Requires":
                        _parse_req_inline(val, it.requirements)
                        it.properties[key] = val
                    elif key in _PROP_KEYS | {"Quality", "Item Class"}:
                        it.properties[key] = val
                elif _looks_like_tags_line(ln, is_gem=is_gem):
                    it.tags.extend(p.strip() for p in ln.split(",") if p.strip())
            continue
        if it.rarity in ("Unique", "Relic") and it.explicits and _is_flavour_section(sec):
            it.description.extend(sec)
            continue
        for ln in sec:
            if ln.startswith("{"):
                continue  # Ctrl+Alt+C affix headers
            if ln == "Corrupted":
                it.corrupted = True
                continue
            if ln == "Unidentified":
                it.unidentified = True
                continue
            if ln.lower().startswith(_INSTRUCTION_PREFIXES):
                it.description.append(ln)
                continue
            tag = _SUFFIX_RE.search(ln)
            clean = _clean_mod(_SUFFIX_RE.sub("", ln))
            if not clean:
                continue
            if tag and tag.group(1) in ("implicit", "enchant", "rune"):
                it.implicits.append(clean)
                if tag.group(1) == "rune":
                    it.runes.append(clean)
            else:
                it.explicits.append(clean)
    if not it.item_class:
        it.item_class = infer_item_class(it)
    return it


# ---------------------------------------------------------------- stat extraction
_STAT_PATTERNS: list[tuple[re.Pattern, callable]] = []

_PER_LEVEL_DMG_RE = re.compile(
    r"^(?:Hits with this Weapon have|Adds)\s+(\d+)\s+to\s+(\d+)\s+(?:Added\s+)?(Physical|Fire|Cold|Lightning|Chaos)\s+Damage\s+per\s+(?:Player\s+)?Level$",
    re.I,
)
_PER_ATTR_DMG_RE = re.compile(
    r"^(?:Hits with this Weapon have|Adds)\s+(\d+)\s+to\s+(\d+)\s+(?:Added\s+)?(Physical|Fire|Cold|Lightning|Chaos)\s+Damage(?:\s+to\s+Attacks)?\s+per\s+(\d+)\s+(Strength|Dexterity|Intelligence)$",
    re.I,
)

_LOCAL_WEP_PHYS_INC_RE = re.compile(r"^(\d+)% increased Physical Damage$", re.I)
_LOCAL_WEP_FLAT_RE = re.compile(r"^Adds (\d+) to (\d+) (?:Physical|Fire|Cold|Lightning|Chaos) Damage$", re.I)
_LOCAL_WEP_APS_RE = re.compile(r"^(\d+)% increased Attack Speed$", re.I)
_LOCAL_ARM_INC_RE = re.compile(
    r"^(\d+)% increased (?:Armour|Evasion Rating|Energy Shield|Armour and Evasion|Armour and Energy Shield|Evasion and Energy Shield)$",
    re.I,
)
_LOCAL_ARM_FLAT_RE = re.compile(r"^\+?(\d+) to (?:Armour|Evasion Rating)$", re.I)
_LOCAL_ES_FLAT_RE = re.compile(r"^([+-]?\d+) to maximum Energy Shield$", re.I)

_TRIVIAL_MOD_RE = re.compile(
    r"Light Radius|reduced Attribute Requirements|reduced Requirements|Durability",
    re.I,
)


def _p(rx):
    def deco(fn):
        _STAT_PATTERNS.append((re.compile(rx, re.I), fn))
        return fn
    return deco


def _add(d, k, v):
    d[k] = d.get(k, 0) + v


@_p(r"^([+-]?\d+) to maximum Life$")
def _(d, m): _add(d, "life", int(m[1]))


@_p(r"^(\d+)% increased maximum Life$")
def _(d, m): _add(d, "life_inc", int(m[1]))


@_p(r"^([+-]?\d+)% increased maximum Energy Shield$")
def _(d, m): _add(d, "es_inc", int(m[1]))


@_p(r"^([+-]?\d+) to maximum Mana$")
def _(d, m): _add(d, "mana", int(m[1]))


@_p(r"^([+-]?\d+) to maximum Energy Shield$")
def _(d, m): _add(d, "es", int(m[1]))


@_p(r"^([+-]?\d+)% to Maximum (Fire|Cold|Lightning|Chaos|all Elemental) Resistances?$")
def _(d, m):
    val = int(m[1])
    kind = m[2].lower()
    _add(d, "max_res", val)
    if kind == "all elemental":
        for e in ("fire", "cold", "lightning"):
            _add(d, f"max_{e}_res", val)
    else:
        _add(d, f"max_{kind}_res", val)


@_p(r"^([+-]?\d+)% to (Fire|Cold|Lightning|Chaos) Resistance$")
def _(d, m): _add(d, m[2].lower() + "_res", int(m[1]))


@_p(r"^([+-]?\d+)% to (Fire|Cold|Lightning) and (Fire|Cold|Lightning) Resistances$")
def _(d, m):
    _add(d, m[2].lower() + "_res", int(m[1]))
    _add(d, m[3].lower() + "_res", int(m[1]))


@_p(r"^([+-]?\d+)% to all Elemental Resistances$")
def _(d, m):
    for e in ("fire", "cold", "lightning"):
        _add(d, e + "_res", int(m[1]))


@_p(r"^([+-]?\d+) to (Strength|Dexterity|Intelligence)$")
def _(d, m): _add(d, m[2].lower()[:3], int(m[1]))


@_p(r"^([+-]?\d+) to (Strength|Dexterity|Intelligence) and (Strength|Dexterity|Intelligence)$")
def _(d, m):
    _add(d, m[2].lower()[:3], int(m[1]))
    _add(d, m[3].lower()[:3], int(m[1]))


@_p(r"^([+-]?\d+) to all Attributes$")
def _(d, m):
    for a in ("str", "dex", "int"):
        _add(d, a, int(m[1]))


@_p(r"^(\d+)% increased Movement Speed$")
def _(d, m): _add(d, "move_speed", int(m[1]))


@_p(r"^([+-]?\d+) to (?:maximum )?Spirit$")
def _(d, m): _add(d, "spirit", int(m[1]))


_ATTACK_SKILL_WORDS = (
    "attack", "melee", "projectile", "bow", "crossbow",
    "sword", "axe", "mace", "spear", "dagger", "claw", "quarterstaff", "trap",
)


@_p(r"^\+?(\d+) to Level of all (.+) Skills$")
def _(d, m):
    kind = m[2].lower()
    if "minion" in kind:
        _add(d, "minion_skill_levels", int(m[1]))
    elif "spell" in kind:
        _add(d, "spell_skill_levels", int(m[1]))
    elif any(w in kind for w in _ATTACK_SKILL_WORDS):
        _add(d, "attack_skill_levels", int(m[1]))
    else:
        _add(d, "skill_levels", int(m[1]))


@_p(r"^([+-]?\d+) to Accuracy Rating$")
def _(d, m): _add(d, "accuracy", int(m[1]))


@_p(r"^\+?(\d+) to (Armour|Evasion Rating)$")
def _(d, m): _add(d, "armour" if m[2] == "Armour" else "evasion", int(m[1]))


@_p(r"^(\d+)% increased (Armour|Evasion Rating|Energy Shield|Armour and Evasion|Armour and Energy Shield|Evasion and Energy Shield)$")
def _(d, m): _add(d, "def_inc", int(m[1]))


@_p(r"^(\d+)% increased Attack Speed$")
def _(d, m): _add(d, "attack_speed", int(m[1]))


@_p(r"^(\d+)% increased Cast Speed$")
def _(d, m): _add(d, "cast_speed", int(m[1]))


@_p(r"^(\d+)% increased (?:Skill|Attack and Cast) Speed$")
def _(d, m): _add(d, "speed", int(m[1]))


@_p(r"^Minions deal (\d+)% increased Damage$")
def _(d, m): _add(d, "minion_damage_inc", int(m[1]))


@_p(r"^(\d+)% increased (.+ )?Damage$")
def _(d, m):
    kind = (m[2] or "").lower()
    if "spell" in kind:
        _add(d, "spell_damage_inc", int(m[1]))
    elif "minion" in kind:
        _add(d, "minion_damage_inc", int(m[1]))
    else:
        _add(d, "damage_inc", int(m[1]))


@_p(r"^Adds (\d+) to (\d+) (Physical|Fire|Cold|Lightning|Chaos) Damage to Spells$")
def _(d, m): _add(d, "flat_spell_damage", (int(m[1]) + int(m[2])) / 2)


@_p(r"^Adds (\d+) to (\d+) (Physical|Fire|Cold|Lightning|Chaos) Damage to Attacks$")
def _(d, m): _add(d, "flat_attack_damage", (int(m[1]) + int(m[2])) / 2)


@_p(r"^Adds (\d+) to (\d+) (Physical|Fire|Cold|Lightning|Chaos) Damage$")
def _(d, m): _add(d, "flat_damage", (int(m[1]) + int(m[2])) / 2)


@_p(r"^\+?(\d+(?:\.\d+)?)% to Critical Damage Bonus$")
def _(d, m): _add(d, "crit_dmg", float(m[1]))


@_p(r"^(\d+)% increased Critical (Hit Chance|Damage Bonus)")
def _(d, m): _add(d, "crit", int(m[1]))


@_p(r"^(?:Hits with this Weapon )?Penetrates?\s+(\d+)%\s+(?:Fire|Cold|Lightning|Elemental|Chaos)\s+Resistance(?:\b.*)?$")
def _(d, m): _add(d, "penetration", int(m[1]))


@_p(r"^Gain (\d+)% of (?:.+ )?Damage as Extra (?:Fire|Cold|Lightning|Physical|Chaos) Damage$")
def _(d, m): _add(d, "extra_dmg", int(m[1]))


@_p(r"^([+-]?\d+)% increased Rarity of Items found$")
def _(d, m): _add(d, "rarity", int(m[1]))


@_p(r"^Gain (\d+) (Life|Mana) per enemy (?:killed|hit\b.*)$|^Leeches .+$|^(?:Regenerate\s+)?(\d+(?:\.\d+)?)\s+Life(?:\s+Regeneration)?\s+per\s+second$")
def _(d, m): _add(d, "sustain", 1)


def _local_prop_flags(item: Item) -> tuple[bool, bool, bool, bool]:
    has_wep_dmg = any(
        k in item.properties
        for k in ("Physical Damage", "Elemental Damage", "Fire Damage", "Cold Damage", "Lightning Damage", "Chaos Damage")
    )
    has_wep_aps = "Attacks per Second" in item.properties
    has_armour_prop = any(
        k in item.properties
        for k in ("Armour", "Evasion", "Evasion Rating", "Energy Shield")
    )
    has_es_prop = "Energy Shield" in item.properties
    return has_wep_dmg, has_wep_aps, has_armour_prop, has_es_prop


def _is_skipped_local_mod(mod: str, flags: tuple[bool, bool, bool, bool]) -> bool:
    has_wep_dmg, has_wep_aps, has_armour_prop, has_es_prop = flags
    if has_wep_dmg and (_LOCAL_WEP_PHYS_INC_RE.match(mod) or _LOCAL_WEP_FLAT_RE.match(mod)):
        return True
    if has_wep_aps and _LOCAL_WEP_APS_RE.match(mod):
        return True
    if has_armour_prop and (_LOCAL_ARM_INC_RE.match(mod) or _LOCAL_ARM_FLAT_RE.match(mod)):
        return True
    if has_es_prop and _LOCAL_ES_FLAT_RE.match(mod):
        return True
    return False


def _parse_damage_range(val: str) -> float:
    pairs = re.findall(r"(\d+)\s*-\s*(\d+)", str(val))
    return sum((int(a) + int(b)) / 2.0 for a, b in pairs)


def extract_stats(
    item: Item | None,
    player_level: int = 0,
    attrs: dict | None = None,
    exclude_runes: bool = False,
) -> dict:
    d: dict = {}
    if not item:
        return d
    flags = _local_prop_flags(item)
    aps = 1.0
    if "Attacks per Second" in item.properties:
        num = re.search(r"\d+(?:\.\d+)?", str(item.properties["Attacks per Second"]))
        if num:
            aps = float(num.group())
    scaled_pdps = 0.0
    scaled_edps = 0.0
    scaled_cdps = 0.0
    skip_runes = Counter(item.runes) if (exclude_runes and item.runes) else None

    for mod in item.mods:
        if skip_runes and skip_runes.get(mod, 0) > 0:
            skip_runes[mod] -= 1
            continue
        m_lvl = _PER_LEVEL_DMG_RE.match(mod)
        if m_lvl:
            avg = (int(m_lvl[1]) + int(m_lvl[2])) / 2.0
            _add(d, "flat_dmg_per_level", avg)
            if player_level > 0:
                dt = m_lvl[3].lower()
                add_dps = avg * player_level * aps
                if dt == "physical":
                    scaled_pdps += add_dps
                elif dt == "chaos":
                    scaled_cdps += add_dps
                else:
                    scaled_edps += add_dps
            continue
        m_attr = _PER_ATTR_DMG_RE.match(mod)
        if m_attr:
            avg = (int(m_attr[1]) + int(m_attr[2])) / 2.0
            if attrs:
                ak = m_attr[5].lower()[:3]
                step = max(1, int(m_attr[4]))
                aval = attrs.get(ak, 0) or 0
                if aval > 0:
                    stacks = int(aval // step)
                    dt = m_attr[3].lower()
                    add_dps = avg * stacks * aps
                    if dt == "physical":
                        scaled_pdps += add_dps
                    elif dt == "chaos":
                        scaled_cdps += add_dps
                    else:
                        scaled_edps += add_dps
            continue
        if _is_skipped_local_mod(mod, flags):
            continue
        for rx, fn in _STAT_PATTERNS:
            m = rx.match(mod)
            if m:
                fn(d, m)
                break
    for key, name in (("Armour", "base_armour"), ("Evasion Rating", "base_evasion"),
                      ("Evasion", "base_evasion"), ("Energy Shield", "base_es")):
        if key in item.properties:
            num = re.search(r"\d+", str(item.properties[key]))
            if num:
                d[name] = d.get(name, 0) + int(num.group())
    if "Spirit" in item.properties:
        num = re.search(r"\d+", str(item.properties["Spirit"]))
        if num:
            _add(d, "spirit", int(num.group()))
    if "Block chance" in item.properties:
        num = re.search(r"\d+", str(item.properties["Block chance"]))
        if num:
            d["block_chance"] = int(num.group())
    if "Critical Hit Chance" in item.properties:
        num = re.search(r"\d+(?:\.\d+)?", str(item.properties["Critical Hit Chance"]))
        if num:
            d["weapon_crit"] = float(num.group())
    pdps = (_parse_damage_range(item.properties["Physical Damage"]) * aps if "Physical Damage" in item.properties else 0.0) + scaled_pdps
    edps = sum(
        _parse_damage_range(item.properties[k]) * aps
        for k in ("Elemental Damage", "Fire Damage", "Cold Damage", "Lightning Damage")
        if k in item.properties
    ) + scaled_edps
    cdps = (_parse_damage_range(item.properties["Chaos Damage"]) * aps if "Chaos Damage" in item.properties else 0.0) + scaled_cdps
    if pdps > 0:
        d["weapon_pdps"] = round(pdps, 1)
    if edps > 0:
        d["weapon_edps"] = round(edps, 1)
    total_wdps = pdps + edps + cdps
    if total_wdps > 0:
        d["weapon_dps"] = round(total_wdps, 1)
    d["total_ele_res"] = d.get("fire_res", 0) + d.get("cold_res", 0) + d.get("lightning_res", 0)
    return d


def unmodelled_mods(item: Item | None) -> list[str]:
    """Return meaningful mods/features on an item that the numeric scorer does not model."""
    if not item:
        return []
    flags = _local_prop_flags(item)
    out: list[str] = []
    for mod in item.mods:
        if not mod or _TRIVIAL_MOD_RE.search(mod):
            continue
        if _PER_LEVEL_DMG_RE.match(mod) or _PER_ATTR_DMG_RE.match(mod):
            continue
        if _is_skipped_local_mod(mod, flags):
            continue
        if any(rx.match(mod) for rx, _fn in _STAT_PATTERNS):
            continue
        out.append(mod)
    if item.rarity in ("Unique", "Relic") and item.properties.get("Grants Skill"):
        out.append(f"Grants Skill: {item.properties['Grants Skill']}")
    return out


STAT_LABELS = {
    "life": "Life", "life_inc": "% Life", "mana": "Mana", "es": "Energy Shield", "es_inc": "% ES",
    "fire_res": "Fire Res", "cold_res": "Cold Res", "lightning_res": "Lightning Res",
    "chaos_res": "Chaos Res", "max_res": "+Max Res", "total_ele_res": "Total Ele Res",
    "str": "Str", "dex": "Dex", "int": "Int", "accuracy": "Accuracy",
    "move_speed": "Move Speed", "spirit": "Spirit",
    "skill_levels": "+Skill Levels", "attack_skill_levels": "+Attack Skill Levels",
    "spell_skill_levels": "+Spell Skill Levels", "minion_skill_levels": "+Minion Skill Levels",
    "armour": "Armour (flat)", "evasion": "Evasion (flat)", "def_inc": "% Defences",
    "speed": "% Skill Speed", "attack_speed": "% Attack Speed", "cast_speed": "% Cast Speed",
    "damage_inc": "% Damage", "spell_damage_inc": "% Spell Damage", "minion_damage_inc": "% Minion Damage",
    "flat_damage": "Flat Damage (avg)", "flat_attack_damage": "Flat Attack Dmg", "flat_spell_damage": "Flat Spell Dmg",
    "crit": "% Crit Chance", "crit_dmg": "+Crit Damage %", "penetration": "% Penetration",
    "extra_dmg": "% Gain as Extra", "rarity": "% Rarity",
    "base_armour": "Armour", "base_evasion": "Evasion", "base_es": "ES (base)",
    "sustain": "Sustain mods",
    "weapon_dps": "Weapon DPS", "weapon_pdps": "Physical DPS", "weapon_edps": "Elemental DPS",
    "weapon_crit": "Base Crit %", "block_chance": "Block %",
}


def score(stats: dict, weights: dict) -> float:
    return sum(stats.get(k, 0) * w for k, w in weights.items())
