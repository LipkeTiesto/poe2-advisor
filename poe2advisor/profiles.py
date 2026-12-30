"""Multi-character profiles and per-profile persistent chat history storage."""
from __future__ import annotations

import contextlib
import json
import logging
import shutil
import uuid
from dataclasses import asdict
from pathlib import Path

from . import config, pob
from .items import Item

log = logging.getLogger(__name__)

DEFAULT_ID = "default"
MAX_CHAT_MESSAGES = 40


def _index_path() -> Path:
    return config._path().parent / "profiles.json"


def _profiles_dir() -> Path:
    return config._path().parent / "profiles"


def profile_paths(profile_id: str) -> tuple[Path, Path, Path]:
    """Return (manual_path, goals_path, chat_path) for the given profile ID."""
    if not profile_id or profile_id == DEFAULT_ID:
        return config.manual_profile_path(), config.goals_path(), config.chat_path()
    base = _profiles_dir() / profile_id
    return base / "manual.json", base / "goals.json", base / "chat.json"


def build_snapshot_path(profile_id: str) -> Path:
    """Return path to the persisted PoB2/OAuth build snapshot for the given profile ID."""
    if not profile_id or profile_id == DEFAULT_ID:
        return config._path().parent / "build_snapshot.json"
    return _profiles_dir() / profile_id / "build.json"


def save_build_snapshot(path: Path, source: str, build: pob.Build | None, pob_code: str = "") -> None:
    """Persist an imported PoB2/OAuth build snapshot, or delete it when active source is manual."""
    if source not in ("pob", "oauth") or build is None:
        with contextlib.suppress(OSError):
            Path(path).unlink(missing_ok=True)
        return
    payload = {
        "source": source,
        "pob_code": str(pob_code or ""),
        "build": {
            "name": build.name,
            "level": build.level,
            "class_name": build.class_name,
            "ascendancy": build.ascendancy,
            "stats": dict(build.stats or {}),
            "full_dps": [[str(n), float(v)] for n, v in (build.full_dps or [])],
            "skills": [
                {
                    "label": g.label,
                    "slot": g.slot,
                    "enabled": bool(g.enabled),
                    "gems": [asdict(gem) for gem in (g.gems or [])],
                }
                for g in (build.skills or [])
            ],
            "main_group_index": int(build.main_group_index or 0),
            "items": {slot: asdict(it) for slot, it in (build.items or {}).items() if it is not None},
            "tree_version": build.tree_version,
            "nodes": [int(n) for n in (build.nodes or [])],
            "node_variants": {
                str(k): int(v)
                for k, v in (getattr(build, "node_variants", None) or {}).items()
                if str(k).isdigit() and str(v).isdigit()
            },
            "notes": build.notes,
        },
    }
    config.atomic_write_text(Path(path), json.dumps(payload, ensure_ascii=False, indent=2))


def load_build_snapshot(path: Path) -> dict | None:
    """Load a persisted PoB2/OAuth build snapshot, returning None if missing or invalid."""
    p = Path(path)
    if not p.exists():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return None
        source = str(data.get("source") or "")
        raw_b = data.get("build")
        if source not in ("pob", "oauth") or not isinstance(raw_b, dict):
            return None
        gem_fields = set(pob.Gem.__dataclass_fields__.keys())
        item_fields = set(Item.__dataclass_fields__.keys())
        skills = []
        for sg in raw_b.get("skills") or []:
            if not isinstance(sg, dict):
                continue
            gems = [
                pob.Gem(**{k: v for k, v in gm.items() if k in gem_fields})
                for gm in (sg.get("gems") or [])
                if isinstance(gm, dict) and gm.get("name")
            ]
            skills.append(pob.SkillGroup(
                label=str(sg.get("label") or ""),
                slot=str(sg.get("slot") or ""),
                enabled=bool(sg.get("enabled", True)),
                gems=gems,
            ))
        loaded_items = {}
        for slot, idata in (raw_b.get("items") or {}).items():
            if isinstance(idata, dict):
                loaded_items[str(slot)] = Item(**{k: v for k, v in idata.items() if k in item_fields})
        b = pob.Build(
            name=str(raw_b.get("name") or ""),
            level=max(1, int(raw_b.get("level") or 1)),
            class_name=str(raw_b.get("class_name") or ""),
            ascendancy=str(raw_b.get("ascendancy") or ""),
            stats=dict(raw_b.get("stats") or {}),
            full_dps=[
                (str(pair[0]), float(pair[1]))
                for pair in (raw_b.get("full_dps") or [])
                if isinstance(pair, (list, tuple)) and len(pair) == 2
            ],
            skills=skills,
            main_group_index=int(raw_b.get("main_group_index") or 0),
            items=loaded_items,
            tree_version=str(raw_b.get("tree_version") or ""),
            nodes=[int(n) for n in (raw_b.get("nodes") or []) if str(n).isdigit()],
            node_variants={
                int(k): int(v)
                for k, v in (raw_b.get("node_variants") or {}).items()
                if str(k).isdigit() and str(v).isdigit()
            } if isinstance(raw_b.get("node_variants"), dict) else {},
            notes=str(raw_b.get("notes") or ""),
        )
        from .tree import normalize_class_ascendancy
        b.class_name, b.ascendancy = normalize_class_ascendancy(b.class_name, b.ascendancy)
        return {
            "source": source,
            "pob_code": str(data.get("pob_code") or ""),
            "build": b,
        }
    except Exception as exc:
        log.warning("Failed to load build snapshot %s: %s", p, exc)
        return None


def load_index() -> dict:
    p = _index_path()
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("profiles"), list) and data["profiles"]:
                active = str(data.get("active_id") or DEFAULT_ID)
                ids = {str(x.get("id")) for x in data["profiles"] if isinstance(x, dict) and x.get("id")}
                if active not in ids:
                    active = str(data["profiles"][0]["id"])
                return {
                    "active_id": active,
                    "profiles": [
                        {
                            "id": str(x["id"]),
                            "name": str(x.get("name") or ""),
                            "class_name": str(x.get("class_name") or ""),
                            "level": max(1, int(x.get("level") or 1)),
                            "source": str(x.get("source") or "manual"),
                        }
                        for x in data["profiles"]
                        if isinstance(x, dict) and x.get("id")
                    ],
                }
        except Exception as exc:
            log.warning("Failed to load profiles index %s: %s", p, exc)
    return {
        "active_id": DEFAULT_ID,
        "profiles": [{
            "id": DEFAULT_ID,
            "name": "",
            "class_name": "",
            "level": 1,
            "source": "manual",
        }],
    }


def save_index(idx: dict) -> None:
    config.atomic_write_text(_index_path(), json.dumps(idx, ensure_ascii=False, indent=2))


def create_profile(name: str = "") -> tuple[dict, dict]:
    idx = load_index()
    pid = uuid.uuid4().hex[:8]
    entry = {
        "id": pid,
        "name": str(name or "").strip()[:60],
        "class_name": "",
        "level": 1,
        "source": "manual",
    }
    idx["profiles"].append(entry)
    idx["active_id"] = pid
    save_index(idx)
    return idx, entry


def delete_profile(pid: str) -> tuple[dict, Path | None]:
    idx = load_index()
    if len(idx["profiles"]) <= 1:
        return idx, None
    remaining = [p for p in idx["profiles"] if p["id"] != pid]
    if len(remaining) == len(idx["profiles"]):
        return idx, None
    idx["profiles"] = remaining
    if idx["active_id"] == pid:
        idx["active_id"] = remaining[0]["id"]
    save_index(idx)
    removed_dir: Path | None = None
    if pid != DEFAULT_ID:
        d = _profiles_dir() / pid
        if d.exists():
            shutil.rmtree(d, ignore_errors=True)
            removed_dir = d
    return idx, removed_dir


def update_profile_meta(
    idx: dict,
    pid: str,
    name: str,
    class_name: str,
    level: int,
    source: str,
) -> dict:
    for p in idx["profiles"]:
        if p["id"] == pid:
            p["name"] = str(name or "").strip()[:60]
            p["class_name"] = str(class_name or "").strip()[:60]
            p["level"] = max(1, int(level or 1))
            p["source"] = str(source or "manual")
            break
    save_index(idx)
    return idx


def _trim_chat(history: list) -> list:
    """Keep the first message (the character context) and the latest turns, starting with a question."""
    if len(history) <= MAX_CHAT_MESSAGES:
        return list(history)
    tail = history[-(MAX_CHAT_MESSAGES - 1):]
    while tail and tail[0].get("role") != "user":
        tail = tail[1:]
    return history[:1] + tail


def load_chat(path: Path) -> dict:
    if not path.exists():
        return {"history": [], "started_direct": False, "first_direct_q": "", "char_snap": None, "ai_passives": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {"history": [], "started_direct": False, "first_direct_q": "", "char_snap": None, "ai_passives": []}
        hist = data.get("history") or []
        clean_hist = []
        for m in hist:
            if isinstance(m, dict) and m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str):
                entry = {"role": str(m["role"]), "content": str(m["content"])}
                if isinstance(m.get("display"), str):
                    entry["display"] = m["display"]
                clean_hist.append(entry)
        char_snap = data.get("char_snap") if isinstance(data.get("char_snap"), dict) else None
        raw_passives = data.get("ai_passives")
        clean_passives = [dict(x) for x in raw_passives if isinstance(x, dict)] if isinstance(raw_passives, list) else []
        return {
            "history": _trim_chat(clean_hist),
            "started_direct": bool(data.get("started_direct")),
            "first_direct_q": str(data.get("first_direct_q") or ""),
            "char_snap": char_snap,
            "ai_passives": clean_passives,
        }
    except Exception as exc:
        log.warning("Failed to load chat %s: %s", path, exc)
        return {"history": [], "started_direct": False, "first_direct_q": "", "char_snap": None, "ai_passives": []}


def save_chat(
    path: Path,
    history: list,
    started_direct: bool,
    first_direct_q: str,
    char_snap: dict | None = None,
    ai_passives: list | None = None,
) -> None:
    try:
        clean_hist = []
        for m in _trim_chat(history or []):
            entry = {"role": m.get("role", "user"), "content": str(m.get("content", ""))}
            if isinstance(m.get("display"), str):
                entry["display"] = m["display"]
            clean_hist.append(entry)
        clean_passives = [dict(x) for x in (ai_passives or []) if isinstance(x, dict)]
        payload = {
            "history": clean_hist,
            "started_direct": bool(started_direct),
            "first_direct_q": str(first_direct_q or ""),
            "char_snap": char_snap if isinstance(char_snap, dict) else None,
            "ai_passives": clean_passives,
        }
        config.atomic_write_text(Path(path), json.dumps(payload, ensure_ascii=False, indent=2))
    except Exception as exc:
        log.warning("Failed to save chat %s: %s", path, exc)
