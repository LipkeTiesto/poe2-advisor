"""Settings storage (in %APPDATA%/PoE2Advisor)."""
from __future__ import annotations

import base64
import contextlib
import ctypes
import json
import logging
import os
import tempfile
import time
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from . import __version__, msix

log = logging.getLogger(__name__)

APP_NAME = "PoE2Advisor"
USER_AGENT = f"PoE2Advisor/{__version__} (+https://github.com/LipkeTiesto/poe2-advisor)"

_DPAPI_PREFIX = "dpapi:"
_CRYPTPROTECT_UI_FORBIDDEN = 0x01


class _DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", ctypes.c_uint32), ("pbData", ctypes.POINTER(ctypes.c_char))]


def protect_secret(plain: str) -> str:
    """Encrypt a secret using Windows DPAPI when available; return plaintext if unsupported or empty."""
    if not plain or plain.startswith(_DPAPI_PREFIX):
        return plain
    if not hasattr(ctypes, "windll"):
        return plain
    try:
        raw = plain.encode("utf-8")
        buf = ctypes.create_string_buffer(raw, len(raw))
        blob_in = _DATA_BLOB(len(raw), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
        blob_out = _DATA_BLOB()
        ok = ctypes.windll.crypt32.CryptProtectData(
            ctypes.byref(blob_in),
            None,
            None,
            None,
            None,
            _CRYPTPROTECT_UI_FORBIDDEN,
            ctypes.byref(blob_out),
        )
        if not ok:
            return plain
        try:
            enc = ctypes.string_at(blob_out.pbData, blob_out.cbData)
        finally:
            ctypes.windll.kernel32.LocalFree(blob_out.pbData)
        return _DPAPI_PREFIX + base64.b64encode(enc).decode("ascii")
    except Exception as exc:
        log.warning("DPAPI protect_secret failed: %s", exc)
        return plain


def unprotect_secret(stored: str) -> str:
    """Decrypt a DPAPI-protected secret, passing through legacy plaintext values unchanged."""
    if not stored or not stored.startswith(_DPAPI_PREFIX):
        return stored or ""
    if not hasattr(ctypes, "windll"):
        return ""
    try:
        enc = base64.b64decode(stored[len(_DPAPI_PREFIX):].encode("ascii"))
        buf = ctypes.create_string_buffer(enc, len(enc))
        blob_in = _DATA_BLOB(len(enc), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
        blob_out = _DATA_BLOB()
        ok = ctypes.windll.crypt32.CryptUnprotectData(
            ctypes.byref(blob_in),
            None,
            None,
            None,
            None,
            _CRYPTPROTECT_UI_FORBIDDEN,
            ctypes.byref(blob_out),
        )
        if not ok:
            return ""
        try:
            dec = ctypes.string_at(blob_out.pbData, blob_out.cbData)
        finally:
            ctypes.windll.kernel32.LocalFree(blob_out.pbData)
        return dec.decode("utf-8")
    except Exception as exc:
        log.warning("DPAPI unprotect_secret failed: %s", exc)
        return ""


def app_dir() -> Path:
    pkg_dir = msix.local_state_dir()
    if pkg_dir is not None:
        pkg_dir.mkdir(parents=True, exist_ok=True)
        return pkg_dir
    base = os.environ.get("APPDATA") or str(Path.home())
    p = Path(base) / APP_NAME
    p.mkdir(parents=True, exist_ok=True)
    return p


def cache_dir() -> Path:
    p = app_dir() / "cache"
    p.mkdir(parents=True, exist_ok=True)
    return p


def logs_dir() -> Path:
    p = _path().parent / "logs"
    p.mkdir(parents=True, exist_ok=True)
    return p


def log_file_path() -> Path:
    return logs_dir() / "app.log"


def manual_profile_path() -> Path:
    return app_dir() / "manual_character.json"


def goals_path() -> Path:
    return app_dir() / "goals.json"


def chat_path() -> Path:
    return _path().parent / "chat.json"


DEFAULT_MODELS = {
    "gemini": "gemini-3.5-flash-lite",
    "openai": "gpt-6-luna",
    "anthropic": "claude-sonnet-5-6",
    "ollama": "llama3.1",
}

_RETIRED_MODEL_MIGRATIONS = {
    "claude-sonnet-4-5": "claude-sonnet-5-6",
    "claude-sonnet-4-5-20250929": "claude-sonnet-5-6",
}


TOAST_PLACEMENTS = ("cursor", "top-left", "top-right", "bottom-left", "bottom-right")


@dataclass
class Settings:
    language: str = "uk"  # "uk" | "en"
    provider: str = "gemini"
    api_keys: dict = field(default_factory=dict)
    models: dict = field(default_factory=lambda: dict(DEFAULT_MODELS))
    ollama_url: str = "http://localhost:11434"
    league: str = ""
    budget_amount: float = 10.0
    budget_currency: str = "exalted"
    watch_clipboard: bool = True
    show_popup: bool = True
    auto_price_check: bool = False
    watch_client_log: bool = True
    client_log_path: str = ""
    last_pob_code: str = ""
    active_source: str = "manual"  # "manual" | "oauth" | "pob"
    oauth_client_id: str = ""
    oauth_access_token: str = ""
    oauth_refresh_token: str = ""
    oauth_token_expiry: float = 0.0
    oauth_contact_email: str = ""
    oauth_last_character: str = ""
    minimize_to_tray: bool = True
    start_with_windows: bool = False
    hotkey_toggle_window: str = "Alt+Shift+P"
    hotkey_toggle_overlay: str = "Alt+Shift+O"
    hotkey_dismiss_esc: bool = True
    toast_duration_sec: float = 8.0
    toast_placement: str = "cursor"
    toast_font_scale: float = 1.0
    toast_opacity: float = 0.95

    @property
    def model(self) -> str:
        return self.models.get(self.provider) or DEFAULT_MODELS.get(self.provider, "")

    @property
    def api_key(self) -> str:
        return self.api_keys.get(self.provider, "")


def clamp_overlay_settings(s: Settings) -> Settings:
    """Clamp overlay customization values to supported safe ranges."""
    try:
        dur = float(s.toast_duration_sec) if not isinstance(s.toast_duration_sec, bool) else 8.0
    except (TypeError, ValueError):
        dur = 8.0
    s.toast_duration_sec = round(max(2.0, min(30.0, dur)), 1)

    if s.toast_placement not in TOAST_PLACEMENTS:
        s.toast_placement = "cursor"

    try:
        scale = float(s.toast_font_scale) if not isinstance(s.toast_font_scale, bool) else 1.0
    except (TypeError, ValueError):
        scale = 1.0
    s.toast_font_scale = round(max(0.8, min(1.6, scale)), 2)

    try:
        opacity = float(s.toast_opacity) if not isinstance(s.toast_opacity, bool) else 0.95
    except (TypeError, ValueError):
        opacity = 0.95
    s.toast_opacity = round(max(0.4, min(1.0, opacity)), 2)
    return s


def _path() -> Path:
    return app_dir() / "config.json"


def load() -> Settings:
    s = Settings()
    try:
        try:
            data = json.loads(_path().read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("config.json is not an object")
        except ValueError:
            # The next save would overwrite the damaged file together with the API keys in it.
            os.replace(_path(), _path().with_suffix(".corrupt.json"))
            return s
        for f in fields(s):
            v, default = data.get(f.name), getattr(s, f.name)
            if isinstance(v, type(default)) or (isinstance(default, float) and isinstance(v, int) and not isinstance(v, bool)):
                setattr(s, f.name, v)
        merged = dict(DEFAULT_MODELS)
        merged.update(s.models or {})
        if merged.get("anthropic") in _RETIRED_MODEL_MIGRATIONS:
            merged["anthropic"] = _RETIRED_MODEL_MIGRATIONS[merged["anthropic"]]
        s.models = merged
        s.api_keys = {k: unprotect_secret(str(v)) for k, v in (s.api_keys or {}).items() if v}
        s.oauth_access_token = unprotect_secret(str(s.oauth_access_token or ""))
        s.oauth_refresh_token = unprotect_secret(str(s.oauth_refresh_token or ""))
    except FileNotFoundError:
        pass
    except Exception as exc:
        log.warning("Failed to load config.json: %s", exc)
    return clamp_overlay_settings(s)


def atomic_write_text(path: Path, text: str, encoding: str = "utf-8", chmod_600: bool = False) -> None:
    """Atomically write UTF-8 text via a sibling temp file, fsync, optional chmod 0600, and os.replace."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = ""
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            encoding=encoding,
            dir=target.parent,
            prefix=f".{target.name}.",
            suffix=".tmp",
            delete=False,
        ) as f:
            tmp_path = f.name
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        if chmod_600 and os.name != "nt":
            with contextlib.suppress(OSError):
                os.chmod(tmp_path, 0o600)
        for attempt in range(5):
            try:
                os.replace(tmp_path, target)
                break
            except PermissionError:  # an antivirus or indexer holds the file for a moment
                if attempt == 4:
                    raise
                time.sleep(0.05)
    except Exception:
        if tmp_path:
            with contextlib.suppress(OSError):
                Path(tmp_path).unlink(missing_ok=True)
        raise


def save(s: Settings) -> None:
    payload = asdict(s)
    payload["api_keys"] = {k: protect_secret(str(v)) for k, v in (payload.get("api_keys") or {}).items() if v}
    if payload.get("oauth_access_token"):
        payload["oauth_access_token"] = protect_secret(str(payload["oauth_access_token"]))
    if payload.get("oauth_refresh_token"):
        payload["oauth_refresh_token"] = protect_secret(str(payload["oauth_refresh_token"]))
    atomic_write_text(_path(), json.dumps(payload, ensure_ascii=False, indent=2), chmod_600=True)
