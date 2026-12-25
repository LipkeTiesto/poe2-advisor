"""Official PoE2 trade site integration: search links + rough price estimates."""
from __future__ import annotations

import difflib
import json
import re
import statistics
import threading
import time
import urllib.parse
from dataclasses import dataclass, field

import requests

from .config import USER_AGENT, cache_dir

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
}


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
        for st, ru in zip(state.split(","), rules.split(",")):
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
        return [l["id"] for l in r.json().get("result", []) if l.get("realm") == "poe2"]
    except Exception:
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
        except Exception:
            data = None
    if data is None:
        r = requests.get(f"{BASE}/api/trade2/data/stats", headers=HEADERS, timeout=30)
        data = r.json()
        path.write_text(json.dumps(data), encoding="utf-8")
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
    q = {
        "query": {
            "status": {"option": "online"},
            "stats": stat_groups or [{"type": "and", "filters": []}],
            "filters": {
                "type_filters": {"filters": {"category": {"option": ts.category}}},
                "req_filters": {"filters": {"lvl": {"max": max(1, level)}}},
                "trade_filters": {"filters": {"price": {"max": budget, "option": currency}}},
            },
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


def _build_slot_search(analysis, slot: str) -> TradeSearch | None:
    from .items import SLOT_CATEGORY
    blocked = getattr(analysis, "blocked_slots", {}) or {}
    cat = SLOT_CATEGORY.get(slot)
    if not cat or slot in blocked:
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
    from .items import SLOT_CATEGORY
    norm_slot = slot if slot in SLOT_CATEGORY else str(slot or "").strip().title()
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
    from .items import SLOT_CATEGORY
    out = []
    blocked = getattr(analysis, "blocked_slots", {}) or {}
    for s in spec or []:
        slot = str(s.get("slot", ""))
        norm_slot = slot if slot in SLOT_CATEGORY else slot.title()
        cat = SLOT_CATEGORY.get(norm_slot)
        if not cat or norm_slot in blocked:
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
    "move_speed", "spirit", "life", "es", "total_ele_res",
    "fire_res", "cold_res", "lightning_res", "chaos_res",
    "str", "dex", "int",
)


def price_check_item(item, league: str, fetch_prices: bool = True) -> dict:
    """Estimate market price of an item (Unique/Relic by name, Rare/Magic by key mods at 80% floor)."""
    from .items import ITEM_CLASS_MAP, STAT_LABELS, extract_stats

    lg_name = league or "Standard"
    lg = urllib.parse.quote(lg_name)
    filters_used: list[str] = []
    q: dict = {
        "query": {
            "status": {"option": "online"},
            "filters": {},
        },
        "sort": {"price": "asc"},
    }

    if item.rarity in ("Unique", "Relic") and (item.name or item.base):
        if item.name and item.name != item.base:
            q["query"]["name"] = item.name
        q["query"]["type"] = item.base or item.name
        q["query"]["filters"]["type_filters"] = {"filters": {"rarity": {"option": "unique"}}}
        filters_used.append(f"Unique: {item.title}")
    elif item.rarity in ("Currency", "Gem") or item.item_class in {
        "Stackable Currency", "Augment", "Socketable", "Omen",
        "Skill Gems", "Support Gems", "Meta Gems",
        "Uncut Skill Gems", "Uncut Support Gems", "Uncut Spirit Gems",
        "Map Fragments", "Tablet", "Waystones",
    }:
        type_name = item.base or item.name
        if type_name:
            q["query"]["type"] = type_name
        filters_used.append(f"{item.item_class or item.rarity}: {type_name}")
    else:
        cat = ITEM_CLASS_MAP.get(item.item_class, ([], ""))[1]
        if cat:
            q["query"]["filters"]["type_filters"] = {"filters": {"category": {"option": cat}}}
            filters_used.append(cat)
        st = extract_stats(item)
        stat_filters: list[dict] = []
        has_total_ele = False
        for k in _PRICE_CHECK_STAT_ORDER:
            if len(stat_filters) >= 4:
                break
            if k in ("fire_res", "cold_res", "lightning_res") and has_total_ele:
                continue
            val = st.get(k, 0)
            if not val or val <= 0:
                continue
            sid_key = "ele_res" if k == "total_ele_res" else k
            sid = STAT_IDS.get(sid_key)
            if not sid:
                continue
            floor_val = max(1, int(val * 0.8))
            stat_filters.append({"id": sid, "value": {"min": floor_val}})
            filters_used.append(f"{STAT_LABELS.get(k, k)} ≥{floor_val}")
            if k == "total_ele_res":
                has_total_ele = True
        if stat_filters:
            if len(stat_filters) > 2:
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
    url = fallback
    total = 0
    prices: list[tuple[float, str]] = []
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
                        p = ((res or {}).get("listing") or {}).get("price") or {}
                        if p.get("amount") is not None:
                            prices.append((float(p["amount"]), p.get("currency", "?")))
    except Exception as e:
        error = str(e)[:120]

    min_price = None
    median_price = None
    if error:
        price_text = error
    elif not prices:
        price_text = "—" if total == 0 else "?"
    else:
        by_cur: dict[str, list[float]] = {}
        for a, c in prices:
            by_cur.setdefault(c, []).append(a)
        cur, amounts = max(by_cur.items(), key=lambda kv: len(kv[1]))
        min_price = min(amounts)
        median_price = statistics.median(amounts)
        price_text = f"{min_price:g}–{median_price:g} {cur}"

    return {
        "item_title": item.title,
        "rarity": item.rarity,
        "league": lg_name,
        "total": total,
        "price_text": price_text,
        "min_price": min_price,
        "median_price": median_price,
        "sample_count": len(prices),
        "listings": [{"amount": a, "currency": c} for a, c in prices[:10]],
        "url": url,
        "filters_used": filters_used,
        "error": error,
    }
