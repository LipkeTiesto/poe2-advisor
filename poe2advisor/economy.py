"""Cached PoE2 economy rates (poe2scout primary, poe.ninja fallback)."""
from __future__ import annotations

import json
import logging
import re
import time
import urllib.parse

import requests

from . import config

log = logging.getLogger(__name__)

CACHE_TTL = 1800  # 30 minutes
POE2SCOUT_URL = "https://api.poe2scout.com/poe2/Leagues/{league}/Items"
POE_NINJA_URL = "https://poe.ninja/poe2/api/economy/exchange/current/overview"
POE_NINJA_TYPES = ("Currency", "Fragments", "Runes", "SoulCores", "Omens", "Essences")

_ECONOMY_CLASSES = {
    "Stackable Currency",
    "Augment",
    "Augments",
    "Socketable",
    "Omen",
    "Map Fragments",
    "Tablet",
    "Waystones",
    "Delirium",
    "Breach",
    "Essence",
    "Runes",
    "Soul Cores",
}

_MEM_CACHE: dict[str, dict] = {}


def _slug(league: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(league or "Standard").strip().lower()).strip("_") or "standard"


def clear_cache() -> None:
    """Clear in-memory economy cache (primarily for tests)."""
    _MEM_CACHE.clear()


def _parse_poe2scout_payload(data) -> tuple[dict[str, dict], float]:
    rows = data if isinstance(data, list) else (data.get("items") if isinstance(data, dict) else [])
    index: dict[str, dict] = {}
    divine_ex = 0.0
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        name = str(row.get("name") or row.get("Name") or row.get("text") or row.get("Text") or "").strip()
        price = row.get("currentPrice")
        if price is None:
            price = row.get("CurrentPrice")
        if not name or price is None:
            continue
        try:
            price_ex = float(price)
        except (TypeError, ValueError):
            continue
        if price_ex <= 0:
            continue
        cat = str(row.get("categoryApiId") or row.get("CategoryApiId") or row.get("type") or row.get("Type") or "")
        key = name.lower()
        index[key] = {"price_ex": price_ex, "name": name, "category": cat}
        text_name = str(row.get("text") or row.get("Text") or "").strip().lower()
        if text_name and text_name not in index:
            index[text_name] = {"price_ex": price_ex, "name": name, "category": cat}
        if key == "divine orb" or text_name == "divine orb":
            divine_ex = price_ex
    return index, divine_ex


def _fetch_poe2scout(league: str) -> dict | None:
    url = POE2SCOUT_URL.format(league=urllib.parse.quote(league or "Standard", safe=""))
    try:
        r = requests.get(url, headers={"User-Agent": config.USER_AGENT}, timeout=12)
        if r.status_code != 200:
            return None
        index, divine_ex = _parse_poe2scout_payload(r.json())
        if not index:
            return None
        return {
            "league": league,
            "source": "poe2scout",
            "updated_at": time.time(),
            "divine_ex": divine_ex,
            "items": index,
        }
    except Exception as exc:
        log.warning("poe2scout fetch failed for %s: %s", league, exc)
        return None


def _parse_poe_ninja_payload(data: dict, cat: str) -> tuple[dict[str, dict], float]:
    items_meta: dict[str, str] = {}
    for entry in data.get("items") or []:
        if not isinstance(entry, dict):
            continue
        eid = str(entry.get("id") or "")
        ename = str(entry.get("name") or "").strip()
        if eid and ename:
            items_meta[eid] = ename

    # Prices come in the "primary" currency (now divine), the app counts in exalted.
    core = data.get("core") or {}
    to_ex = 1.0
    if core.get("primary") not in (None, "exalted"):
        try:
            to_ex = float(core["rates"]["exalted"])
        except (KeyError, TypeError, ValueError):
            return {}, 0.0  # unknown unit: no price is better than a wrong one

    index: dict[str, dict] = {}
    divine_ex = 0.0
    for line in data.get("lines") or []:
        if not isinstance(line, dict):
            continue
        name = str(
            line.get("currencyTypeName")
            or line.get("name")
            or items_meta.get(str(line.get("id") or ""), "")
        ).strip()
        val = line.get("primaryValue")
        if val is None:
            val = line.get("chaosEquivalent")
        if val is None:
            val = line.get("exaltedValue")
        if not name or val is None:
            continue
        try:
            price = float(val) * to_ex
        except (TypeError, ValueError):
            continue
        if price <= 0:
            continue
        key = name.lower()
        index[key] = {"price_ex": price, "name": name, "category": cat}
        if key == "divine orb":
            divine_ex = price
    return index, divine_ex


def _fetch_poe_ninja(league: str) -> dict | None:
    merged: dict[str, dict] = {}
    divine_ex = 0.0
    for cat in POE_NINJA_TYPES:
        try:
            r = requests.get(
                POE_NINJA_URL,
                params={"league": league or "Standard", "type": cat},
                headers={"User-Agent": config.USER_AGENT},
                timeout=12,
            )
            if r.status_code != 200:
                continue
            part, div = _parse_poe_ninja_payload(r.json(), cat)
            merged.update(part)
            if div > 0:
                divine_ex = div
        except Exception as exc:
            log.warning("poe.ninja fetch failed for %s/%s: %s", league, cat, exc)
            continue
    if not merged:
        return None
    return {
        "league": league,
        "source": "poe.ninja",
        "updated_at": time.time(),
        "divine_ex": divine_ex,
        "items": merged,
    }


def load_rates(league: str) -> dict | None:
    lg = str(league or "Standard").strip() or "Standard"
    slug = _slug(lg)
    now = time.time()

    mem = _MEM_CACHE.get(slug)
    if mem and (now - float(mem.get("updated_at") or 0)) < CACHE_TTL:
        return mem

    path = config.cache_dir() / f"economy_{slug}.json"
    if path.exists():
        try:
            disk = json.loads(path.read_text(encoding="utf-8"))
            if (
                isinstance(disk, dict)
                and isinstance(disk.get("items"), dict)
                and (now - float(disk.get("updated_at") or 0)) < CACHE_TTL
            ):
                _MEM_CACHE[slug] = disk
                return disk
        except Exception as exc:
            log.warning("Failed to read economy cache %s: %s", path, exc)

    fresh = _fetch_poe2scout(lg) or _fetch_poe_ninja(lg)
    if fresh:
        _MEM_CACHE[slug] = fresh
        try:
            config.atomic_write_text(path, json.dumps(fresh, ensure_ascii=False))
        except Exception as exc:
            log.warning("Failed to write economy cache %s: %s", path, exc)
        return fresh
    return None


def is_eligible(item) -> bool:
    if not item:
        return False
    if item.rarity in ("Unique", "Relic", "Currency"):
        return True
    if item.item_class in _ECONOMY_CLASSES:
        return True
    return False


def _num(x: float) -> str:
    return f"{x:.0f}" if x >= 100 else f"{x:.3g}"


def format_price(price_ex: float, divine_ex: float = 0.0) -> str:
    if divine_ex > 0 and price_ex >= divine_ex:
        return f"~{_num(price_ex / divine_ex)} divine ({_num(price_ex)} exalted)"
    return f"~{_num(price_ex)} exalted"


def lookup_item(item, league: str) -> dict | None:
    """Return cached economy quote for eligible Uniques/Currency/Runes/Omens/Fragments, else None."""
    if not is_eligible(item):
        return None
    rates = load_rates(league)
    if not rates or not isinstance(rates.get("items"), dict):
        return None
    idx = rates["items"]
    candidates = []
    if item.name:
        candidates.append(item.name.strip().lower())
    if item.base and item.base.strip().lower() not in candidates:
        candidates.append(item.base.strip().lower())
    hit = None
    for key in candidates:
        if key in idx:
            hit = idx[key]
            break
    if not hit:
        return None
    price_ex = float(hit["price_ex"])
    divine_ex = float(rates.get("divine_ex") or 0.0)
    return {
        "price_ex": price_ex,
        "price_text": format_price(price_ex, divine_ex),
        "source": str(rates.get("source") or "poe2scout"),
        "updated_at": float(rates.get("updated_at") or 0.0),
        "divine_ex": divine_ex,
    }
