"""Multi-character profiles and per-profile persistent chat history storage."""
from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

from . import config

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
        except Exception:
            pass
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
    p = _index_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(idx, ensure_ascii=False, indent=2), encoding="utf-8")


def ensure_default_profile(manual_char, source: str = "manual") -> dict:
    idx = load_index()
    if not idx["profiles"]:
        idx["profiles"] = [{
            "id": DEFAULT_ID,
            "name": str(getattr(manual_char, "name", "") or ""),
            "class_name": str(getattr(manual_char, "class_name", "") or ""),
            "level": max(1, int(getattr(manual_char, "level", 1) or 1)),
            "source": source or "manual",
        }]
        idx["active_id"] = DEFAULT_ID
        save_index(idx)
    return idx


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


def load_chat(path: Path) -> dict:
    if not path.exists():
        return {"history": [], "started_direct": False, "first_direct_q": ""}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {"history": [], "started_direct": False, "first_direct_q": ""}
        hist = data.get("history") or []
        clean_hist = [
            {"role": str(m["role"]), "content": str(m["content"])}
            for m in hist
            if isinstance(m, dict) and m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str)
        ]
        return {
            "history": clean_hist[-MAX_CHAT_MESSAGES:],
            "started_direct": bool(data.get("started_direct")),
            "first_direct_q": str(data.get("first_direct_q") or ""),
        }
    except Exception:
        return {"history": [], "started_direct": False, "first_direct_q": ""}


def save_chat(path: Path, history: list, started_direct: bool, first_direct_q: str) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "history": [
                {"role": m.get("role", "user"), "content": str(m.get("content", ""))}
                for m in (history or [])[-MAX_CHAT_MESSAGES:]
            ],
            "started_direct": bool(started_direct),
            "first_direct_q": str(first_direct_q or ""),
        }
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass
