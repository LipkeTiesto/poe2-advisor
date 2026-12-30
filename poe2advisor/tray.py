"""Windows System Tray integration (WinForms NotifyIcon) and Run-at-Startup registry helpers."""
from __future__ import annotations

import logging
import sys
import threading
from collections.abc import Callable
from pathlib import Path

log = logging.getLogger(__name__)

RUN_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE_NAME = "PoE2Advisor"


def _safe_call(cb: Callable[[], None] | None) -> None:
    if cb is None:
        return
    try:
        cb()
    except Exception as exc:
        log.warning("Tray callback failed: %s", exc)


def startup_command(
    executable: str | None = None,
    frozen: bool | None = None,
    main_script: Path | None = None,
) -> str:
    """Build the HKCU Run command line launching PoE2 Advisor minimized to tray."""
    exe = Path(executable if executable is not None else sys.executable)
    is_frozen = bool(getattr(sys, "frozen", False)) if frozen is None else bool(frozen)
    if is_frozen:
        return f'"{exe.resolve()}" --minimized'
    pythonw = exe.with_name("pythonw.exe")
    launcher = pythonw if pythonw.is_file() else exe
    script = main_script if main_script is not None else (Path(__file__).resolve().parent.parent / "main.py")
    return f'"{launcher.resolve()}" "{script.resolve()}" --minimized'


def get_start_with_windows(winreg_mod=None) -> bool:
    """Return True if the HKCU Run startup value for PoE2Advisor exists."""
    if winreg_mod is None:
        if sys.platform != "win32":
            return False
        import winreg as winreg_mod
    try:
        with winreg_mod.OpenKey(winreg_mod.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg_mod.KEY_READ) as key:
            val, _ = winreg_mod.QueryValueEx(key, RUN_VALUE_NAME)
            return bool(val)
    except OSError:
        return False
    except Exception as exc:
        log.debug("Failed to read startup registry value: %s", exc)
        return False


def set_start_with_windows(enabled: bool, command: str | None = None, winreg_mod=None) -> bool:
    """Create or remove the HKCU Run startup entry for PoE2Advisor."""
    if winreg_mod is None:
        if sys.platform != "win32":
            return False
        import winreg as winreg_mod
    try:
        if enabled:
            cmd = command or startup_command()
            with winreg_mod.CreateKey(winreg_mod.HKEY_CURRENT_USER, RUN_REG_PATH) as key:
                winreg_mod.SetValueEx(key, RUN_VALUE_NAME, 0, winreg_mod.REG_SZ, cmd)
            return True
        try:
            with winreg_mod.OpenKey(winreg_mod.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg_mod.KEY_SET_VALUE) as key:
                try:
                    winreg_mod.DeleteValue(key, RUN_VALUE_NAME)
                except FileNotFoundError:
                    pass
        except FileNotFoundError:
            pass
        return True
    except Exception as exc:
        log.warning("Failed to update startup registry value: %s", exc)
        return False


def tray_labels(lang: str, window_visible: bool = True) -> dict[str, str]:
    """Return localized tray tooltip, menu labels, and minimized balloon copy."""
    if lang == "uk":
        return {
            "tooltip": "PoE2 Порадник",
            "toggle_window": "Сховати вікно" if window_visible else "Відкрити вікно",
            "watch_clipboard": "Стежити за Ctrl+C",
            "show_popup": "Міні-вікно поверх гри",
            "auto_price_check": "Авто-перевірка ціни",
            "exit": "Вихід",
            "minimized_title": "PoE2 Порадник",
            "minimized_body": "Працює у фоні в системному треї. Клікни по іконці, щоб відкрити.",
        }
    return {
        "tooltip": "PoE2 Advisor",
        "toggle_window": "Hide Window" if window_visible else "Show Window",
        "watch_clipboard": "Watch Ctrl+C",
        "show_popup": "Overlay",
        "auto_price_check": "Auto Price Check",
        "exit": "Exit",
        "minimized_title": "PoE2 Advisor",
        "minimized_body": "Still running in the system tray. Click the tray icon to reopen.",
    }


class SystemTray:
    """WinForms NotifyIcon hosted on the existing pywebview BrowserForm GUI thread."""

    def __init__(self, form, icon_path: Path, callbacks: dict[str, Callable[[], None]]):
        self._form = form
        self._icon_path = Path(icon_path)
        self._callbacks = dict(callbacks or {})
        self.is_running: bool = False
        self._notify_icon = None
        self._menu = None
        self._icon_obj = None
        self._items: dict[str, object] = {}
        self._handlers: list[object] = []

    def _invoke(self, fn: Callable[[], None]) -> bool:
        form = self._form
        if form is None:
            return False
        try:
            if getattr(form, "IsDisposed", False):
                return False
            from System import Func, Type

            if getattr(form, "InvokeRequired", False):
                form.Invoke(Func[Type](fn))
            else:
                fn()
            return True
        except Exception as exc:
            log.debug("Tray UI invoke failed: %s", exc)
            return False

    def _dispatch(self, key: str) -> None:
        cb = self._callbacks.get(key)
        if cb is not None:
            threading.Thread(target=_safe_call, args=(cb,), daemon=True).start()

    def start(self, state: dict) -> bool:
        if sys.platform != "win32" or self._form is None:
            return False
        ok = False

        def _create() -> None:
            nonlocal ok
            import System.Windows.Forms as WinForms
            from System.Drawing import Font, FontStyle, Icon, SystemIcons

            labels = tray_labels(
                str(state.get("language") or "uk"),
                bool(state.get("window_visible", True)),
            )

            menu = WinForms.ContextMenuStrip()

            mi_toggle = WinForms.ToolStripMenuItem(labels["toggle_window"])
            try:
                mi_toggle.Font = Font(mi_toggle.Font, FontStyle.Bold)
            except Exception as exc:
                log.debug("Failed to bold tray menu item: %s", exc)
            mi_watch = WinForms.ToolStripMenuItem(labels["watch_clipboard"])
            mi_watch.Checked = bool(state.get("watch_clipboard", True))
            mi_overlay = WinForms.ToolStripMenuItem(labels["show_popup"])
            mi_overlay.Checked = bool(state.get("show_popup", True))
            mi_price = WinForms.ToolStripMenuItem(labels["auto_price_check"])
            mi_price.Checked = bool(state.get("auto_price_check", False))
            mi_exit = WinForms.ToolStripMenuItem(labels["exit"])

            def h_toggle(_s, _e):
                self._dispatch("toggle_window")

            def h_watch(_s, _e):
                self._dispatch("toggle_watch")

            def h_overlay(_s, _e):
                self._dispatch("toggle_overlay")

            def h_price(_s, _e):
                self._dispatch("toggle_auto_price")

            def h_exit(_s, _e):
                self._dispatch("exit")

            mi_toggle.Click += h_toggle
            mi_watch.Click += h_watch
            mi_overlay.Click += h_overlay
            mi_price.Click += h_price
            mi_exit.Click += h_exit

            menu.Items.Add(mi_toggle)
            menu.Items.Add(WinForms.ToolStripSeparator())
            menu.Items.Add(mi_watch)
            menu.Items.Add(mi_overlay)
            menu.Items.Add(mi_price)
            menu.Items.Add(WinForms.ToolStripSeparator())
            menu.Items.Add(mi_exit)

            ni = WinForms.NotifyIcon()
            if self._icon_path.is_file():
                self._icon_obj = Icon(str(self._icon_path))
                ni.Icon = self._icon_obj
            else:
                ni.Icon = SystemIcons.Application
            ni.Text = labels["tooltip"][:63]
            ni.ContextMenuStrip = menu

            def _on_mouse_click(_sender, args) -> None:
                if args.Button == WinForms.MouseButtons.Left:
                    self._dispatch("toggle_window")

            ni.MouseClick += _on_mouse_click
            ni.Visible = True

            self._menu = menu
            self._notify_icon = ni
            self._items = {
                "toggle_window": mi_toggle,
                "watch_clipboard": mi_watch,
                "show_popup": mi_overlay,
                "auto_price_check": mi_price,
                "exit": mi_exit,
            }
            self._handlers = [h_toggle, h_watch, h_overlay, h_price, h_exit, _on_mouse_click]
            self.is_running = True
            ok = True

        try:
            self._invoke(_create)
        except Exception as exc:
            log.warning("Failed to start SystemTray: %s", exc)
            return False
        return ok

    def refresh(self, state: dict) -> None:
        if not self.is_running or self._notify_icon is None:
            return

        def _update() -> None:
            ni = self._notify_icon
            if ni is None:
                return
            labels = tray_labels(
                str(state.get("language") or "uk"),
                bool(state.get("window_visible", True)),
            )
            ni.Text = labels["tooltip"][:63]
            self._items["toggle_window"].Text = labels["toggle_window"]
            self._items["watch_clipboard"].Text = labels["watch_clipboard"]
            self._items["watch_clipboard"].Checked = bool(state.get("watch_clipboard", True))
            self._items["show_popup"].Text = labels["show_popup"]
            self._items["show_popup"].Checked = bool(state.get("show_popup", True))
            self._items["auto_price_check"].Text = labels["auto_price_check"]
            self._items["auto_price_check"].Checked = bool(state.get("auto_price_check", False))
            self._items["exit"].Text = labels["exit"]

        self._invoke(_update)

    def notify_minimized(self, lang: str) -> None:
        if not self.is_running or self._notify_icon is None:
            return

        def _balloon() -> None:
            ni = self._notify_icon
            if ni is None:
                return
            import System.Windows.Forms as WinForms

            labels = tray_labels(lang)
            ni.ShowBalloonTip(2500, labels["minimized_title"], labels["minimized_body"], WinForms.ToolTipIcon.Info)

        self._invoke(_balloon)

    def stop(self) -> None:
        if not self.is_running and self._notify_icon is None:
            return

        def _dispose() -> None:
            ni = self._notify_icon
            menu = self._menu
            icon_obj = self._icon_obj
            self._notify_icon = None
            self._menu = None
            self._icon_obj = None
            self._items = {}
            self._handlers = []
            if ni is not None:
                try:
                    ni.Visible = False
                except Exception as exc:
                    log.debug("Tray icon hide failed: %s", exc)
                try:
                    ni.Dispose()
                except Exception as exc:
                    log.debug("Tray icon dispose failed: %s", exc)
            if menu is not None:
                try:
                    menu.Dispose()
                except Exception as exc:
                    log.debug("Tray menu dispose failed: %s", exc)
            if icon_obj is not None:
                try:
                    icon_obj.Dispose()
                except Exception as exc:
                    log.debug("Tray Icon dispose failed: %s", exc)

        try:
            self._invoke(_dispose)
        finally:
            self.is_running = False
