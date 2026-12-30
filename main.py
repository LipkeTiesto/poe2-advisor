"""Entry point for PoE2 Advisor (WebView2 desktop app)."""
from __future__ import annotations

import ctypes
import logging
import mimetypes
import sys
import threading
import time
from pathlib import Path

from poe2advisor import __version__, config, logging_setup, msix
from poe2advisor.app_api import Bridge

log = logging.getLogger("poe2advisor.main")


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
    except Exception as exc:
        log.debug("Failed to apply Win32 chrome: %s", exc)


_WNDPROC_REF = None  # keeps the ctypes callback alive as long as the window


def _enable_native_frame(win, on_session_end=None) -> None:
    """Give the frameless window native drag, edge resize, Snap and double-click maximize.

    Must run on the GUI thread before the page loads (pywebview's ``before_show``).
    """
    global _WNDPROC_REF
    from ctypes import wintypes

    form = win.native

    # The page marks its title bar with CSS `app-region: drag`. The setting applies from the
    # next navigation, and pywebview starts the first one inside its own handler of this event.
    def on_core_ready(sender, args):
        if args.IsSuccess:
            try:
                sender.CoreWebView2.Settings.IsNonClientRegionSupportEnabled = True
            except Exception as exc:
                log.debug("WebView2 non-client region support unavailable: %s", exc)

    form.webview.CoreWebView2InitializationCompleted += on_core_ready

    LRESULT = ctypes.c_ssize_t
    WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
    user32 = ctypes.WinDLL("user32")  # own instance: argtypes must not leak into pywebview's windll
    user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowLongPtrW.restype = LRESULT
    user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, LRESULT]
    user32.SetWindowLongPtrW.restype = LRESULT
    user32.CallWindowProcW.argtypes = [LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.CallWindowProcW.restype = LRESULT
    user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
    user32.IsZoomed.argtypes = [wintypes.HWND]
    user32.IsIconic.argtypes = [wintypes.HWND]
    user32.GetDpiForWindow.argtypes = [wintypes.HWND]

    GWL_STYLE, GWLP_WNDPROC = -16, -4
    WM_QUERYENDSESSION, WM_ENDSESSION = 0x0011, 0x0016
    WM_WINDOWPOSCHANGING, WM_WINDOWPOSCHANGED = 0x0046, 0x0047
    WM_NCDESTROY, WM_NCCALCSIZE, WM_NCHITTEST = 0x0082, 0x0083, 0x0084
    HTCLIENT, HTCAPTION, HTTOP = 1, 2, 12
    hwnd = form.Handle.ToInt64()
    old_proc = user32.GetWindowLongPtrW(hwnd, GWLP_WNDPROC)

    class WINDOWPOS(ctypes.Structure):
        _fields_ = [("hwnd", wintypes.HWND), ("after", wintypes.HWND)] + [
            (n, ctypes.c_int) for n in ("x", "y", "cx", "cy")
        ] + [("flags", wintypes.UINT)]

    was_normal, restoring = True, False

    def wnd_proc(h, msg, wparam, lparam):
        nonlocal was_normal, restoring
        if msg in (WM_QUERYENDSESSION, WM_ENDSESSION) and on_session_end is not None:
            try:
                on_session_end()
            except Exception as exc:
                log.debug("Session end callback failed: %s", exc)
        if msg == WM_WINDOWPOSCHANGED:
            # Windows has already restored the right size. WinForms then sets its own, computed
            # without a frame, and the window would shrink on every restore: ignore that one.
            normal = not (user32.IsZoomed(h) or user32.IsIconic(h))
            restoring, was_normal = normal and not was_normal, normal
            try:
                return user32.CallWindowProcW(old_proc, h, msg, wparam, lparam)
            finally:
                restoring = False
        if msg == WM_WINDOWPOSCHANGING and restoring:
            ctypes.cast(lparam, ctypes.POINTER(WINDOWPOS)).contents.flags |= 0x0003  # NOSIZE | NOMOVE
        if msg == WM_NCCALCSIZE and wparam:
            # Keep the invisible left/right/bottom resize borders, drop the system caption.
            rect = ctypes.cast(lparam, ctypes.POINTER(wintypes.RECT)).contents
            top = rect.top
            result = user32.CallWindowProcW(old_proc, h, msg, wparam, lparam)
            if user32.IsZoomed(h):  # a maximized window hangs over the screen by its frame
                dpi = user32.GetDpiForWindow(h)
                top += user32.GetSystemMetricsForDpi(33, dpi) + user32.GetSystemMetricsForDpi(92, dpi)
            rect.top = top
            return result
        if msg == WM_NCDESTROY:
            user32.SetWindowLongPtrW(h, GWLP_WNDPROC, old_proc)
        result = user32.CallWindowProcW(old_proc, h, msg, wparam, lparam)
        if msg == WM_NCHITTEST and result == HTCLIENT:
            # Only the strip above the web view belongs to the form itself.
            return HTCAPTION if user32.IsZoomed(h) else HTTOP
        return result

    _WNDPROC_REF = WNDPROC(wnd_proc)
    user32.SetWindowLongPtrW(hwnd, GWLP_WNDPROC, ctypes.cast(_WNDPROC_REF, ctypes.c_void_p).value)

    # WS_CAPTION | WS_SYSMENU | WS_THICKFRAME | WS_MINIMIZEBOX | WS_MAXIMIZEBOX
    style = user32.GetWindowLongPtrW(hwnd, GWL_STYLE) | 0x00CF0000
    user32.SetWindowLongPtrW(hwnd, GWL_STYLE, style)

    from System.Windows.Forms import Padding, Screen

    form.Padding = Padding(0, round(4 * user32.GetDpiForWindow(hwnd) / 96), 0, 0)

    user32.SetWindowPos(hwnd, None, 0, 0, 0, 0, 0x0037)  # NOSIZE | NOMOVE | NOZORDER | NOACTIVATE | FRAMECHANGED

    # Keep the whole window, title bar included, inside the work area.
    area = Screen.FromControl(form).WorkingArea
    w, h = min(form.Width, area.Width), min(form.Height, area.Height)
    x, y = area.X + (area.Width - w) // 2, area.Y + (area.Height - h) // 2
    form.SetBounds(x, y, w, h)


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
    except Exception as exc:
        log.debug("Failed to focus existing window: %s", exc)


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
    except Exception as exc:
        log.warning("Failed to acquire single-instance mutex: %s", exc)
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
    except Exception as exc:
        log.debug("Failed to close single-instance mutex handle: %s", exc)
    finally:
        _SINGLE_INSTANCE_HANDLE = None


def main() -> None:
    smoke = "--smoke-test" in sys.argv
    logging_setup.setup_logging(install_hooks=not smoke)
    log.info(
        "Starting PoE2 Advisor v%s (platform=%s, smoke=%s, packaged=%s)",
        __version__,
        sys.platform,
        smoke,
        msix.is_packaged(),
    )

    mimetypes.add_type("application/javascript", ".js")
    mimetypes.add_type("application/javascript", ".mjs")
    mimetypes.add_type("text/css", ".css")

    index_path = _resource_path("poe2advisor/web/index.html")
    web_icon = _resource_path("poe2advisor/web/icon.png")
    ico_path = _resource_path("assets/icon.ico")
    settings = config.load()
    bridge = Bridge(settings)

    if smoke:
        try:
            assert index_path.exists(), f"Missing UI file: {index_path}"
            assert _resource_path("poe2advisor/web/app.js").exists(), "Missing web entrypoint: app.js"
            assert web_icon.exists(), f"Missing web icon: {web_icon}"
            assert ico_path.exists(), f"Missing exe icon: {ico_path}"
            for rel in (
                "poe2advisor/web/js/state.js",
                "poe2advisor/web/js/i18n.js",
                "poe2advisor/web/js/api.js",
                "poe2advisor/web/js/markdown.js",
                "poe2advisor/web/js/tree_canvas.js",
                "poe2advisor/data/explain_badges.json",
                "poe2advisor/data/explain_currency.json",
                "poe2advisor/data/explain_items.json",
                "poe2advisor/data/explain_gems.json",
            ):
                p = _resource_path(rel)
                assert p.exists(), f"Missing required asset: {p}"
            state = bridge.get_init_state()
            assert "settings" in state and "manual" in state
            log.info("Smoke test OK")
            if sys.stdout is not None:
                print("SMOKE OK")
        finally:
            logging_setup.close_logging()
        return

    if not _acquire_single_instance():
        log.info("Another instance is already running; exiting")
        logging_setup.close_logging()
        return

    if not msix.is_packaged():
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(f"PoE2Advisor.App.{__version__}")
        except Exception as exc:
            log.debug("Failed to set AppUserModelID: %s", exc)

    import webview

    from poe2advisor.tray import SystemTray

    start_minimized = "--minimized" in sys.argv and sys.platform == "win32"
    title = "PoE2 Порадник" if settings.language == "uk" else "PoE2 Advisor"
    win = webview.create_window(
        title,
        url=str(index_path),
        js_api=bridge,
        width=1240,
        height=840,
        min_size=(976, 652),  # 960x640 for the page plus the resize borders
        frameless=True,
        easy_drag=False,
        resizable=True,
        hidden=start_minimized,
        background_color="#141416",
    )
    bridge._window_hidden = start_minimized
    bridge._attach_window(win)
    bridge._on_exit_hook = _release_single_instance

    def on_shown():
        threading.Thread(target=_apply_win32_chrome, args=(title, ico_path), daemon=True).start()

    def on_closed():
        bridge._stop_background()
        _release_single_instance()

    def on_before_show():
        if sys.platform == "win32":
            _enable_native_frame(win, on_session_end=lambda: setattr(bridge, "_allow_close", True))
            tray = SystemTray(
                win.native,
                ico_path,
                callbacks={
                    "toggle_window": bridge._toggle_window,
                    "toggle_watch": lambda: bridge._toggle_setting_from_tray("watch_clipboard"),
                    "toggle_overlay": lambda: bridge._toggle_setting_from_tray("show_popup"),
                    "toggle_auto_price": lambda: bridge._toggle_setting_from_tray("auto_price_check"),
                    "exit": bridge._quit_app,
                },
            )
            if tray.start(bridge._tray_state()):
                bridge._attach_tray(tray)
            elif start_minimized:
                bridge._window_hidden = False
                threading.Timer(0.25, bridge._show_window).start()

    def on_closing():
        return bridge._handle_window_closing()

    def on_minimized():
        if bridge._can_minimize_to_tray():
            bridge._hide_window()

    win.events.before_show += on_before_show
    win.events.shown += on_shown
    win.events.closing += on_closing
    win.events.minimized += on_minimized
    win.events.closed += on_closed
    bridge._start_background()
    try:
        webview.start(gui="edgechromium", http_server=True)
    finally:
        bridge._stop_background()
        _release_single_instance()
        log.info("PoE2 Advisor shutting down")
        logging_setup.close_logging()


if __name__ == "__main__":
    main()
