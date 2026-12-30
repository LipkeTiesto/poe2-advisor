"""ToS-compliant local global hotkeys using Win32 RegisterHotKey (no hooks, no macros)."""
from __future__ import annotations

import ctypes
import logging
import sys
import threading
from collections.abc import Callable
from ctypes import wintypes

log = logging.getLogger(__name__)

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

WM_QUIT = 0x0012
WM_HOTKEY = 0x0312
WM_APP_RELOAD = 0x8001
PM_NOREMOVE = 0x0000

_MOD_ORDER = ("Ctrl", "Alt", "Shift", "Win")
_MOD_ALIASES = {
    "ctrl": ("Ctrl", MOD_CONTROL),
    "control": ("Ctrl", MOD_CONTROL),
    "alt": ("Alt", MOD_ALT),
    "shift": ("Shift", MOD_SHIFT),
    "win": ("Win", MOD_WIN),
    "meta": ("Win", MOD_WIN),
    "super": ("Win", MOD_WIN),
}

_KEYS: dict[str, tuple[str, int]] = {}
for _ch in range(ord("A"), ord("Z") + 1):
    _c = chr(_ch)
    _KEYS[_c.lower()] = (_c, _ch)
for _d in range(10):
    _s = str(_d)
    _KEYS[_s] = (_s, ord(_s))
    _KEYS[f"numpad{_d}"] = (f"Numpad{_d}", 0x60 + _d)
for _f in range(1, 13):
    _fn = f"F{_f}"
    _KEYS[_fn.lower()] = (_fn, 0x6F + _f)

_SPECIAL_KEYS = {
    "space": ("Space", 0x20),
    "tab": ("Tab", 0x09),
    "insert": ("Insert", 0x2D),
    "ins": ("Insert", 0x2D),
    "delete": ("Delete", 0x2E),
    "del": ("Delete", 0x2E),
    "home": ("Home", 0x24),
    "end": ("End", 0x23),
    "pageup": ("PageUp", 0x21),
    "pgup": ("PageUp", 0x21),
    "pagedown": ("PageDown", 0x22),
    "pgdn": ("PageDown", 0x22),
    "up": ("Up", 0x26),
    "down": ("Down", 0x28),
    "left": ("Left", 0x25),
    "right": ("Right", 0x27),
    "`": ("`", 0xC0),
    "backquote": ("`", 0xC0),
    "-": ("-", 0xBD),
    "minus": ("-", 0xBD),
    "=": ("=", 0xBB),
    "equal": ("=", 0xBB),
    "[": ("[", 0xDB),
    "]": ("]", 0xDD),
    ";": (";", 0xBA),
    "'": ("'", 0xDE),
    ",": (",", 0xBC),
    ".": (".", 0xBE),
    "/": ("/", 0xBF),
    "\\": ("\\", 0xDC),
}
_KEYS.update(_SPECIAL_KEYS)


class _POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class _MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("message", wintypes.UINT),
        ("wParam", wintypes.WPARAM),
        ("lParam", wintypes.LPARAM),
        ("time", wintypes.DWORD),
        ("pt", _POINT),
    ]


def _safe_call(cb: Callable[[], None]) -> None:
    try:
        cb()
    except Exception as exc:
        log.warning("Hotkey callback failed: %s", exc)


def parse_hotkey(spec: str) -> tuple[int, int, str] | None:
    """Parse a hotkey string into ``(modifiers | MOD_NOREPEAT, vk, canonical_str)``.

    Returns ``None`` if ``spec`` is empty/whitespace. Raises ``ValueError`` with
    a short reason code (``esc_reserved``, ``modifier_required``, ``unknown_key``).
    """
    raw = str(spec or "").strip()
    if not raw:
        return None

    parts = [p.strip() for p in raw.split("+") if p.strip()]
    if not parts:
        raise ValueError("unknown_key")

    mods_found: dict[str, int] = {}
    keys_found: list[tuple[str, int]] = []

    for token in parts:
        low = token.lower()
        if low in ("esc", "escape"):
            raise ValueError("esc_reserved")
        if low in _MOD_ALIASES:
            canon_mod, bit = _MOD_ALIASES[low]
            mods_found[canon_mod] = bit
        elif low in _KEYS:
            keys_found.append(_KEYS[low])
        else:
            raise ValueError("unknown_key")

    if len(keys_found) != 1:
        raise ValueError("unknown_key")

    key_name, vk = keys_found[0]
    is_fn_key = 0x70 <= vk <= 0x7B
    if not mods_found and not is_fn_key:
        raise ValueError("modifier_required")

    mod_bits = 0
    mod_names: list[str] = []
    for name in _MOD_ORDER:
        if name in mods_found:
            mod_bits |= mods_found[name]
            mod_names.append(name)

    canonical = "+".join([*mod_names, key_name])
    return (mod_bits | MOD_NOREPEAT, vk, canonical)


def normalize_hotkey(spec: str) -> str:
    """Return canonical hotkey string, or ``""`` when disabled. Raises ``ValueError`` if invalid."""
    parsed = parse_hotkey(spec)
    return "" if parsed is None else parsed[2]


def _make_win32_libs():
    if sys.platform != "win32" or not hasattr(ctypes, "WinDLL"):
        return None, None
    try:
        # Own WinDLL instances so argtypes do not leak into pywebview's shared windll handles.
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

        user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
        user32.RegisterHotKey.restype = wintypes.BOOL
        user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.UnregisterHotKey.restype = wintypes.BOOL
        user32.GetMessageW.argtypes = [ctypes.POINTER(_MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
        user32.GetMessageW.restype = ctypes.c_int
        user32.PeekMessageW.argtypes = [
            ctypes.POINTER(_MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT,
        ]
        user32.PeekMessageW.restype = wintypes.BOOL
        user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        user32.PostThreadMessageW.restype = wintypes.BOOL

        kernel32.GetCurrentThreadId.argtypes = []
        kernel32.GetCurrentThreadId.restype = wintypes.DWORD
        return user32, kernel32
    except Exception as exc:
        log.warning("Failed to load Win32 libs for hotkeys: %s", exc)
        return None, None


class HotkeyManager:
    """Registers and dispatches Win32 global hotkeys on a dedicated message-loop thread."""

    def __init__(self, user32=None, kernel32=None):
        if user32 is None and kernel32 is None:
            user32, kernel32 = _make_win32_libs()
        self._user32 = user32
        self._kernel32 = kernel32
        self._bindings: dict[str, tuple[str, Callable[[], None]]] = {}
        self._status: dict[str, str] = {}
        self._lock = threading.Lock()
        self._ready = threading.Event()
        self._reload_done = threading.Event()
        self._thread_id: int | None = None
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._user32 is None or self._kernel32 is None:
            return
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._ready.clear()
            self._thread = threading.Thread(target=self._loop, daemon=True)
            self._thread.start()
        self._ready.wait(timeout=2.0)

    def _compute_non_win32_status(self, bindings: dict[str, tuple[str, Callable[[], None]]]) -> dict[str, str]:
        out: dict[str, str] = {}
        for action, (spec, _cb) in bindings.items():
            if not str(spec or "").strip():
                out[action] = "disabled"
                continue
            try:
                parse_hotkey(spec)
                out[action] = "unsupported"
            except ValueError:
                out[action] = "invalid"
        return out

    def update(self, bindings: dict[str, tuple[str, Callable[[], None]]]) -> dict[str, str]:
        with self._lock:
            self._bindings = dict(bindings)
            tid = self._thread_id
            alive = self._thread is not None and self._thread.is_alive()

        if self._user32 is None or self._kernel32 is None or not alive or tid is None:
            st = self._compute_non_win32_status(bindings)
            with self._lock:
                self._status = st
            return dict(st)

        self._reload_done.clear()
        try:
            self._user32.PostThreadMessageW(tid, WM_APP_RELOAD, 0, 0)
        except Exception as exc:
            log.debug("Failed to post hotkey reload message: %s", exc)
            return self.status()
        self._reload_done.wait(timeout=1.5)
        return self.status()

    def status(self) -> dict[str, str]:
        with self._lock:
            return dict(self._status)

    def stop(self) -> None:
        with self._lock:
            tid = self._thread_id
            thread = self._thread
        if self._user32 is not None and tid is not None:
            try:
                self._user32.PostThreadMessageW(tid, WM_QUIT, 0, 0)
            except Exception as exc:
                log.debug("Failed to post WM_QUIT to hotkey thread: %s", exc)
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=2.0)
        with self._lock:
            self._thread = None
            self._thread_id = None

    def _loop(self) -> None:
        u32 = self._user32
        k32 = self._kernel32
        active_callbacks: dict[int, Callable[[], None]] = {}

        def _clear_active() -> None:
            for hk_id in list(active_callbacks.keys()):
                try:
                    u32.UnregisterHotKey(None, hk_id)
                except Exception as exc:
                    log.debug("UnregisterHotKey(%s) failed: %s", hk_id, exc)
            active_callbacks.clear()

        def _apply_reload() -> None:
            _clear_active()
            with self._lock:
                items = list(self._bindings.items())
            new_status: dict[str, str] = {}
            next_id = 1
            for action, (spec, cb) in items:
                raw = str(spec or "").strip()
                if not raw:
                    new_status[action] = "disabled"
                    continue
                try:
                    parsed = parse_hotkey(raw)
                except ValueError:
                    new_status[action] = "invalid"
                    continue
                if parsed is None:
                    new_status[action] = "disabled"
                    continue
                mods, vk, _canon = parsed
                hk_id = next_id
                next_id += 1
                try:
                    ok = bool(u32.RegisterHotKey(None, hk_id, mods, vk))
                except Exception as exc:
                    log.warning("RegisterHotKey(%s) failed: %s", action, exc)
                    ok = False
                if ok:
                    active_callbacks[hk_id] = cb
                    new_status[action] = "registered"
                else:
                    new_status[action] = "conflict"
            with self._lock:
                self._status = new_status
            self._reload_done.set()

        msg = _MSG()
        try:
            # Force creation of the thread message queue before signaling ready.
            u32.PeekMessageW(ctypes.byref(msg), None, 0, 0, PM_NOREMOVE)
        except Exception as exc:
            log.debug("PeekMessageW init failed: %s", exc)
        with self._lock:
            self._thread_id = int(k32.GetCurrentThreadId())
        self._ready.set()

        try:
            while True:
                res = u32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if res <= 0:
                    break
                if msg.message == WM_APP_RELOAD:
                    _apply_reload()
                elif msg.message == WM_HOTKEY:
                    cb = active_callbacks.get(int(msg.wParam))
                    if cb is not None:
                        threading.Thread(target=_safe_call, args=(cb,), daemon=True).start()
        finally:
            _clear_active()
            self._reload_done.set()
            with self._lock:
                self._thread_id = None
