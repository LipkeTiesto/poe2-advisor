"""Rule-based analysis of a PoB build: issues, slot scores, blocked slots, keystones, tree overview."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import tree as tree_mod
from .items import (
    CASTER_WEAPON_CLASSES,
    GEAR_SLOTS,
    MARTIAL_WEAPON_CLASSES,
    WEAPON_SWAP_SLOTS,
    Item,
    empty_sockets,
    extract_stats,
    infer_item_class,
    score,
)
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
    archetype: str = "hybrid"
    blood_magic: bool = False
    mom: bool = False
    pool: float = 0.0  # Life + ES (+ Mana with MoM)
    pool_target: float = 0.0  # rough target for the level
    res_caps: dict = field(default_factory=lambda: {"fire_res": 75.0, "cold_res": 75.0, "lightning_res": 75.0, "chaos_res": 75.0})
    weapon_swap: list = field(default_factory=list)
    tree_stats: list = field(default_factory=list)
    asc_available: list = field(default_factory=list)


_MINION_KEYWORDS = (
    "minion", "skeletal", "skeleton", "zombie", "spectre", "raging spirits",
    "golem", "wolf pack", "summon", "uneart",
)
_ATTACK_SKILL_KEYWORDS = (
    "slam", "strike", "shot", "arrow", "blast", "slash", "cyclone", "spin",
    "cleave", "eviscerate", "perforate", "skewer", "lacerate", "rend", "whirling",
    "dart", "shrapnel", "trap", "lance", "spear", "leap", "charge", "bow",
    "crossbow", "bolt", "grenade", "cobra", "viper", "fang",
)
_ATTACK_CLASSES = {
    "warrior", "titan", "warbringer", "smith", "smith of kitava",
    "duelist", "knight", "master at arms", "ranger", "deadeye", "pathfinder",
    "huntress", "amazon", "ritualist", "mercenary", "witchhunter", "gemling",
    "gemling legionnaire", "tactician", "monk", "invoker", "acolyte",
    "shadow", "assassin", "infiltrator",
}
_SPELL_CLASSES = {
    "sorceress", "stormweaver", "chronomancer",
    "witch", "infernalist", "blood mage", "lich",
}


def detect_archetype(build: Build) -> str:
    """Detect primary build archetype: 'minion', 'attack', 'spell', or 'hybrid'."""
    w1 = build.items.get("Weapon 1")
    w2 = build.items.get("Weapon 2")
    w1_cls = (w1.item_class or infer_item_class(w1)) if w1 else ""
    w2_cls = (w2.item_class or infer_item_class(w2)) if w2 else ""

    if w1_cls == "Sceptres":
        return "minion"
    for g in build.skills:
        if not g.enabled:
            continue
        for gem in g.gems:
            if not gem.enabled:
                continue
            gl = (gem.name or "").lower()
            if any(kw in gl for kw in _MINION_KEYWORDS):
                return "minion"

    if w1_cls in MARTIAL_WEAPON_CLASSES:
        return "attack"
    if w1_cls in CASTER_WEAPON_CLASSES or w2_cls == "Foci":
        return "spell"

    for g in build.skills:
        if not g.enabled:
            continue
        for gem in g.active:
            gl = (gem.name or "").lower()
            if any(kw in gl for kw in _ATTACK_SKILL_KEYWORDS):
                return "attack"

    for cls in (build.ascendancy, build.class_name):
        cl = (cls or "").strip().lower()
        if cl in _ATTACK_CLASSES:
            return "attack"
        if cl in _SPELL_CLASSES:
            return "spell"

    return "hybrid"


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


def weights_for(
    build: Build,
    deficits: dict,
    ci: bool = False,
    no_crit: bool = False,
    archetype: str = "hybrid",
    blood_magic: bool = False,
    mom: bool = False,
) -> dict:
    es_based = ci or (build.stat("EnergyShield") > build.stat("Life") * 1.2)
    req_str = build.stat("ReqStr") > build.stat("Str") > 0
    req_dex = build.stat("ReqDex") > build.stat("Dex") > 0
    req_int = build.stat("ReqInt") > build.stat("Int") > 0
    w = {
        "life": 0.0 if ci else (0.4 if es_based else 1.0),
        "life_inc": 0.0 if ci else 2.0,
        "es": 1.0 if es_based else 0.1,
        "es_inc": 2.0 if es_based else 0.2,
        "base_es": 0.8 if es_based else 0.05,
        "fire_res": 0.8,
        "cold_res": 0.8,
        "lightning_res": 0.8,
        "chaos_res": 0.0 if ci else 0.6,
        "max_res": 15.0,
        "str": 0.5 if req_str else 0.2,
        "dex": 0.5 if req_dex else 0.2,
        "int": 0.5 if req_int else 0.2,
        "accuracy": 0.0 if (no_crit or archetype in ("spell", "minion")) else 0.015,
        "move_speed": 2.8,
        "spirit": 0.6,
        "mana": 0.5 if mom else (0.0 if blood_magic else 0.05),
        "skill_levels": 30.0,
        "attack_skill_levels": 30.0 if archetype in ("attack", "hybrid") else 0.0,
        "spell_skill_levels": 30.0 if archetype in ("spell", "hybrid") else 0.0,
        "minion_skill_levels": 30.0 if archetype in ("minion", "hybrid") else 0.0,
        "weapon_dps": 1.0 if archetype in ("attack", "hybrid") else 0.0,
        "weapon_crit": 0.0 if (no_crit or archetype not in ("attack", "hybrid")) else 12.0,
        "crit": 0.0 if no_crit else 0.4,
        "crit_dmg": 0.0 if no_crit else 1.8,
        "penetration": 1.5,
        "extra_dmg": 3.0,
        "speed": 1.5,
        "attack_speed": 1.5 if archetype in ("attack", "hybrid") else 0.0,
        "cast_speed": 1.5 if archetype in ("spell", "hybrid") else 0.0,
        "damage_inc": 0.4 if archetype != "minion" else 0.15,
        "spell_damage_inc": 0.45 if archetype in ("spell", "hybrid") else 0.0,
        "minion_damage_inc": 0.45 if archetype in ("minion", "hybrid") else 0.0,
        "flat_damage": 1.2 if archetype in ("attack", "hybrid") else 0.3,
        "flat_attack_damage": 1.2 if archetype in ("attack", "hybrid") else 0.0,
        "flat_spell_damage": 1.2 if archetype in ("spell", "hybrid") else 0.0,
        "base_armour": 0.04,
        "base_evasion": 0.04,
        "def_inc": 0.15,
        "block_chance": 1.5,
        "rarity": 0.1,
        "sustain": 2.5,
    }
    for k, missing in deficits.items():
        if missing > 0 and k in w:
            w[k] *= 1.6
    return w


def expected_pool(level: int) -> int:
    """Rough expected Life+ES pool scaling for campaign and endgame levels."""
    lvl = max(1, int(level))
    return 30 + lvl * 13 + max(0, lvl - 65) * 70


def _res_caps(build: Build) -> dict[str, float]:
    """Compute effective maximum resistance caps per element (respects PoB2 *ResistMax and gear +Max Res)."""
    caps: dict[str, float] = {}
    spec = (
        ("fire_res", "FireResist", "FireResistMax", "max_fire_res"),
        ("cold_res", "ColdResist", "ColdResistMax", "max_cold_res"),
        ("lightning_res", "LightningResist", "LightningResistMax", "max_lightning_res"),
        ("chaos_res", "ChaosResist", "ChaosResistMax", "max_chaos_res"),
    )
    for res_key, stat_name, pob_max_key, item_max_key in spec:
        if pob_max_key in build.stats and build.stat(pob_max_key) > 0:
            caps[res_key] = min(90.0, max(75.0, build.stat(pob_max_key)))
        else:
            bonus = sum(
                extract_stats(it).get(item_max_key, 0)
                for slot, it in build.items.items()
                if it and slot not in WEAPON_SWAP_SLOTS
            )
            caps[res_key] = min(90.0, max(float(RES_CAP), float(RES_CAP) + bonus, build.stat(stat_name)))
    return caps


def analyze(build: Build) -> Analysis:
    issues: list[Issue] = []

    tinfo, nearby, tree_stats, asc_available = None, [], [], []
    keystones: set[str] = set()
    t = None
    if build.nodes:
        t = tree_mod.load(build.tree_version)
    elif build.class_name or build.ascendancy:
        t = tree_mod.load(build.tree_version, allow_network=False)
    if t:
        nv = getattr(build, "node_variants", None) or {}
        if build.nodes:
            tinfo = t.describe(
                build.nodes,
                class_name=build.class_name,
                ascendancy=build.ascendancy,
                node_variants=nv,
            )
            tree_stats = t.summarize_stats(
                build.nodes,
                class_name=build.class_name,
                ascendancy=build.ascendancy,
                node_variants=nv,
            )
            keystones = {n.name for n in tinfo["keystone"]}
        nearby = t.nearby_unallocated(
            build.nodes,
            class_name=build.class_name,
            ascendancy=build.ascendancy,
            node_variants=nv,
        )
        asc_available = t.available_ascendancy_nodes(
            build.nodes,
            ascendancy=build.ascendancy,
            class_name=build.class_name,
            node_variants=nv,
        )

    life, es = build.stat("Life"), build.stat("EnergyShield")
    has_ci = ("Chaos Inoculation" in keystones) or (life == 1 and es >= 50)
    has_mom = "Mind Over Matter" in keystones
    has_bm = ("Blood Magic" in keystones) or (
        "Mana" in build.stats and build.stat("Mana") == 0 and life > 0
    )
    has_no_spirit = "Embrace the Night" in keystones
    has_rt = "Resolute Technique" in keystones
    archetype = detect_archetype(build)
    attrs = {"str": build.stat("Str"), "dex": build.stat("Dex"), "int": build.stat("Int")}

    res = {
        "fire_res": build.stat("FireResist"),
        "cold_res": build.stat("ColdResist"),
        "lightning_res": build.stat("LightningResist"),
        "chaos_res": build.stat("ChaosResist"),
    }
    res_caps = _res_caps(build)
    deficits = {k: max(0.0, res_caps[k] - v) for k, v in res.items()}
    if has_ci:
        deficits["chaos_res"] = 0.0

    for k in ("fire_res", "cold_res", "lightning_res"):
        if deficits[k] > 0:
            issues.append(Issue(3 if deficits[k] >= 20 else 2, "res_uncapped",
                                {"res": k, "value": res[k], "missing": deficits[k], "cap": res_caps[k]}))
    if not has_ci and res["chaos_res"] < 0:
        issues.append(Issue(1, "chaos_negative", {"value": res["chaos_res"]}))

    es_based = has_ci or (es > life * 1.2)
    pool = life + es + (build.stat("Mana") if has_mom else 0)
    expected = expected_pool(build.level)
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

    main = build.main_skill
    if main and main.enabled and main.active and main.slot == "":
        sup_cnt = sum(1 for gm in main.supports if gm.enabled)
        if sup_cnt > 0:
            if build.level >= 75 and sup_cnt < 4:
                issues.append(Issue(2, "few_supports", {
                    "skill": main.active[0].name,
                    "have": sup_cnt,
                    "target": 4,
                    "orb": "Greater Jeweller's Orb",
                }))
            elif build.level >= 40 and sup_cnt < 3:
                issues.append(Issue(1, "few_supports", {
                    "skill": main.active[0].name,
                    "have": sup_cnt,
                    "target": 3,
                    "orb": "Lesser Jeweller's Orb",
                }))

    blocked_slots = detect_blocked_slots(build, keystones)
    can_1h_2h = "Giant's Blood" in keystones or any(
        _WIELD_2H_1H_RE.search(m)
        for eq in build.items.values() if eq
        for m in eq.mods
    )
    sw1 = build.items.get("Weapon 1 Swap")
    if sw1 and not build.items.get("Weapon 2 Swap"):
        sw1_cls = sw1.item_class or infer_item_class(sw1)
        if sw1_cls in TWO_HANDED_BLOCKING_CLASSES:
            if sw1_cls in ONE_HAND_2H_CLASSES and can_1h_2h:
                pass
            elif sw1_cls == "Talismans" and "Lord of the Wilds" in keystones:
                pass
            else:
                blocked_slots["Weapon 2 Swap"] = f"{sw1.title} (Two-Handed)"

    w = weights_for(
        build, deficits, ci=has_ci, no_crit=has_rt,
        archetype=archetype, blood_magic=has_bm, mom=has_mom,
    )
    slots, weapons = [], []
    for s in GEAR_SLOTS:
        if s in blocked_slots:
            continue
        it = build.items.get(s)
        st = extract_stats(it, player_level=build.level, attrs=attrs)
        ss = SlotScore(s, it, score(st, w) if it else 0.0, st)
        if it is not None:
            empty_cnt = empty_sockets(it)
            if empty_cnt > 0:
                issues.append(Issue(1, "empty_sockets", {"slot": s, "count": empty_cnt}))
        if s.startswith("Weapon"):
            weapons.append(ss)
        else:
            slots.append(ss)
            if it is None:
                issues.append(Issue(3, "empty_slot", {"slot": s}))
            elif it.rarity in ("Normal", "Magic") and build.level >= 15:
                issues.append(Issue(2, "low_rarity", {"slot": s, "rarity": it.rarity}))
    slots.sort(key=lambda x: x.score)

    weapon_swap: list[SlotScore] = []
    if any(build.items.get(s) for s in WEAPON_SWAP_SLOTS):
        for s in WEAPON_SWAP_SLOTS:
            it = build.items.get(s)
            if s in blocked_slots and it is None:
                continue
            st = extract_stats(it, player_level=build.level, attrs=attrs)
            weapon_swap.append(SlotScore(s, it, score(st, w) if it else 0.0, st))
            if it is not None:
                empty_cnt = empty_sockets(it)
                if empty_cnt > 0:
                    issues.append(Issue(1, "empty_sockets", {"slot": s, "count": empty_cnt}))

    issues.sort(key=lambda i: -i.severity)
    overcap = {
        "fire_res": max(0.0, build.stat("FireResistOverCap")),
        "cold_res": max(0.0, build.stat("ColdResistOverCap")),
        "lightning_res": max(0.0, build.stat("LightningResistOverCap")),
    }
    return Analysis(
        build, es_based, issues, slots, weapons, res, deficits, tinfo, nearby,
        blocked_slots=blocked_slots, ci=has_ci, keystones=sorted(keystones), overcap=overcap,
        archetype=archetype, blood_magic=has_bm, mom=has_mom,
        pool=pool, pool_target=expected, res_caps=res_caps, weapon_swap=weapon_swap,
        tree_stats=tree_stats, asc_available=asc_available,
    )
