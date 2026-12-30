"""Secret-free profile export/import (.json single profile & .zip full backup)."""
from __future__ import annotations

import contextlib
import datetime as dt
import json
import logging
import os
import re
import stat
import tempfile
import zipfile
from pathlib import Path

from . import __version__, config, pob
from . import goals as goals_mod
from . import manual as manual_mod
from . import profiles as profiles_mod
from .tree import normalize_class_ascendancy

log = logging.getLogger(__name__)

PROFILE_FORMAT = "poe2advisor-profile"
BACKUP_FORMAT = "poe2advisor-backup"
SCHEMA_VERSION = 1

MAX_IMPORT_BYTES = 20 * 1024 * 1024
MAX_ZIP_ENTRIES = 100
MAX_ZIP_UNCOMPRESSED_BYTES = 30 * 1024 * 1024

SAFE_SETTINGS_KEYS = (
    "language",
    "league",
    "budget_amount",
    "budget_currency",
    "watch_clipboard",
    "show_popup",
    "auto_price_check",
    "watch_client_log",
    "minimize_to_tray",
    "hotkey_toggle_window",
    "hotkey_toggle_overlay",
    "hotkey_dismiss_esc",
    "toast_duration_sec",
    "toast_placement",
    "toast_font_scale",
    "toast_opacity",
)

FORBIDDEN_SECRET_KEYS = frozenset({
    "api_keys",
    "api_key",
    "oauth_access_token",
    "oauth_refresh_token",
    "oauth_client_id",
    "oauth_token_expiry",
    "oauth_contact_email",
    "oauth_last_character",
})


def _assert_no_secrets(obj, path: str = "$") -> None:
    """Defense-in-depth check ensuring exported payloads contain no secret keys or DPAPI blobs."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            key_str = str(k)
            if key_str.lower() in FORBIDDEN_SECRET_KEYS:
                raise ValueError(f"Refusing to export forbidden secret key: {path}.{key_str}")
            _assert_no_secrets(v, f"{path}.{key_str}")
    elif isinstance(obj, (list, tuple)):
        for idx, item in enumerate(obj):
            _assert_no_secrets(item, f"{path}[{idx}]")
    elif isinstance(obj, str) and obj.startswith("dpapi:"):
        raise ValueError(f"Refusing to export DPAPI-protected value at {path}")


def _read_json_optional(path: Path):
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        log.warning("Skipping unreadable JSON file during backup %s: %s", path, exc)
        return None


def _safe_slug(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(text or "profile")).strip("_")
    return (cleaned or "profile")[:32]


def _utc_now_iso() -> str:
    return dt.datetime.now(dt.UTC).isoformat(timespec="seconds")


def sanitize_settings_for_export(settings: config.Settings | None) -> dict:
    """Return only allowlisted non-secret settings safe for backup archives."""
    if settings is None:
        return {}
    out = {k: getattr(settings, k) for k in SAFE_SETTINGS_KEYS if hasattr(settings, k)}
    _assert_no_secrets(out)
    return out


def build_profile_bundle(profile_id: str, profiles_index: dict) -> dict:
    """Build a secret-free JSON-serializable bundle for a single character profile."""
    entries = profiles_index.get("profiles") or []
    meta = next((dict(p) for p in entries if p.get("id") == profile_id), None)
    if meta is None:
        raise ValueError(f"Profile not found: {profile_id}")

    m_path, g_path, c_path = profiles_mod.profile_paths(profile_id)
    b_path = profiles_mod.build_snapshot_path(profile_id)

    manual_data = _read_json_optional(m_path)
    goals_data = _read_json_optional(g_path)
    chat_data = _read_json_optional(c_path)
    build_data = _read_json_optional(b_path)

    bundle = {
        "format": PROFILE_FORMAT,
        "schema_version": SCHEMA_VERSION,
        "app_version": __version__,
        "exported_at": _utc_now_iso(),
        "profile": {
            "meta": {
                "name": str(meta.get("name") or "")[:60],
                "class_name": str(meta.get("class_name") or "")[:60],
                "level": max(1, int(meta.get("level") or 1)),
                "source": str(meta.get("source") or "manual"),
            },
            "manual": manual_data if isinstance(manual_data, dict) else None,
            "goals": goals_data if isinstance(goals_data, list) else None,
            "chat": chat_data if isinstance(chat_data, dict) else None,
            "build_snapshot": build_data if isinstance(build_data, dict) else None,
        },
    }
    _assert_no_secrets(bundle)
    return bundle


def export_profile_json(dest_path: Path, profile_id: str, profiles_index: dict) -> dict:
    """Atomically write a single-profile secret-free JSON export."""
    target = Path(dest_path)
    bundle = build_profile_bundle(profile_id, profiles_index)
    config.atomic_write_text(target, json.dumps(bundle, ensure_ascii=False, indent=2))
    name = bundle["profile"]["meta"].get("name") or profile_id
    log.info("Exported profile %r to %s", name, target)
    return {"path": str(target), "profile_name": name}


def _atomic_write_zip(dest_path: Path, entries: dict[str, bytes]) -> None:
    target = Path(dest_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = ""
    try:
        with tempfile.NamedTemporaryFile(
            "wb",
            dir=target.parent,
            prefix=f".{target.name}.",
            suffix=".tmp",
            delete=False,
        ) as raw_f:
            tmp_path = raw_f.name
            with zipfile.ZipFile(raw_f, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for arcname, payload in entries.items():
                    zf.writestr(arcname, payload)
            raw_f.flush()
            os.fsync(raw_f.fileno())
        os.replace(tmp_path, target)
    except Exception:
        if tmp_path:
            with contextlib.suppress(OSError):
                Path(tmp_path).unlink(missing_ok=True)
        raise


def export_all_profiles_zip(
    dest_path: Path,
    profiles_index: dict,
    settings: config.Settings | None = None,
) -> dict:
    """Atomically write a full secret-free backup ZIP containing all profiles and safe settings."""
    target = Path(dest_path)
    profile_list = list(profiles_index.get("profiles") or [])
    if not profile_list:
        raise ValueError("No profiles to export")

    zip_entries: dict[str, bytes] = {}
    manifest_profiles: list[dict] = []
    for idx, p in enumerate(profile_list):
        pid = str(p.get("id") or "")
        if not pid:
            continue
        bundle = build_profile_bundle(pid, profiles_index)
        slug = _safe_slug(bundle["profile"]["meta"].get("name") or pid)
        entry_path = f"profiles/{idx:02d}_{slug}_{_safe_slug(pid)}/profile.json"
        zip_entries[entry_path] = json.dumps(bundle, ensure_ascii=False, indent=2).encode("utf-8")
        manifest_profiles.append({
            "source_id": pid,
            "name": bundle["profile"]["meta"]["name"],
            "entry_path": entry_path,
        })

    if not manifest_profiles:
        raise ValueError("No valid profiles to export")

    safe_settings = sanitize_settings_for_export(settings)
    manifest = {
        "format": BACKUP_FORMAT,
        "schema_version": SCHEMA_VERSION,
        "app_version": __version__,
        "exported_at": _utc_now_iso(),
        "active_profile_id": str(profiles_index.get("active_id") or ""),
        "profiles": manifest_profiles,
    }
    _assert_no_secrets(manifest)

    zip_entries["manifest.json"] = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")
    zip_entries["settings.json"] = json.dumps(safe_settings, ensure_ascii=False, indent=2).encode("utf-8")

    _atomic_write_zip(target, zip_entries)
    log.info("Exported %d profile(s) backup zip to %s", len(manifest_profiles), target)
    return {"path": str(target), "count": len(manifest_profiles)}


def _validate_zip_member_name(name: str) -> None:
    if not name or name.startswith(("/", "\\")):
        raise ValueError(f"Unsafe archive member path: {name!r}")
    if ":" in name:
        raise ValueError(f"Unsafe drive prefix in archive member: {name!r}")
    norm = name.replace("\\", "/")
    parts = norm.split("/")
    if any(part == ".." for part in parts):
        raise ValueError(f"Path traversal detected in archive member: {name!r}")


def _validate_zip(zf: zipfile.ZipFile) -> None:
    infos = zf.infolist()
    if len(infos) > MAX_ZIP_ENTRIES:
        raise ValueError(f"Archive has too many entries ({len(infos)} > {MAX_ZIP_ENTRIES})")
    total_size = 0
    for info in infos:
        _validate_zip_member_name(info.filename)
        mode = (info.external_attr >> 16) & 0o170000
        if mode == stat.S_IFLNK:
            raise ValueError(f"Symlink entry not allowed in archive: {info.filename!r}")
        total_size += max(0, int(info.file_size))
        if total_size > MAX_ZIP_UNCOMPRESSED_BYTES:
            raise ValueError("Archive uncompressed size exceeds allowed limit")


def _import_single_profile_bundle(bundle: dict) -> tuple[str, dict]:
    if not isinstance(bundle, dict) or bundle.get("format") != PROFILE_FORMAT:
        raise ValueError("Invalid profile export format")
    pdata = bundle.get("profile")
    if not isinstance(pdata, dict):
        raise ValueError("Invalid profile payload")

    meta = pdata.get("meta") if isinstance(pdata.get("meta"), dict) else {}
    raw_name = str(meta.get("name") or "").strip()[:60]
    idx, entry = profiles_mod.create_profile(name=raw_name)
    new_pid = entry["id"]
    m_path, g_path, c_path = profiles_mod.profile_paths(new_pid)
    b_path = profiles_mod.build_snapshot_path(new_pid)

    raw_manual = pdata.get("manual")
    if isinstance(raw_manual, dict):
        config.atomic_write_text(m_path, json.dumps(raw_manual, ensure_ascii=False, indent=2))
    mc = manual_mod.load(m_path)
    mc.class_name, mc.ascendancy = normalize_class_ascendancy(mc.class_name, mc.ascendancy)
    manual_mod.save(mc, m_path)

    raw_goals = pdata.get("goals")
    if isinstance(raw_goals, list):
        config.atomic_write_text(g_path, json.dumps(raw_goals, ensure_ascii=False, indent=2))
    goals_list = goals_mod.load(g_path)
    goals_mod.save(goals_list, g_path)

    raw_chat = pdata.get("chat")
    if isinstance(raw_chat, dict):
        config.atomic_write_text(c_path, json.dumps(raw_chat, ensure_ascii=False, indent=2))
    chat_data = profiles_mod.load_chat(c_path)
    profiles_mod.save_chat(
        c_path,
        chat_data["history"],
        chat_data["started_direct"],
        chat_data["first_direct_q"],
        char_snap=chat_data.get("char_snap"),
        ai_passives=chat_data.get("ai_passives"),
    )

    source = str(meta.get("source") or "manual")
    if source not in ("manual", "pob", "oauth"):
        source = "manual"
    raw_snap = pdata.get("build_snapshot")
    snap_loaded = None
    if isinstance(raw_snap, dict):
        config.atomic_write_text(b_path, json.dumps(raw_snap, ensure_ascii=False, indent=2))
        snap_loaded = profiles_mod.load_build_snapshot(b_path)
        if snap_loaded is None:
            with contextlib.suppress(OSError):
                b_path.unlink(missing_ok=True)
            source = "manual"
        else:
            source = snap_loaded["source"]
            b_obj: pob.Build = snap_loaded["build"]
            b_obj.class_name, b_obj.ascendancy = normalize_class_ascendancy(b_obj.class_name, b_obj.ascendancy)
            # Re-save normalized snapshot cleanly.
            profiles_mod.save_build_snapshot(b_path, source, b_obj, snap_loaded.get("pob_code", ""))
    else:
        source = "manual"

    if snap_loaded is not None:
        b_obj = snap_loaded["build"]
        cls_name = b_obj.class_name
        lvl = b_obj.level
        final_name = raw_name or b_obj.name or mc.name
    else:
        cls_name = mc.class_name or str(meta.get("class_name") or "")
        lvl = max(1, int(mc.level or meta.get("level") or 1))
        final_name = raw_name or mc.name

    idx = profiles_mod.load_index()
    idx = profiles_mod.update_profile_meta(
        idx,
        new_pid,
        name=final_name,
        class_name=cls_name,
        level=lvl,
        source=source,
    )
    return new_pid, idx


def import_backup_file(src_path: Path) -> dict:
    """Import a single profile .json or multi-profile .zip backup as brand-new profile(s).

    Never overwrites existing profiles and never reads or modifies API keys or OAuth tokens.
    """
    p = Path(src_path)
    if not p.is_file():
        raise ValueError(f"Backup file not found: {p}")
    size = p.stat().st_size
    if size <= 0 or size > MAX_IMPORT_BYTES:
        raise ValueError(f"Invalid backup file size ({size} bytes)")

    is_zip = p.suffix.lower() == ".zip" or zipfile.is_zipfile(p)
    imported_ids: list[str] = []
    active_target = ""

    if not is_zip:
        try:
            bundle = json.loads(p.read_text(encoding="utf-8"))
        except Exception as exc:
            raise ValueError(f"Invalid JSON backup: {exc}") from exc
        new_pid, _idx = _import_single_profile_bundle(bundle)
        imported_ids.append(new_pid)
        active_target = new_pid
    else:
        try:
            with zipfile.ZipFile(p, "r") as zf:
                _validate_zip(zf)
                if "manifest.json" not in zf.namelist():
                    raise ValueError("Backup zip is missing manifest.json")
                manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
                if not isinstance(manifest, dict) or manifest.get("format") != BACKUP_FORMAT:
                    raise ValueError("Invalid backup zip manifest format")
                raw_profiles = manifest.get("profiles")
                if not isinstance(raw_profiles, list) or not raw_profiles:
                    raise ValueError("Backup zip contains no profiles")
                orig_active = str(manifest.get("active_profile_id") or "")
                namelist = set(zf.namelist())
                for entry in raw_profiles:
                    if not isinstance(entry, dict):
                        continue
                    arc = str(entry.get("entry_path") or "")
                    _validate_zip_member_name(arc)
                    if arc not in namelist:
                        log.warning("Backup manifest references missing entry %s", arc)
                        continue
                    bundle = json.loads(zf.read(arc).decode("utf-8"))
                    new_pid, _idx = _import_single_profile_bundle(bundle)
                    imported_ids.append(new_pid)
                    if orig_active and str(entry.get("source_id") or "") == orig_active:
                        active_target = new_pid
        except zipfile.BadZipFile as exc:
            raise ValueError(f"Corrupted zip archive: {exc}") from exc

    if not imported_ids:
        raise ValueError("No valid profiles could be imported")

    if not active_target:
        active_target = imported_ids[0]

    idx = profiles_mod.load_index()
    idx["active_id"] = active_target
    profiles_mod.save_index(idx)
    log.info("Imported %d profile(s) from %s (active=%s)", len(imported_ids), p, active_target)
    return {
        "imported_ids": imported_ids,
        "active_id": active_target,
        "count": len(imported_ids),
    }
