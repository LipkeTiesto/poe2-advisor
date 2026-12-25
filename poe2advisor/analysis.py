"""Rule-based analysis of a PoB build: issues, slot scores, blocked slots, keystones, tree overview."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import tree as tree_mod
from .items import GEAR_SLOTS, Item, extract_stats, infer_item_class, score
from .pob import Build

RES_CAP = 75

TWO_HANDED_BLOCKING_CLASSES = {
    "Two Hand Swords", "Two Hand Axes", "Two Hand Maces",
    "Quarterstaves", "Crossbows", "Staves", "Talismans",
}
ONE_HAND_2H_CLASSES = {"Two Hand Swords", "Two Hand Axes", "Two Hand Maces"}

_BLOCK_OTHER_RINGS_RE = re.compile(r"(?:can't|cannot)\s+use\s+other\s+rings", re.I)
_BLOCK_SLOT_RE = re.compile(
    r"(?:can't|cannot)\s+(?:use|equip|wear)\s+(body armour|helmet|gloves|boots|amulet|belt)\b",
    re.I,
)
_WIELD_2H_1H_RE = re.compile(r"wield two-handed axes,?\s*maces and swords in one hand", re.I)

_CANON_SLOT = {
    "body armour": "Body Armour",
    "helmet": "Helmet",
    "gloves": "Gloves",
    "boots": "Boots",
    "amulet": "Amulet",
    "belt": "Belt",
}


@dataclass
class Issue:
    severity: int  # 3 = critical, 2 = important, 1 = minor
    key: str
    params: dict = field(default_factory=dict)


@dataclass
class SlotScore:
    slot: str
    item: Item | None
    score: float
    stats: dict


@dataclass
class Analysis:
    build: Build
    es_based: bool
    issues: list
    slots: list  # SlotScore, sorted weakest first (non-weapon, unblocked)
    weapons: list
    res: dict
    deficits: dict
    tree_info: dict | None
    nearby: list
    blocked_slots: dict = field(default_factory=dict)  # slot -> reason
    ci: bool = False
    keystones: list = field(default_factory=list)
    overcap: dict = field(default_factory=dict)


def detect_blocked_slots(build: Build, keystones: set[str]) -> dict[str, str]:
    """Detect equipment slots disabled by uniques (e.g. Thief's Torment, Bringer of Rain),
    two-handed weapons, or keystones (e.g. Hollow Palm Technique).
    """
    blocked: dict[str, str] = {}
    can_1h_2h = "Giant's Blood" in keystones

    for slot, item in build.items.items():
        if not item:
            continue
        for mod in item.mods:
            if _BLOCK_OTHER_RINGS_RE.search(mod) and slot in ("Ring 1", "Ring 2"):
                for other in ("Ring 1", "Ring 2"):
                    if other != slot:
                        blocked[other] = f"{item.title} (Can't use other Rings)"
            m_slot = _BLOCK_SLOT_RE.search(mod)
            if m_slot:
                target = _CANON_SLOT.get(m_slot.group(1).lower())
                if target and target != slot:
                    blocked[target] = f"{item.title} ({mod})"
            if _WIELD_2H_1H_RE.search(mod):
                can_1h_2h = True

    if "Hollow Palm Technique" in keystones:
        for wslot in ("Weapon 1", "Weapon 2"):
            if not build.items.get(wslot):
                blocked[wslot] = "Hollow Palm Technique (Unarmed)"
    else:
        w1 = build.items.get("Weapon 1")
        if w1 and not build.items.get("Weapon 2"):
            w1_class = w1.item_class or infer_item_class(w1)
            if w1_class in TWO_HANDED_BLOCKING_CLASSES:
                if w1_class in ONE_HAND_2H_CLASSES and can_1h_2h:
                    pass
                elif w1_class == "Talismans" and "Lord of the Wilds" in keystones:
                    pass
                else:
                    blocked["Weapon 2"] = f"{w1.title} (Two-Handed)"

    return blocked


def weights_for(build: Build, deficits: dict, ci: bool = False, no_crit: bool = False) -> dict:
    es_based = ci or (build.stat("EnergyShield") > build.stat("Life") * 1.2)
    w = {
        "life": 0.0 if ci else (0.4 if es_based else 1.0),
        "life_inc": 0.0 if ci else 2.0,
        "es": 1.0 if es_based else 0.3,
        "es_inc": 2.0 if es_based else 0.3,
        "base_es": 0.8 if es_based else 0.15,
        "fire_res": 0.8,
        "cold_res": 0.8,
        "lightning_res": 0.8,
        "chaos_res": 0.0 if ci else 0.6,
        "max_res": 15.0,
        "str": 0.25, "dex": 0.25, "int": 0.25, "accuracy": 0.05, "move_speed": 2.0, "spirit": 0.6,
        "skill_levels": 30.0, "damage_inc": 0.4, "flat_damage": 1.2, "weapon_dps": 1.0, "speed": 1.5,
        "crit": 0.0 if no_crit else 0.4,
        "base_armour": 0.03, "base_evasion": 0.03, "def_inc": 0.3, "block_chance": 1.5,
        "mana": 0.2, "rarity": 0.1, "sustain": 5,
    }
    for k, missing in deficits.items():
        if missing > 0 and k in w:
            w[k] *= 1.6
    return w


def analyze(build: Build) -> Analysis:
    issues: list[Issue] = []

    tinfo, nearby = None, []
    keystones: set[str] = set()
    if build.nodes:
        t = tree_mod.load(build.tree_version)
        if t:
            tinfo = t.describe(build.nodes)
            nearby = t.nearby_unallocated(build.nodes)
            keystones = {n.name for n in tinfo["keystone"]}

    life, es = build.stat("Life"), build.stat("EnergyShield")
    has_ci = ("Chaos Inoculation" in keystones) or (life == 1 and es >= 50)
    has_mom = "Mind Over Matter" in keystones
    has_bm = ("Blood Magic" in keystones) or (
        "Mana" in build.stats and build.stat("Mana") == 0 and life > 0
    )
    has_no_spirit = "Embrace the Night" in keystones
    has_rt = "Resolute Technique" in keystones

    res = {
        "fire_res": build.stat("FireResist"),
        "cold_res": build.stat("ColdResist"),
        "lightning_res": build.stat("LightningResist"),
        "chaos_res": build.stat("ChaosResist"),
    }
    deficits = {k: max(0.0, RES_CAP - v) for k, v in res.items()}
    if has_ci:
        deficits["chaos_res"] = 0.0

    for k in ("fire_res", "cold_res", "lightning_res"):
        if deficits[k] > 0:
            issues.append(Issue(3 if deficits[k] >= 20 else 2, "res_uncapped",
                                {"res": k, "value": res[k], "missing": deficits[k]}))
    if not has_ci and res["chaos_res"] < 0:
        issues.append(Issue(1, "chaos_negative", {"value": res["chaos_res"]}))

    es_based = has_ci or (es > life * 1.2)
    pool = life + es + (build.stat("Mana") if has_mom else 0)
    expected = 30 + build.level * 13
    if pool < expected * 0.75:
        issues.append(Issue(3, "low_pool", {"pool": pool, "expected": expected}))
    elif pool < expected:
        issues.append(Issue(2, "low_pool", {"pool": pool, "expected": expected}))

    if not has_no_spirit and build.stat("SpiritUnreserved") > 30:
        issues.append(Issue(1, "spirit_free", {"value": build.stat("SpiritUnreserved")}))
    if not has_bm and build.stat("ManaUnreserved") and build.stat("ManaCost") and \
            build.stat("ManaCost") > build.stat("ManaUnreserved") * 0.15:
        issues.append(Issue(1, "mana_cost", {"cost": build.stat("ManaCost")}))
    if build.stat("HitChance") and build.stat("HitChance") < 85:
        issues.append(Issue(2, "low_accuracy", {"value": build.stat("HitChance")}))
    for req, have, name in (("ReqStr", "Str", "Strength"), ("ReqDex", "Dex", "Dexterity"), ("ReqInt", "Int", "Intelligence")):
        if build.stat(req) > build.stat(have) > 0:
            issues.append(Issue(3, "attr_missing", {"attr": name, "have": build.stat(have), "need": build.stat(req)}))

    for g in build.skills:
        if g.enabled and g.active and len(g.supports) == 0 and g.slot == "":
            issues.append(Issue(1, "no_supports", {"skill": g.active[0].name}))

    blocked_slots = detect_blocked_slots(build, keystones)
    w = weights_for(build, deficits, ci=has_ci, no_crit=has_rt)
    slots, weapons = [], []
    for s in GEAR_SLOTS:
        if s in blocked_slots:
            continue
        it = build.items.get(s)
        st = extract_stats(it)
        ss = SlotScore(s, it, score(st, w) if it else 0.0, st)
        if s.startswith("Weapon"):
            weapons.append(ss)
        else:
            slots.append(ss)
            if it is None:
                issues.append(Issue(3, "empty_slot", {"slot": s}))
            elif it.rarity in ("Normal", "Magic") and build.level >= 15:
                issues.append(Issue(2, "low_rarity", {"slot": s, "rarity": it.rarity}))
    slots.sort(key=lambda x: x.score)

    issues.sort(key=lambda i: -i.severity)
    overcap = {
        "fire_res": max(0.0, build.stat("FireResistOverCap")),
        "cold_res": max(0.0, build.stat("ColdResistOverCap")),
        "lightning_res": max(0.0, build.stat("LightningResistOverCap")),
    }
    return Analysis(
        build, es_based, issues, slots, weapons, res, deficits, tinfo, nearby,
        blocked_slots=blocked_slots, ci=has_ci, keystones=sorted(keystones), overcap=overcap,
    )
