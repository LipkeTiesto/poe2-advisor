"""Item text parsing (PoB raw format and in-game Ctrl+C format) and stat extraction."""
from __future__ import annotations

import re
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
    "Wands": (["Weapon 1"], "weapon.wand"),
    "Sceptres": (["Weapon 1"], "weapon.sceptre"),
    "Staves": (["Weapon 1"], "weapon.staff"),
}

SLOT_CATEGORY = {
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

_RANGE_RE = re.compile(r"\(\-?\d+(?:\.\d+)?\-\-?\d+(?:\.\d+)?\)")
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
        if self.properties:
            lines.append(", ".join(f"{k}: {v}" for k, v in self.properties.items()))
        for m in self.implicits:
            lines.append(f"  (implicit) {m}")
        for m in self.explicits:
            lines.append(f"  {m}")
        if self.corrupted:
            lines.append("  Corrupted")
        return "\n".join(lines)


def _clean_mod(line: str) -> str:
    line = _BRACE_RE.sub("", line)
    line = _RANGE_RE.sub("", line)
    return line.strip()


_PROP_KEYS = {"Armour", "Evasion", "Evasion Rating", "Energy Shield", "Spirit", "Runic Ward",
              "Physical Damage", "Elemental Damage", "Chaos Damage", "Critical Hit Chance",
              "Attacks per Second", "Block chance", "Reload Time", "Level"}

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
    "Shield": "Shields",
    "Buckler": "Bucklers",
    "Focus": "Foci",
    "Quiver": "Quivers",
}

_BASE_CLASS_RULES: list[tuple[tuple[str, ...], str]] = [
    (("crossbow",), "Crossbows"),
    (("quarterstaff", "pillar", "crescent staff", "longstaff"), "Quarterstaves"),
    (("great maul", "greathammer", "two-hand mace", "two hand mace", "war maul", "maul"), "Two Hand Maces"),
    (("greatsword", "greatblade", "two-hand sword", "two hand sword"), "Two Hand Swords"),
    (("greataxe", "great axe", "two-hand axe", "two hand axe", "halberd"), "Two Hand Axes"),
    (("bow",), "Bows"),
    (("staff",), "Staves"),
    (("talisman",), "Talismans"),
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
    lines = [l.strip() for l in raw.strip().splitlines() if l.strip()]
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
            if key in ("Unique ID", "League", "Base Type Id", "Quality", "Sockets", "LevelReq",
                       "Prefix", "Suffix", "Crafted", "Rune", "Charm Slots", "Selected Variant",
                       "Variant", "Has Alt Variant", "Talisman Tier", "Catalyst", "CatalystQuality",
                       "Radius", "Limited to", "Requires Level"):
                continue
        if line == "Corrupted":
            it.corrupted = True
            continue
        if implicit_count is None:
            continue
        mods.append(_clean_mod(line))
    n = implicit_count or 0
    it.implicits = [m for m in mods[:n] if m]
    it.explicits = [m for m in mods[n:] if m]
    if not it.item_class:
        it.item_class = infer_item_class(it)
    return it


def parse_game_item(text: str) -> Item | None:
    """Parse text copied in-game with Ctrl+C (or Ctrl+Alt+C)."""
    text = text.replace("\r\n", "\n").strip()
    if "Rarity:" not in text or SEPARATOR not in text:
        return None
    sections = [[l.strip() for l in s.strip().split("\n") if l.strip()] for s in text.split(SEPARATOR)]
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
    for sec in sections[1:]:
        first = sec[0]
        if first.startswith("Requirements") or first.startswith("Sockets:") or first.startswith("Note:"):
            continue
        if first.startswith("Item Level:"):
            it.item_level = int(re.sub(r"\D", "", first) or 0)
            continue
        if all(l in ("Corrupted", "Unidentified", "Mirrored", "Sanctified") for l in sec):
            it.corrupted = "Corrupted" in sec
            continue
        prop_like = sum(1 for l in sec if re.match(r"^[A-Za-z ]+: ", l))
        if prop_like and prop_like >= len(sec) - 1 and not any(_SUFFIX_RE.search(l) and "implicit" in l for l in sec):
            for l in sec:
                m = re.match(r"^([A-Za-z ]+): (.*)$", l)
                if m and m.group(1) in _PROP_KEYS | {"Quality", "Item Class"}:
                    it.properties[m.group(1)] = _SUFFIX_RE.sub("", m.group(2))
            continue
        for l in sec:
            if l.startswith("{"):
                continue  # Ctrl+Alt+C affix headers
            if l == "Corrupted":
                it.corrupted = True
                continue
            tag = _SUFFIX_RE.search(l)
            clean = _clean_mod(_SUFFIX_RE.sub("", l))
            if not clean:
                continue
            if tag and tag.group(1) in ("implicit", "enchant", "rune"):
                it.implicits.append(clean)
            else:
                it.explicits.append(clean)
    return it


# ---------------------------------------------------------------- stat extraction
_STAT_PATTERNS: list[tuple[re.Pattern, callable]] = []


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


@_p(r"^([+-]?\d+)% to Maximum (?:Fire|Cold|Lightning|Chaos|all Elemental) Resistances?$")
def _(d, m): _add(d, "max_res", int(m[1]))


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


@_p(r"^\+?(\d+) to Level of all (.+) Skills$")
def _(d, m): _add(d, "skill_levels", int(m[1]))


@_p(r"^([+-]?\d+) to Accuracy Rating$")
def _(d, m): _add(d, "accuracy", int(m[1]))


@_p(r"^\+?(\d+) to (Armour|Evasion Rating)$")
def _(d, m): _add(d, "armour" if m[2] == "Armour" else "evasion", int(m[1]))


@_p(r"^(\d+)% increased (Armour|Evasion Rating|Energy Shield|Armour and Evasion|Armour and Energy Shield|Evasion and Energy Shield)$")
def _(d, m): _add(d, "def_inc", int(m[1]))


@_p(r"^(\d+)% increased (?:Attack|Cast|Skill|Attack and Cast) Speed$")
def _(d, m): _add(d, "speed", int(m[1]))


@_p(r"^(\d+)% increased (.+ )?Damage$")
def _(d, m): _add(d, "damage_inc", int(m[1]))


@_p(r"^Adds (\d+) to (\d+) (Physical|Fire|Cold|Lightning|Chaos) Damage")
def _(d, m): _add(d, "flat_damage", (int(m[1]) + int(m[2])) / 2)


@_p(r"^(\d+)% increased Critical (Hit Chance|Damage Bonus)")
def _(d, m): _add(d, "crit", int(m[1]))


@_p(r"^([+-]?\d+)% increased Rarity of Items found$")
def _(d, m): _add(d, "rarity", int(m[1]))


@_p(r"^Gain (\d+) (Life|Mana) per enemy (?:killed|hit\b.*)$|^Leeches .+$|^(?:Regenerate\s+)?(\d+(?:\.\d+)?)\s+Life(?:\s+Regeneration)?\s+per\s+second$")
def _(d, m): _add(d, "sustain", 1)


def _parse_damage_range(val: str) -> float:
    pairs = re.findall(r"(\d+)\s*-\s*(\d+)", str(val))
    return sum((int(a) + int(b)) / 2.0 for a, b in pairs)


def extract_stats(item: Item | None) -> dict:
    d: dict = {}
    if not item:
        return d
    for mod in item.mods:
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
    aps = 1.0
    if "Attacks per Second" in item.properties:
        num = re.search(r"\d+(?:\.\d+)?", str(item.properties["Attacks per Second"]))
        if num:
            aps = float(num.group())
    pdps = _parse_damage_range(item.properties["Physical Damage"]) * aps if "Physical Damage" in item.properties else 0.0
    edps = _parse_damage_range(item.properties["Elemental Damage"]) * aps if "Elemental Damage" in item.properties else 0.0
    cdps = _parse_damage_range(item.properties["Chaos Damage"]) * aps if "Chaos Damage" in item.properties else 0.0
    if pdps > 0:
        d["weapon_pdps"] = round(pdps, 1)
    if edps > 0:
        d["weapon_edps"] = round(edps, 1)
    total_wdps = pdps + edps + cdps
    if total_wdps > 0:
        d["weapon_dps"] = round(total_wdps, 1)
    d["total_ele_res"] = d.get("fire_res", 0) + d.get("cold_res", 0) + d.get("lightning_res", 0)
    return d


STAT_LABELS = {
    "life": "Life", "life_inc": "% Life", "mana": "Mana", "es": "Energy Shield", "es_inc": "% ES",
    "fire_res": "Fire Res", "cold_res": "Cold Res", "lightning_res": "Lightning Res",
    "chaos_res": "Chaos Res", "max_res": "+Max Res", "total_ele_res": "Total Ele Res",
    "str": "Str", "dex": "Dex", "int": "Int", "accuracy": "Accuracy",
    "move_speed": "Move Speed", "spirit": "Spirit", "skill_levels": "+Skill Levels",
    "armour": "Armour (flat)", "evasion": "Evasion (flat)", "def_inc": "% Defences",
    "speed": "% Attack/Cast Speed", "damage_inc": "% Damage", "flat_damage": "Flat Damage (avg)",
    "crit": "% Crit", "rarity": "% Rarity", "base_armour": "Armour", "base_evasion": "Evasion",
    "base_es": "ES (base)", "sustain": "Sustain mods",
    "weapon_dps": "Weapon DPS", "weapon_pdps": "Physical DPS", "weapon_edps": "Elemental DPS",
    "weapon_crit": "Base Crit %", "block_chance": "Block %",
}


def score(stats: dict, weights: dict) -> float:
    return sum(stats.get(k, 0) * w for k, w in weights.items())
