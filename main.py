"""Entry point for PoE2 Advisor (WebView2 desktop app)."""
from __future__ import annotations

import ctypes
import sys
import threading
import time
from pathlib import Path

from poe2advisor import __version__, config
from poe2advisor.app_api import Bridge


def _resource_path(rel: str) -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base = Path(sys._MEIPASS)
    else:
        base = Path(__file__).resolve().parent
    return base / rel


def _apply_win32_chrome(title: str, icon_path: Path) -> None:
    """Apply Windows 11 rounded corners, dark border, and custom window/taskbar icon."""
    try:
        user32 = ctypes.windll.user32
        dwmapi = ctypes.windll.dwmapi

        hwnd = 0
        for _ in range(30):
            hwnd = user32.FindWindowW(None, title)
            if hwnd:
                break
            time.sleep(0.1)
        if not hwnd:
            return

        # DWMWA_USE_IMMERSIVE_DARK_MODE = 20
        dark = ctypes.c_int(1)
        dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark), ctypes.sizeof(dark))

        # DWMWA_WINDOW_CORNER_PREFERENCE = 33, DWMWCP_ROUND = 2
        corner = ctypes.c_int(2)
        dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(corner), ctypes.sizeof(corner))

        # DWMWA_BORDER_COLOR = 34, BGR for #2c2c31 -> 0x00312C2C
        border_col = ctypes.c_int(0x00312C2C)
        dwmapi.DwmSetWindowAttribute(hwnd, 34, ctypes.byref(border_col), ctypes.sizeof(border_col))

        # Set small & big icons from icon.ico (IMAGE_ICON=1, LR_LOADFROMFILE=0x10)
        if icon_path.exists():
            ico_str = str(icon_path)
            WM_SETICON = 0x0080
            h_small = user32.LoadImageW(None, ico_str, 1, 16, 16, 0x0010)
            h_big = user32.LoadImageW(None, ico_str, 1, 32, 32, 0x0010)
            if h_small:
                user32.SendMessageW(hwnd, WM_SETICON, 0, h_small)
            if h_big:
                user32.SendMessageW(hwnd, WM_SETICON, 1, h_big)
    except Exception:
        pass


_SINGLE_INSTANCE_HANDLE = None
_ERROR_ALREADY_EXISTS = 183
_SW_RESTORE = 9


def _focus_existing_window() -> None:
    """Bring an already running PoE2 Advisor window to the foreground on Windows."""
    if not hasattr(ctypes, "windll"):
        return
    try:
        user32 = ctypes.windll.user32
        for title in ("PoE2 Порадник", "PoE2 Advisor"):
            hwnd = user32.FindWindowW(None, title)
            if hwnd:
                user32.ShowWindow(hwnd, _SW_RESTORE)
                user32.SetForegroundWindow(hwnd)
                return
    except Exception:
        pass


def _acquire_single_instance(name: str = "Local\\PoE2Advisor_SingleInstance_v1") -> bool:
    """Acquire a named Win32 mutex so only one instance runs at a time."""
    global _SINGLE_INSTANCE_HANDLE
    if not hasattr(ctypes, "windll"):
        return True
    try:
        from ctypes import wintypes
        kernel32 = ctypes.windll.kernel32
        kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
        kernel32.CreateMutexW.restype = wintypes.HANDLE
        kernel32.GetLastError.argtypes = []
        kernel32.GetLastError.restype = wintypes.DWORD
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL

        handle = kernel32.CreateMutexW(None, False, name)
        if not handle:
            return True
        if kernel32.GetLastError() == _ERROR_ALREADY_EXISTS:
            kernel32.CloseHandle(handle)
            _focus_existing_window()
            return False
        _SINGLE_INSTANCE_HANDLE = handle
        return True
    except Exception:
        return True


def _release_single_instance() -> None:
    """Release the single-instance Win32 mutex if held."""
    global _SINGLE_INSTANCE_HANDLE
    handle = _SINGLE_INSTANCE_HANDLE
    if not handle or not hasattr(ctypes, "windll"):
        _SINGLE_INSTANCE_HANDLE = None
        return
    try:
        ctypes.windll.kernel32.CloseHandle(handle)
    except Exception:
        pass
    finally:
        _SINGLE_INSTANCE_HANDLE = None


def main() -> None:
    index_path = _resource_path("poe2advisor/web/index.html")
    web_icon = _resource_path("poe2advisor/web/icon.png")
    ico_path = _resource_path("assets/icon.ico")
    settings = config.load()
    bridge = Bridge(settings)

    if "--smoke-test" in sys.argv:
        assert index_path.exists(), f"Missing UI file: {index_path}"
        assert web_icon.exists(), f"Missing web icon: {web_icon}"
        assert ico_path.exists(), f"Missing exe icon: {ico_path}"
        state = bridge.get_init_state()
        assert "settings" in state and "manual" in state
        if sys.stdout is not None:
            print("SMOKE OK")
        return

    if not _acquire_single_instance():
        return

    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(f"PoE2Advisor.App.{__version__}")
    except Exception:
        pass

    import webview

    title = "PoE2 Порадник" if settings.language == "uk" else "PoE2 Advisor"
    win = webview.create_window(
        title,
        url=index_path.as_uri(),
        js_api=bridge,
        width=1240,
        height=840,
        min_size=(960, 640),
        frameless=True,
        easy_drag=False,
        resizable=True,
        background_color="#141416",
    )
    bridge._attach_window(win)
    bridge._on_exit_hook = _release_single_instance

    def on_shown():
        threading.Thread(target=_apply_win32_chrome, args=(title, ico_path), daemon=True).start()

    def on_closed():
        bridge._stop_background()
        _release_single_instance()

    win.events.shown += on_shown
    win.events.closed += on_closed
    bridge._start_background()
    try:
        webview.start(gui="edgechromium")
    finally:
        _release_single_instance()


if __name__ == "__main__":
    main()
