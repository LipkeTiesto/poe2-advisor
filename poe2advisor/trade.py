"""Official PoE2 trade site integration: search links + smart price estimates."""
from __future__ import annotations

import datetime as dt
import difflib
import json
import logging
import re
import statistics
import threading
import time
import urllib.parse
from dataclasses import dataclass, field

import requests

from . import economy
from .config import USER_AGENT, atomic_write_text, cache_dir

log = logging.getLogger(__name__)

BASE = "https://www.pathofexile.com"
HEADERS = {"User-Agent": USER_AGENT, "Content-Type": "application/json"}

STAT_IDS = {
    "life": "pseudo.pseudo_total_life",
    "es": "pseudo.pseudo_total_energy_shield",
    "fire_res": "pseudo.pseudo_total_fire_resistance",
    "cold_res": "pseudo.pseudo_total_cold_resistance",
    "lightning_res": "pseudo.pseudo_total_lightning_resistance",
    "chaos_res": "pseudo.pseudo_total_chaos_resistance",
    "ele_res": "pseudo.pseudo_total_elemental_resistance",
    "move_speed": "pseudo.pseudo_increased_movement_speed",
    "str": "pseudo.pseudo_total_strength",
    "dex": "pseudo.pseudo_total_dexterity",
    "int": "pseudo.pseudo_total_intelligence",
    "spirit": "explicit.stat_3981240776",
    "attack_speed": "explicit.stat_681332047",
    "cast_speed": "explicit.stat_2891184298",
    "crit": "explicit.stat_587431675",
    "crit_dmg": "explicit.stat_2694482655",
    "spell_damage_inc": "explicit.stat_2974417149",
    "minion_damage_inc": "explicit.stat_1589917703",
    "rarity": "explicit.stat_3917489142",
    "spell_skill_levels": "explicit.stat_124131830",
    "minion_skill_levels": "explicit.stat_2162097452",
    "attack_skill_levels": "explicit.stat_3035140377",
    "skill_levels": "explicit.stat_4283407333",
}

_SKILL_LEVEL_BY_KEYWORD = (
    ("melee", "explicit.stat_9187492"),
    ("projectile", "explicit.stat_1202301673"),
    ("minion", "explicit.stat_2162097452"),
    ("spell", "explicit.stat_124131830"),
    ("attack", "explicit.stat_3035140377"),
    ("all", "explicit.stat_4283407333"),
)

_SKILL_LEVEL_MOD_RE = re.compile(r"^\+?(\d+)\s+to\s+Level\s+of\s+all\s+(.+?)\s+Skills$", re.I)


@dataclass
class TradeSearch:
    slot: str
    category: str
    stats: list  # [(stat_id, label, min)]
    url: str = ""
    total: int = 0
    prices: list = field(default_factory=list)  # [(amount, currency)]
    error: str = ""
    source: str = "rules"  # rules | ai
    equipment_filters: dict = field(default_factory=dict)  # e.g. {"dps": {"min": 200}}

    @property
    def price_text(self) -> str:
        if self.error:
            return self.error
        if not self.prices:
            return "—" if self.total == 0 else "?"
        by_cur: dict[str, list] = {}
        for a, c in self.prices:
            by_cur.setdefault(c, []).append(a)
        cur, amounts = max(by_cur.items(), key=lambda kv: len(kv[1]))
        lo, med = min(amounts), statistics.median(amounts)
        return f"{lo:g}–{med:g} {cur}"


class _Limiter:
    def __init__(self):
        self.lock = threading.Lock()
        self.next_ok = 0.0

    def wait(self, gap: float = 2.2):
        with self.lock:
            now = time.time()
            if now < self.next_ok:
                time.sleep(self.next_ok - now)
            self.next_ok = time.time() + gap

    def backoff(self, seconds: float):
        with self.lock:
            self.next_ok = max(self.next_ok, time.time() + seconds)


_limiter = _Limiter()


def _request(method: str, url: str, **kw) -> requests.Response:
    for _ in range(2):
        _limiter.wait()
        r = requests.request(method, url, headers=HEADERS, timeout=25, **kw)
        if r.status_code == 429:
            _limiter.backoff(float(r.headers.get("Retry-After", 30)))
            continue
        # respect rule state proactively
        state = r.headers.get("X-Rate-Limit-Ip-State", "")
        rules = r.headers.get("X-Rate-Limit-Ip", "")
        for st, ru in zip(state.split(","), rules.split(","), strict=False):
            try:
                hits, period, _ = map(int, st.split(":"))
                maxh, _, _ = map(int, ru.split(":"))
                if hits >= maxh - 1:
                    _limiter.backoff(period)
            except ValueError:
                pass
        return r
    return r


def leagues() -> list[str]:
    try:
        r = requests.get(f"{BASE}/api/trade2/data/leagues", headers=HEADERS, timeout=15)
        return [lg["id"] for lg in r.json().get("result", []) if lg.get("realm") == "poe2"]
    except Exception as exc:
        log.warning("Failed to fetch PoE2 leagues: %s", exc)
        return ["Standard"]


# ------------------------------------------------------------- stat text -> id
_stats_cache: list | None = None


def _norm(t: str) -> str:
    t = t.lower().strip()
    t = re.sub(r"[+-]?\d+(\.\d+)?", "#", t)
    t = t.replace("+#", "#").replace("#%", "#%")
    return re.sub(r"\s+", " ", t)


def _load_stats() -> list:
    global _stats_cache
    if _stats_cache is not None:
        return _stats_cache
    path = cache_dir() / "trade_stats.json"
    data = None
    if path.exists() and time.time() - path.stat().st_mtime < 3 * 86400:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            data = data if data.get("result") else None
        except Exception as exc:
            log.warning("Failed to read cached trade stats %s: %s", path, exc)
            data = None
    if data is None:
        r = requests.get(f"{BASE}/api/trade2/data/stats", headers=HEADERS, timeout=30)
        data = r.json()
        if r.status_code != 200 or not data.get("result"):
            raise RuntimeError(f"Trade stats unavailable (HTTP {r.status_code})")  # never cache an error page
        atomic_write_text(path, json.dumps(data))
    out = []
    for grp in data.get("result", []):
        if grp.get("id") not in ("pseudo", "explicit", "implicit"):
            continue
        for e in grp.get("entries", []):
            out.append((_norm(e["text"]), e["id"], e["text"]))
    _stats_cache = out
    return out


def find_stat_id(text: str) -> tuple[str, str] | None:
    try:
        stats = _load_stats()
    except Exception:
        return None
    n = _norm(text)
    for pref in ("pseudo.", "explicit."):
        for norm, sid, label in stats:
            if norm == n and sid.startswith(pref):
                return sid, label
    names = [s[0] for s in stats]
    m = difflib.get_close_matches(n, names, n=1, cutoff=0.88)
    if m:
        for norm, sid, label in stats:
            if norm == m[0]:
                return sid, label
    return None


# ------------------------------------------------------------- query building
def build_query(ts: TradeSearch, level: int, budget: float, currency: str) -> dict:
    filters = []
    for sid, _label, mn in ts.stats:
        f = {"id": sid}
        if mn:
            f["value"] = {"min": mn}
        filters.append(f)
    stat_groups = []
    if filters:
        if ts.source == "rules" and len(filters) > 2:
            stat_groups.append({"type": "count", "value": {"min": 2}, "filters": filters})
        else:
            stat_groups.append({"type": "and", "filters": filters})
    q_filters: dict = {
        "type_filters": {"filters": {"category": {"option": ts.category}}},
        "req_filters": {"filters": {"lvl": {"max": max(1, level)}}},
        "trade_filters": {"filters": {"price": {"max": budget, "option": currency}}},
    }
    if ts.equipment_filters:
        q_filters["equipment_filters"] = {"filters": dict(ts.equipment_filters)}
    q = {
        "query": {
            "status": {"option": "online"},
            "stats": stat_groups or [{"type": "and", "filters": []}],
            "filters": q_filters,
        },
        "sort": {"price": "asc"},
    }
    return q


def run_search(ts: TradeSearch, league: str, level: int, budget: float, currency: str,
               fetch_prices: bool = True) -> TradeSearch:
    ts.prices.clear()
    ts.error = ""
    q = build_query(ts, level, budget, currency)
    lg = urllib.parse.quote(league)
    fallback = f"{BASE}/trade2/search/poe2/{lg}?q=" + urllib.parse.quote(json.dumps(q, separators=(",", ":")))
    try:
        r = _request("POST", f"{BASE}/api/trade2/search/poe2/{lg}", data=json.dumps(q))
        if r.status_code != 200:
            ts.url = fallback
            try:
                ts.error = r.json().get("error", {}).get("message", f"HTTP {r.status_code}")
            except Exception:
                ts.error = f"HTTP {r.status_code}"
            return ts
        j = r.json()
        ts.total = j.get("total", 0)
        ts.url = f"{BASE}/trade2/search/poe2/{lg}/{j['id']}"
        ids = j.get("result", [])[:10]
        if fetch_prices and ids:
            r2 = _request("GET", f"{BASE}/api/trade2/fetch/{','.join(ids)}?query={j['id']}")
            if r2.status_code == 200:
                for res in r2.json().get("result", []) or []:
                    p = ((res or {}).get("listing") or {}).get("price") or {}
                    if p.get("amount") is not None:
                        ts.prices.append((float(p["amount"]), p.get("currency", "?")))
    except Exception as e:  # network etc.
        ts.url = ts.url or fallback
        ts.error = str(e)[:120]
    return ts


def _build_weapon_search(analysis, slot: str) -> TradeSearch | None:
    from .items import ITEM_CLASS_MAP, extract_stats, infer_item_class

    b = analysis.build
    archetype = getattr(analysis, "archetype", "hybrid")
    w_item = b.items.get(slot)
    w_cls = (w_item.item_class or infer_item_class(w_item)) if w_item else ""
    eq_filters: dict = {}
    stats: list = []

    if slot in ("Weapon 1", "Weapon 1 Swap"):
        if w_cls and w_cls in ITEM_CLASS_MAP:
            cat = ITEM_CLASS_MAP[w_cls][1]
        elif archetype == "minion":
            cat = "weapon.sceptre"
        elif archetype == "spell":
            cat = "weapon.wand"
        else:
            cat = "weapon"

        if archetype == "minion":
            stats.append((STAT_IDS["minion_skill_levels"], "minion_skill_levels", 1))
            stats.append((STAT_IDS["minion_damage_inc"], "minion_damage_inc", max(20, min(80, int(b.level * 0.8)))))
            eq_filters["spirit"] = {"min": 100}
        elif archetype == "spell":
            stats.append((STAT_IDS["spell_skill_levels"], "spell_skill_levels", 1))
            stats.append((STAT_IDS["spell_damage_inc"], "spell_damage_inc", max(20, min(90, int(b.level * 0.9)))))
            stats.append((STAT_IDS["cast_speed"], "cast_speed", 10))
        else:
            cur_dps = extract_stats(w_item, player_level=b.level).get("weapon_dps", 0) if w_item else 0
            min_dps = max(50, int(cur_dps * 1.05)) if cur_dps else max(50, int(b.level * 4))
            eq_filters["dps"] = {"min": min_dps}
        return TradeSearch(slot, cat, stats, equipment_filters=eq_filters)

    # Weapon 2 / Weapon 2 Swap (offhand or dual-wield weapon)
    w1_slot = "Weapon 1 Swap" if slot == "Weapon 2 Swap" else "Weapon 1"
    w1_item = b.items.get(w1_slot)
    w1_cls = (w1_item.item_class or infer_item_class(w1_item)) if w1_item else ""
    if w_cls and w_cls in ITEM_CLASS_MAP:
        cat = ITEM_CLASS_MAP[w_cls][1]
    elif w1_cls == "Bows":
        cat = "armour.quiver"
    elif archetype == "spell":
        cat = "armour.focus"
    else:
        cat = "armour.shield"

    pool_key = "es" if analysis.es_based else "life"
    pool_min = max(20, min(120, int(b.level * (1.4 if analysis.es_based else 0.9))))
    res_min = max(10, min(35, int(b.level * 0.45)))
    if cat == "armour.quiver":
        stats.append((STAT_IDS["life"], "life", max(20, min(80, int(b.level * 0.8)))))
        stats.append((STAT_IDS["attack_speed"], "attack_speed", 8))
        stats.append((STAT_IDS["crit_dmg"], "crit_dmg", 15))
    elif cat == "armour.focus":
        stats.append((STAT_IDS["es"], "es", pool_min))
        stats.append((STAT_IDS["spell_damage_inc"], "spell_damage_inc", max(20, min(80, int(b.level * 0.8)))))
        stats.append((STAT_IDS["cast_speed"], "cast_speed", 10))
    elif cat == "weapon.sceptre":
        stats.append((STAT_IDS["minion_skill_levels"], "minion_skill_levels", 1))
        stats.append((STAT_IDS["minion_damage_inc"], "minion_damage_inc", max(20, min(80, int(b.level * 0.8)))))
        eq_filters["spirit"] = {"min": 100}
    else:
        stats.append((STAT_IDS[pool_key], pool_key, pool_min))
        stats.append((STAT_IDS["ele_res"], "ele_res", res_min))
    return TradeSearch(slot, cat, stats, equipment_filters=eq_filters)


def _build_slot_search(analysis, slot: str) -> TradeSearch | None:
    from .items import SLOT_CATEGORY

    blocked = getattr(analysis, "blocked_slots", {}) or {}
    if slot in blocked:
        return None
    if slot in ("Weapon 1", "Weapon 2", "Weapon 1 Swap", "Weapon 2 Swap"):
        return _build_weapon_search(analysis, slot)
    cat = SLOT_CATEGORY.get(slot)
    if not cat:
        return None
    b = analysis.build
    pool_key = "es" if analysis.es_based else "life"
    pool_min = max(20, min(140, int(b.level * (1.6 if analysis.es_based else 1.1))))
    res_min = max(10, min(40, int(b.level * 0.5)))
    stats = [(STAT_IDS[pool_key], pool_key, pool_min)]
    for k in ("fire_res", "cold_res", "lightning_res"):
        if analysis.deficits.get(k, 0) > 0:
            stats.append((STAT_IDS[k], k, res_min))
    if len(stats) == 1:
        stats.append((STAT_IDS["ele_res"], "ele_res", res_min * 2))
    if slot == "Boots":
        ms_min = 30 if b.level >= 80 else 25 if b.level >= 60 else 15 if b.level >= 30 else 10
        stats.append((STAT_IDS["move_speed"], "move_speed", ms_min))
    return TradeSearch(slot, cat, stats)


def slot_search(analysis, slot: str) -> TradeSearch | None:
    """Build a targeted rule-based trade search for a specific valid, unblocked slot."""
    from .items import ALL_EQUIP_SLOTS

    raw = str(slot or "").strip()
    norm_slot = next((s for s in ALL_EQUIP_SLOTS if s.lower() == raw.lower()), raw.title())
    return _build_slot_search(analysis, norm_slot)


def rule_searches(analysis, count: int = 3) -> list[TradeSearch]:
    """Searches for the weakest gear slots based on build deficits."""
    out = []
    for ss in analysis.slots[:count]:
        ts = _build_slot_search(analysis, ss.slot)
        if ts:
            out.append(ts)
    return out


def ai_searches(spec: list, analysis) -> list[TradeSearch]:
    """Convert AI JSON suggestions [{slot, stats:[{text,min}]}] to TradeSearch objects."""
    from .items import ALL_EQUIP_SLOTS, ITEM_CLASS_MAP, SLOT_CATEGORY, infer_item_class

    out = []
    blocked = getattr(analysis, "blocked_slots", {}) or {}
    for s in spec or []:
        raw_slot = str(s.get("slot", "")).strip()
        norm_slot = next((sl for sl in ALL_EQUIP_SLOTS if sl.lower() == raw_slot.lower()), raw_slot.title())
        if norm_slot in blocked:
            continue
        if norm_slot in ("Weapon 1", "Weapon 2", "Weapon 1 Swap", "Weapon 2 Swap"):
            eq_it = analysis.build.items.get(norm_slot)
            eq_cls = (eq_it.item_class or infer_item_class(eq_it)) if eq_it else ""
            cat = ITEM_CLASS_MAP[eq_cls][1] if eq_cls in ITEM_CLASS_MAP else SLOT_CATEGORY.get(norm_slot.replace(" Swap", ""), "weapon")
        else:
            cat = SLOT_CATEGORY.get(norm_slot)
        if not cat:
            continue
        stats = []
        for st in s.get("stats", [])[:5]:
            found = find_stat_id(str(st.get("text", "")))
            if found:
                mn = st.get("min")
                stats.append((found[0], found[1], float(mn) if isinstance(mn, (int, float)) else None))
        if stats:
            out.append(TradeSearch(norm_slot, cat, stats, source="ai"))
    return out


_PRICE_CHECK_STAT_ORDER = (
    "move_speed", "spirit", "cast_speed", "attack_speed", "crit", "crit_dmg",
    "spell_damage_inc", "minion_damage_inc", "rarity",
    "life", "es", "total_ele_res",
    "fire_res", "cold_res", "lightning_res", "chaos_res",
    "str", "dex", "int",
)


def _match_skill_level_stat(mod: str) -> tuple[str, str, int] | None:
    m = _SKILL_LEVEL_MOD_RE.match(str(mod or "").strip())
    if not m:
        return None
    lvl = int(m.group(1))
    kind_text = m.group(2).strip()
    kind_l = kind_text.lower()
    sid = None
    for kw, mapped_sid in _SKILL_LEVEL_BY_KEYWORD:
        if kw == "all":
            continue
        if kw in kind_l:
            sid = mapped_sid
            break
    if not sid:
        found = find_stat_id(mod)
        if found:
            sid = found[0]
        else:
            sid = STAT_IDS["skill_levels"]
    return sid, f"+{lvl} {kind_text} Skills", lvl


def build_price_check_candidates(item, floor: float = 0.8) -> list[dict]:
    """Generate selectable Price Check filter candidates for Rare/Magic/Normal gear."""
    from .items import STAT_LABELS, extract_stats

    eff_floor = max(0.5, min(1.0, float(floor)))
    st = extract_stats(item)
    candidates: list[dict] = []
    seen_ids: set[str] = set()

    def _add(cid: str, kind: str, field_name: str, label: str, value, auto: bool = False):
        if cid in seen_ids:
            return
        seen_ids.add(cid)
        candidates.append({
            "id": cid,
            "kind": kind,  # stat | equipment | type | misc
            "field": field_name,
            "label": label,
            "value": value,
            "enabled": auto,
        })

    # 1. Weapon DPS equipment filters
    total_dps = float(st.get("weapon_dps") or 0)
    pdps = float(st.get("weapon_pdps") or 0)
    edps = float(st.get("weapon_edps") or 0)
    if total_dps > 0:
        primary = "pdps" if pdps >= total_dps * 0.7 else ("edps" if edps >= total_dps * 0.7 else "dps")
        if pdps > 0:
            fl = max(1, int(pdps * eff_floor))
            _add("eq.pdps", "equipment", "pdps", f"Physical DPS ≥{fl}", {"min": fl}, auto=(primary == "pdps"))
        if edps > 0:
            fl = max(1, int(edps * eff_floor))
            _add("eq.edps", "equipment", "edps", f"Elemental DPS ≥{fl}", {"min": fl}, auto=(primary == "edps"))
        fl = max(1, int(total_dps * eff_floor))
        _add("eq.dps", "equipment", "dps", f"Total DPS ≥{fl}", {"min": fl}, auto=(primary == "dps"))

    # 2. Local Spirit property (sceptres, chest implicits)
    has_local_spirit = False
    if "Spirit" in (item.properties or {}):
        m_sp = re.search(r"\d+", str(item.properties["Spirit"]))
        if m_sp:
            sp_val = int(m_sp.group())
            if sp_val > 0:
                has_local_spirit = True
                fl = max(1, int(sp_val * eff_floor))
                _add("eq.spirit", "equipment", "spirit", f"Spirit ≥{fl}", {"min": fl}, auto=True)

    # 3. +Level of all ... Skills (exact integer floor, high priority)
    for mod in item.mods:
        sk = _match_skill_level_stat(mod)
        if sk:
            sid, lbl, lvl = sk
            _add(f"stat.{sid}", "stat", sid, f"{lbl}", {"min": lvl}, auto=True)

    # 4. Key numeric stats in priority order
    has_total_ele = bool(st.get("total_ele_res", 0) > 0)
    has_local_aps = "Attacks per Second" in (item.properties or {})
    for k in _PRICE_CHECK_STAT_ORDER:
        if k in ("fire_res", "cold_res", "lightning_res") and has_total_ele:
            continue
        if k == "spirit" and has_local_spirit:
            continue
        if k == "attack_speed" and has_local_aps:
            continue
        val = st.get(k, 0)
        if not val or val <= 0:
            continue
        sid_key = "ele_res" if k == "total_ele_res" else k
        sid = STAT_IDS.get(sid_key)
        if not sid:
            continue
        floor_val = max(1, int(val * eff_floor))
        _add(f"stat.{sid}", "stat", sid, f"{STAT_LABELS.get(k, k)} ≥{floor_val}", {"min": floor_val}, auto=True)

    # Cap auto-enabled core filters (stat + equipment) at 4 so searches stay realistic
    auto_count = 0
    for c in candidates:
        if c["kind"] in ("stat", "equipment") and c["enabled"]:
            if auto_count >= 4:
                c["enabled"] = False
            else:
                auto_count += 1

    # 5. Item Level (auto only for Normal crafting bases ilvl >= 80)
    if getattr(item, "item_level", 0) >= 75:
        ilvl = int(item.item_level)
        auto_ilvl = (item.rarity == "Normal" and ilvl >= 80)
        _add("type.ilvl", "type", "ilvl", f"ilvl ≥{ilvl}", {"min": ilvl}, auto=auto_ilvl)

    # 6. Corrupted status filter
    if item.rarity not in ("Currency", "Gem"):
        if item.corrupted:
            _add("misc.corrupted", "misc", "corrupted", "Corrupted", {"option": "true"}, auto=True)
        else:
            _add("misc.corrupted", "misc", "corrupted", "Uncorrupted", {"option": "false"}, auto=False)

    return candidates


def _format_age(indexed_iso: str) -> str:
    if not indexed_iso:
        return ""
    try:
        raw = str(indexed_iso).replace("Z", "+00:00")
        ts = dt.datetime.fromisoformat(raw)
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=dt.UTC)
        secs = max(0.0, (dt.datetime.now(dt.UTC) - ts).total_seconds())
        if secs < 60:
            return "<1m"
        if secs < 3600:
            return f"{int(secs // 60)}m"
        if secs < 86400:
            return f"{int(secs // 3600)}h"
        return f"{int(secs // 86400)}d"
    except Exception:
        return ""


def _median_age_seconds(indexed_list: list[str]) -> str:
    ages: list[tuple[float, str]] = []
    now = dt.datetime.now(dt.UTC)
    for iso in indexed_list:
        if not iso:
            continue
        try:
            ts = dt.datetime.fromisoformat(str(iso))
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=dt.UTC)
            secs = max(0.0, (now - ts).total_seconds())
            ages.append((secs, _format_age(iso)))
        except Exception as exc:
            log.debug("Skipping invalid trade listing timestamp %r: %s", iso, exc)
            continue
    if not ages:
        return ""
    ages.sort(key=lambda x: x[0])
    return ages[len(ages) // 2][1]


def price_check_item(
    item,
    league: str,
    fetch_prices: bool = True,
    floor: float = 0.8,
    selected_filters: list[str] | None = None,
    use_economy: bool = True,
) -> dict:
    """Estimate market price of an item using economy cache or PoE2 Trade API with outlier trimming."""
    from .items import ITEM_CLASS_MAP

    eff_floor = max(0.5, min(1.0, float(floor)))
    lg_name = league or "Standard"
    lg = urllib.parse.quote(lg_name)
    filters_used: list[str] = []
    filter_options: list[dict] = []
    q: dict = {
        "query": {
            "status": {"option": "online"},
            "filters": {},
        },
        "sort": {"price": "asc"},
    }

    is_unique = item.rarity in ("Unique", "Relic") and bool(item.name or item.base)
    is_stackable = item.rarity in ("Currency", "Gem") or item.item_class in {
        "Stackable Currency", "Augment", "Augments", "Socketable", "Omen",
        "Skill Gems", "Support Gems", "Meta Gems",
        "Uncut Skill Gems", "Uncut Support Gems", "Uncut Spirit Gems",
        "Map Fragments", "Tablet", "Waystones",
    }

    if is_unique:
        if item.name and item.name != item.base:
            q["query"]["name"] = item.name
        q["query"]["type"] = item.base or item.name
        q["query"]["filters"]["type_filters"] = {"filters": {"rarity": {"option": "unique"}}}
        filters_used.append(f"Unique: {item.title}")
    elif is_stackable:
        type_name = item.base or item.name
        if type_name:
            q["query"]["type"] = type_name
        filters_used.append(f"{item.item_class or item.rarity}: {type_name}")
    else:
        cat = ITEM_CLASS_MAP.get(item.item_class, ([], ""))[1]
        if cat:
            q["query"]["filters"].setdefault("type_filters", {"filters": {}})["filters"]["category"] = {"option": cat}
            filters_used.append(cat)

        candidates = build_price_check_candidates(item, floor=eff_floor)
        if selected_filters is not None:
            sel_set = {str(x) for x in selected_filters}
            for c in candidates:
                c["enabled"] = c["id"] in sel_set
        filter_options = candidates

        stat_filters: list[dict] = []
        for c in candidates:
            if not c["enabled"]:
                continue
            if c["kind"] == "stat":
                stat_filters.append({"id": c["field"], "value": dict(c["value"])})
                filters_used.append(c["label"])
            elif c["kind"] == "equipment":
                q["query"]["filters"].setdefault("equipment_filters", {"filters": {}})["filters"][c["field"]] = dict(c["value"])
                filters_used.append(c["label"])
            elif c["kind"] == "type":
                q["query"]["filters"].setdefault("type_filters", {"filters": {}})["filters"][c["field"]] = dict(c["value"])
                filters_used.append(c["label"])
            elif c["kind"] == "misc":
                q["query"]["filters"].setdefault("misc_filters", {"filters": {}})["filters"][c["field"]] = dict(c["value"])
                filters_used.append(c["label"])

        if stat_filters:
            if selected_filters is None and len(stat_filters) > 2:
                q["query"]["stats"] = [{
                    "type": "count",
                    "value": {"min": max(1, len(stat_filters) - 1)},
                    "filters": stat_filters,
                }]
            else:
                q["query"]["stats"] = [{"type": "and", "filters": stat_filters}]
        else:
            q["query"]["stats"] = [{"type": "and", "filters": []}]

    fallback = f"{BASE}/trade2/search/poe2/{lg}?q=" + urllib.parse.quote(json.dumps(q, separators=(",", ":")))

    # Instant cached economy rate lookup (Uniques/Currency/Runes/Omens/Fragments)
    if use_economy and selected_filters is None:
        eco_hit = economy.lookup_item(item, lg_name)
        if eco_hit is not None:
            return {
                "item_title": item.title,
                "rarity": item.rarity,
                "league": lg_name,
                "total": 0,
                "price_text": eco_hit["price_text"],
                "min_price": eco_hit["price_ex"],
                "median_price": eco_hit["price_ex"],
                "sample_count": 0,
                "listings": [],
                "url": fallback,
                "filters_used": filters_used,
                "filter_options": [],
                "floor": eff_floor,
                "source": "economy",
                "economy_source": eco_hit["source"],
                "trimmed_count": 0,
                "listing_age": "cached",
                "error": "",
            }

    url = fallback
    total = 0
    raw_listings: list[dict] = []
    seen_accounts: set[str] = set()
    error = ""
    try:
        r = _request("POST", f"{BASE}/api/trade2/search/poe2/{lg}", data=json.dumps(q))
        if r.status_code != 200:
            try:
                error = r.json().get("error", {}).get("message", f"HTTP {r.status_code}")
            except Exception:
                error = f"HTTP {r.status_code}"
        else:
            j = r.json()
            total = int(j.get("total", 0))
            url = f"{BASE}/trade2/search/poe2/{lg}/{j['id']}"
            ids = j.get("result", [])[:10]
            if fetch_prices and ids:
                r2 = _request("GET", f"{BASE}/api/trade2/fetch/{','.join(ids)}?query={j['id']}")
                if r2.status_code == 200:
                    for res in r2.json().get("result", []) or []:
                        listing = (res or {}).get("listing") or {}
                        p = listing.get("price") or {}
                        if p.get("amount") is None:
                            continue
                        acct = str((listing.get("account") or {}).get("name") or "").strip().lower()
                        if acct:
                            if acct in seen_accounts:
                                continue
                            seen_accounts.add(acct)
                        indexed = str(listing.get("indexed") or "")
                        raw_listings.append({
                            "amount": float(p["amount"]),
                            "currency": p.get("currency", "?"),
                            "indexed": indexed,
                            "age": _format_age(indexed),
                        })
    except Exception as e:
        error = str(e)[:120]

    min_price = None
    median_price = None
    trimmed_count = 0
    listing_age = ""
    if error:
        price_text = error
    elif not raw_listings:
        price_text = "—" if total == 0 else "?"
    else:
        by_cur: dict[str, list[dict]] = {}
        for row in raw_listings:
            by_cur.setdefault(row["currency"], []).append(row)
        cur, rows = max(by_cur.items(), key=lambda kv: len(kv[1]))
        amounts = sorted(r["amount"] for r in rows)
        if len(amounts) >= 6:
            drop_n = 2
        elif len(amounts) >= 4:
            drop_n = 1
        else:
            drop_n = 0
        trimmed = amounts[drop_n:]
        trimmed_count = drop_n
        min_price = min(trimmed)
        median_price = statistics.median(trimmed)
        price_text = f"{min_price:g}–{median_price:g} {cur}"
        listing_age = _median_age_seconds([r["indexed"] for r in rows])

    return {
        "item_title": item.title,
        "rarity": item.rarity,
        "league": lg_name,
        "total": total,
        "price_text": price_text,
        "min_price": min_price,
        "median_price": median_price,
        "sample_count": len(raw_listings),
        "listings": [
            {"amount": r["amount"], "currency": r["currency"], "age": r["age"]}
            for r in raw_listings[:10]
        ],
        "url": url,
        "filters_used": filters_used,
        "filter_options": filter_options,
        "floor": eff_floor,
        "source": "trade",
        "economy_source": "",
        "trimmed_count": trimmed_count,
        "listing_age": listing_age,
        "error": error,
    }

