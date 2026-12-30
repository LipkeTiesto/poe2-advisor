"""Pure Win32 clipboard utilities + Pillow screenshot grabber + background watcher."""
from __future__ import annotations

import base64
import ctypes
import io
import logging
import threading
import time
from ctypes import wintypes

log = logging.getLogger(__name__)

CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002

if hasattr(ctypes, "windll"):
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.OpenClipboard.restype = wintypes.BOOL
    user32.CloseClipboard.argtypes = []
    user32.CloseClipboard.restype = wintypes.BOOL
    user32.EmptyClipboard.argtypes = []
    user32.EmptyClipboard.restype = wintypes.BOOL
    user32.GetClipboardData.argtypes = [wintypes.UINT]
    user32.GetClipboardData.restype = wintypes.HANDLE
    user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    user32.SetClipboardData.restype = wintypes.HANDLE
    user32.IsClipboardFormatAvailable.argtypes = [wintypes.UINT]
    user32.IsClipboardFormatAvailable.restype = wintypes.BOOL
    user32.GetClipboardSequenceNumber.argtypes = []
    user32.GetClipboardSequenceNumber.restype = wintypes.DWORD

    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalUnlock.restype = wintypes.BOOL
    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
else:
    user32 = None
    kernel32 = None


class _POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


def get_cursor_pos() -> tuple[int, int]:
    if user32 is None:
        return 100, 100
    pt = _POINT()
    if user32.GetCursorPos(ctypes.byref(pt)):
        return int(pt.x), int(pt.y)
    return 100, 100


def _open_clipboard_retry(attempts: int = 5, delay: float = 0.02) -> bool:
    if user32 is None:
        return False
    for _ in range(attempts):
        if user32.OpenClipboard(None):
            return True
        time.sleep(delay)
    return False


def get_clipboard_text() -> str:
    if user32 is None or kernel32 is None:
        return ""
    if not user32.IsClipboardFormatAvailable(CF_UNICODETEXT):
        return ""
    if not _open_clipboard_retry():
        return ""
    try:
        handle = user32.GetClipboardData(CF_UNICODETEXT)
        if not handle:
            return ""
        ptr = kernel32.GlobalLock(handle)
        if not ptr:
            return ""
        try:
            return ctypes.wstring_at(ptr)
        finally:
            kernel32.GlobalUnlock(handle)
    except Exception as exc:
        log.debug("get_clipboard_text failed: %s", exc)
        return ""
    finally:
        user32.CloseClipboard()


def set_clipboard_text(text: str) -> bool:
    if user32 is None or kernel32 is None:
        return False
    data = (text + "\0").encode("utf-16-le")
    if not _open_clipboard_retry():
        return False
    try:
        user32.EmptyClipboard()
        hmem = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
        if not hmem:
            return False
        ptr = kernel32.GlobalLock(hmem)
        if not ptr:
            return False
        ctypes.memmove(ptr, data, len(data))
        kernel32.GlobalUnlock(hmem)
        return bool(user32.SetClipboardData(CF_UNICODETEXT, hmem))
    except Exception as exc:
        log.debug("set_clipboard_text failed: %s", exc)
        return False
    finally:
        user32.CloseClipboard()


def get_clipboard_image_b64(max_dim: int = 1600) -> tuple[str, str] | None:
    """Grab an image from clipboard, resize down if needed, and return ('image/png', base64)."""
    from PIL import Image, ImageGrab
    img = ImageGrab.grabclipboard()
    if img is None:
        return None
    if isinstance(img, list):
        # File path copied in Explorer
        if not img:
            return None
        try:
            img = Image.open(img[0])
        except Exception as exc:
            log.debug("Failed to open copied image path %s: %s", img[0], exc)
            return None
    if not isinstance(img, Image.Image):
        return None
    img = img.convert("RGB")
    if max(img.size) > max_dim:
        img.thumbnail((max_dim, max_dim))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "image/png", base64.b64encode(buf.getvalue()).decode("ascii")


class ClipboardWatcher:
    """Polls Win32 clipboard sequence number on a daemon thread and notifies on text changes."""

    def __init__(self, on_text, interval: float = 0.25):
        self._on_text = on_text
        self._interval = interval
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._last_seq = user32.GetClipboardSequenceNumber() if user32 is not None else 0
        self._last_text = ""
        self._last_time = 0.0

    def start(self):
        if user32 is None:
            return
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    def _run(self):
        while not self._stop.is_set():
            try:
                seq = user32.GetClipboardSequenceNumber()
                if seq != self._last_seq:
                    self._last_seq = seq
                    txt = get_clipboard_text()
                    now = time.monotonic()
                    # One Ctrl+C may write the clipboard twice; a later repeat is the user asking again.
                    if txt and (txt != self._last_text or now - self._last_time > 1.0):
                        self._last_text, self._last_time = txt, now
                        self._on_text(txt)
            except Exception as exc:
                log.warning("ClipboardWatcher error: %s", exc)
            time.sleep(self._interval)
