"""Desktop lifecycle, Client.txt watcher, system tray, hotkeys, overlay preview, and window chrome."""
from __future__ import annotations

import logging
import os
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path

from .. import client_log, clipboard, config, i18n, logging_setup, manual, msix
from .. import hotkeys as hotkeys_mod
from .. import profiles as profiles_mod
from .. import tray as tray_mod
from .. import tree as tree_mod
from . import VERDICT_COLOR

log = logging.getLogger(__name__)


class DesktopServiceMixin:
    def _attach_window(self, win) -> None:
        self._win = win

    def _resolve_client_log(self) -> Path | None:
        custom = (self._s.client_log_path or "").strip()
        if custom:
            p = Path(custom)
            if p.is_file():
                return p
        return client_log.detect_client_log()

    def _restart_log_watcher(self) -> None:
        if self._log_watcher:
            self._log_watcher.stop()
            self._log_watcher = None
        if not self._s.watch_client_log:
            return
        p = self._resolve_client_log()
        if p:
            self._log_watcher = client_log.ClientLogWatcher(p, self._on_client_level_up)
            self._log_watcher.start()

    def _on_client_level_up(self, name: str, cls: str, level: int) -> None:
        if not self._s.watch_client_log:
            return
        name_l = name.strip().lower()
        norm_cls, norm_asc = tree_mod.normalize_class_ascendancy(cls, "")
        # Match active profile (manual or imported PoB2/OAuth build) first
        if (
            self._source in ("pob", "oauth")
            and self._build is not None
            and self._build.name
            and self._build.name.strip().lower() == name_l
        ):
            changed = False
            if level > int(self._build.level or 1):
                self._build.level = int(level)
                changed = True
            if norm_asc and (not self._build.ascendancy or self._build.class_name == norm_asc):
                if self._build.class_name != norm_cls or self._build.ascendancy != norm_asc:
                    self._build.class_name = norm_cls
                    self._build.ascendancy = norm_asc
                    changed = True
            elif norm_cls and (not self._build.class_name or self._build.class_name.lower() == "exile"):
                self._build.class_name = norm_cls
                changed = True
            if not changed:
                return
            a_dict = self._set_active_build(self._build, self._source, pob_code=self._active_pob_code)
            self._emit("level_up", {
                "name": name,
                "class_name": self._build.class_name,
                "ascendancy": self._build.ascendancy,
                "level": self._build.level,
                "manual": self._serialize_manual(),
                "analysis": a_dict,
                "profiles": self._serialize_profiles(),
            })
            if self._toast and self._s.show_popup:
                title = f"↑ {name}: Lv {self._build.level}"
                sub = "Рівень оновлено з Client.txt" if self._s.language == "uk" else "Level updated from Client.txt"
                self._toast.show_message(title, sub, "#e6c656", 3000)
            return

        if self._manual.name and self._manual.name.strip().lower() == name_l:
            changed = False
            if level > int(self._manual.level or 1):
                self._manual.level = int(level)
                changed = True
            if norm_asc and (not self._manual.ascendancy or self._manual.class_name == norm_asc):
                if self._manual.class_name != norm_cls or self._manual.ascendancy != norm_asc:
                    self._manual.class_name = norm_cls
                    self._manual.ascendancy = norm_asc
                    changed = True
            elif norm_cls and (not self._manual.class_name or self._manual.class_name.lower() == "exile"):
                self._manual.class_name = norm_cls
                changed = True
            if not changed:
                return
            self._save_manual()
            a_dict = None
            if self._source == "manual" or not self._build:
                a_dict = self._set_active_build(manual.to_build(self._manual), "manual")
            self._emit("level_up", {
                "name": name,
                "class_name": self._manual.class_name,
                "ascendancy": self._manual.ascendancy,
                "level": self._manual.level,
                "manual": self._serialize_manual(),
                "analysis": a_dict,
                "profiles": self._serialize_profiles(),
            })
            if self._toast and self._s.show_popup:
                title = f"↑ {name}: Lv {self._manual.level}"
                sub = "Рівень оновлено з Client.txt" if self._s.language == "uk" else "Level updated from Client.txt"
                self._toast.show_message(title, sub, "#5b9a62", 3000)
            return

        # Check non-active saved profiles; unknown party members are still ignored
        for entry in self._profiles_index.get("profiles", []):
            if entry["id"] == self._active_profile_id:
                continue
            if entry.get("name") and entry["name"].strip().lower() == name_l:
                m_path, _, _ = profiles_mod.profile_paths(entry["id"])
                other = manual.load(m_path)
                changed = False
                if level > int(entry.get("level") or 1) or level > int(other.level or 1):
                    other.level = max(int(level), int(other.level or 1))
                    changed = True
                if norm_asc and (not other.ascendancy or other.class_name == norm_asc):
                    if other.class_name != norm_cls or other.ascendancy != norm_asc:
                        other.class_name = norm_cls
                        other.ascendancy = norm_asc
                        changed = True
                elif norm_cls and (not other.class_name or other.class_name.lower() == "exile"):
                    other.class_name = norm_cls
                    changed = True
                if not changed:
                    return
                manual.save(other, m_path)
                profiles_mod.update_profile_meta(
                    self._profiles_index,
                    entry["id"],
                    name=other.name or entry["name"],
                    class_name=other.class_name or entry.get("class_name", ""),
                    level=other.level,
                    source=entry.get("source", "manual"),
                )
                self._emit("profiles_update", {
                    "profiles": self._serialize_profiles(),
                    "active_profile_id": self._active_profile_id,
                })
                return

    def _sync_char_from_client_log(self, recent: list[dict]) -> bool:
        if not recent:
            return False
        if self._source in ("pob", "oauth") and self._build is not None and self._build.name:
            name_l = self._build.name.strip().lower()
            entry = next((c for c in recent if str(c.get("name") or "").strip().lower() == name_l), None)
            if not entry:
                return False
            n_cls, n_asc = tree_mod.normalize_class_ascendancy(
                entry.get("raw_class") or entry.get("class_name") or "",
                entry.get("ascendancy") or "",
            )
            changed = False
            if n_asc and (not self._build.ascendancy or self._build.class_name == n_asc or self._build.class_name.lower() in ("", "exile")):
                if self._build.class_name != n_cls or self._build.ascendancy != n_asc:
                    self._build.class_name = n_cls
                    self._build.ascendancy = n_asc
                    changed = True
            elif n_cls and self._build.class_name.lower() in ("", "exile"):
                self._build.class_name = n_cls
                changed = True
            if int(entry.get("level") or 1) > int(self._build.level or 1):
                self._build.level = int(entry["level"])
                changed = True
            if changed:
                self._set_active_build(self._build, self._source, pob_code=self._active_pob_code)
            return changed

        if self._manual.name:
            name_l = self._manual.name.strip().lower()
            entry = next((c for c in recent if str(c.get("name") or "").strip().lower() == name_l), None)
            if not entry:
                return False
            n_cls, n_asc = tree_mod.normalize_class_ascendancy(
                entry.get("raw_class") or entry.get("class_name") or "",
                entry.get("ascendancy") or "",
            )
            changed = False
            if n_asc and (not self._manual.ascendancy or self._manual.class_name == n_asc or self._manual.class_name.lower() in ("", "exile")):
                if self._manual.class_name != n_cls or self._manual.ascendancy != n_asc:
                    self._manual.class_name = n_cls
                    self._manual.ascendancy = n_asc
                    changed = True
            elif n_cls and self._manual.class_name.lower() in ("", "exile"):
                self._manual.class_name = n_cls
                changed = True
            if int(entry.get("level") or 1) > int(self._manual.level or 1):
                self._manual.level = int(entry["level"])
                changed = True
            if changed:
                self._save_manual()
                if self._source == "manual" or not self._build:
                    self._set_active_build(manual.to_build(self._manual), "manual")
            return changed
        return False

    def scan_client_log(self) -> dict:
        p = self._resolve_client_log()
        chars = client_log.scan_recent_characters(p) if p else []
        synced = self._sync_char_from_client_log(chars)
        out = {"ok": True, "path": str(p) if p else "", "characters": chars, "synced": synced}
        if synced:
            out["manual"] = self._serialize_manual()
            out["analysis"] = self._serialize_analysis(self._analysis)
            out["profiles"] = self._serialize_profiles()
        return out

    def apply_client_character(self, name: str, class_name: str, level: int) -> dict:
        prev_name = self._manual.name.strip().lower()
        new_name = str(name or "").strip()
        self._manual.name = new_name
        if class_name:
            norm_cls, norm_asc = tree_mod.normalize_class_ascendancy(str(class_name or ""), "")
            self._manual.class_name = norm_cls
            if norm_asc:
                self._manual.ascendancy = norm_asc
            elif self._manual.ascendancy:
                asc_parent, _ = tree_mod.normalize_class_ascendancy("", self._manual.ascendancy)
                if prev_name != new_name.lower() or asc_parent != norm_cls:
                    self._manual.ascendancy = ""
        try:
            self._manual.level = max(1, int(level or 1))
        except (TypeError, ValueError):
            pass
        self._save_manual()
        a_dict = self._set_active_build(manual.to_build(self._manual), "manual")
        return {"ok": True, "manual": self._serialize_manual(), "analysis": a_dict, "profiles": self._serialize_profiles()}

    def _tray_active(self) -> bool:
        return bool(self._tray is not None and getattr(self._tray, "is_running", False))

    def _can_minimize_to_tray(self) -> bool:
        return bool(self._s.minimize_to_tray and self._tray_active())

    def _tray_state(self) -> dict:
        return {
            "language": self._s.language,
            "window_visible": not self._window_hidden,
            "watch_clipboard": self._s.watch_clipboard,
            "show_popup": self._s.show_popup,
            "auto_price_check": self._s.auto_price_check,
        }

    def _attach_tray(self, tray_obj) -> None:
        self._tray = tray_obj
        self._sync_tray()

    def _sync_tray(self) -> None:
        if self._tray_active():
            try:
                self._tray.refresh(self._tray_state())
            except Exception as exc:
                log.debug("Failed to refresh tray state: %s", exc)

    def _sync_toast_config(self) -> None:
        if self._toast is not None:
            try:
                self._toast.configure(
                    duration_sec=self._s.toast_duration_sec,
                    placement=self._s.toast_placement,
                    font_scale=self._s.toast_font_scale,
                    opacity=self._s.toast_opacity,
                    dismiss_esc=self._s.hotkey_dismiss_esc,
                )
            except Exception as exc:
                log.debug("Failed to configure toast: %s", exc)

    def _sync_hotkeys(self) -> None:
        if self._hotkeys is None:
            return
        self._hotkey_status = self._hotkeys.update({
            "toggle_window": (self._s.hotkey_toggle_window, self._toggle_window),
            "toggle_overlay": (self._s.hotkey_toggle_overlay, self._toggle_overlay_shortcut),
        })

    def _show_window(self) -> None:
        self._window_hidden = False
        win = self._win
        if win is not None:
            native = getattr(win, "native", None)
            if native is not None and sys.platform == "win32":
                try:
                    import ctypes

                    from System import Func, Type

                    def _do_show():
                        native.Show()
                        if str(native.WindowState) == "Minimized":
                            import System.Windows.Forms as WinForms
                            native.WindowState = WinForms.FormWindowState.Normal
                        native.TopMost = True
                        native.TopMost = False
                        native.Activate()
                        try:
                            ctypes.windll.user32.SetForegroundWindow(native.Handle.ToInt64())
                        except Exception as exc:
                            log.debug("SetForegroundWindow failed: %s", exc)

                    if getattr(native, "InvokeRequired", False):
                        native.Invoke(Func[Type](_do_show))
                    else:
                        _do_show()
                except Exception as exc:
                    log.debug("Native show failed, falling back to win.show(): %s", exc)
                    try:
                        win.show()
                    except Exception as exc2:
                        log.debug("win.show() fallback failed: %s", exc2)
            elif hasattr(win, "show"):
                try:
                    win.show()
                except Exception as exc:
                    log.debug("win.show() failed: %s", exc)
            elif hasattr(win, "restore"):
                try:
                    win.restore()
                except Exception as exc:
                    log.debug("win.restore() failed: %s", exc)
        self._sync_tray()

    def _hide_window(self, from_gui_thread: bool = False) -> None:
        self._window_hidden = True
        win = self._win
        if win is not None:
            native = getattr(win, "native", None)
            if native is not None and sys.platform == "win32":
                try:
                    if from_gui_thread:
                        native.Hide()
                    else:
                        from System import Func, Type
                        if getattr(native, "InvokeRequired", False):
                            native.Invoke(Func[Type](native.Hide))
                        else:
                            native.Hide()
                except Exception as exc:
                    log.debug("Native hide failed, falling back to win.hide(): %s", exc)
                    try:
                        win.hide()
                    except Exception as exc2:
                        log.debug("win.hide() fallback failed: %s", exc2)
            elif hasattr(win, "hide"):
                try:
                    win.hide()
                except Exception as exc:
                    log.debug("win.hide() failed: %s", exc)
            elif hasattr(win, "minimize"):
                try:
                    win.minimize()
                except Exception as exc:
                    log.debug("win.minimize() failed: %s", exc)
        if not self._tray_notified and self._tray_active():
            self._tray_notified = True
            try:
                self._tray.notify_minimized(self._s.language)
            except Exception as exc:
                log.debug("Tray notify_minimized failed: %s", exc)
        self._sync_tray()

    def _toggle_window(self) -> None:
        win = self._win
        visible = not self._window_hidden
        if win is not None:
            native = getattr(win, "native", None)
            if native is not None and sys.platform == "win32":
                try:
                    visible = bool(native.Visible) and str(native.WindowState) != "Minimized"
                except Exception as exc:
                    log.debug("Failed to inspect native WindowState: %s", exc)
        if visible:
            self._hide_window()
        else:
            self._show_window()

    def _toggle_setting_from_tray(self, field_name: str) -> None:
        if field_name not in ("watch_clipboard", "show_popup", "auto_price_check"):
            return
        new_val = not bool(getattr(self._s, field_name))
        setattr(self._s, field_name, new_val)
        config.save(self._s)
        if field_name == "show_popup" and not new_val and self._toast is not None:
            try:
                self._toast.hide()
            except Exception as exc:
                log.debug("Failed to hide toast: %s", exc)
        self._sync_tray()
        self._emit("settings_updated", self._serialize_settings())

    def _toggle_overlay_shortcut(self) -> None:
        self._toggle_setting_from_tray("show_popup")
        enabled = bool(self._s.show_popup)
        if self._s.language == "uk":
            title = "Міні-вікно: УВІМК" if enabled else "Міні-вікно: ВИМК"
        else:
            title = "Overlay: ON" if enabled else "Overlay: OFF"
        color = "#5b9a62" if enabled else "#aaaaaa"
        if enabled and self._toast is not None:
            try:
                self._toast.show_message(title, self._s.hotkey_toggle_overlay or "", color, 1500)
            except Exception as exc:
                log.debug("Failed to show overlay toggle toast: %s", exc)
        self._emit("tray_notice", {"message": title, "kind": "ok" if enabled else "info"})

    def _handle_window_closing(self) -> bool:
        if not self._allow_close and self._can_minimize_to_tray():
            self._hide_window(from_gui_thread=True)
            return False
        return True

    def _quit_app(self) -> None:
        self._allow_close = True
        self._stop_background()
        if self._win:
            try:
                self._win.destroy()
            except Exception as exc:
                log.debug("win.destroy() failed on quit: %s", exc)

    def _start_background(self) -> None:
        from ..popup import CompareToast

        self._toast = CompareToast()
        self._sync_toast_config()
        self._toast.start()
        self._watcher = clipboard.ClipboardWatcher(self._on_clipboard_change)
        self._watcher.start()
        self._restart_log_watcher()
        self._hotkeys = hotkeys_mod.HotkeyManager()
        self._hotkeys.start()
        self._sync_hotkeys()
        if sys.platform == "win32" and self._s.start_with_windows and not msix.is_packaged():
            try:
                tray_mod.set_start_with_windows(True)
            except Exception as exc:
                log.warning("Failed to ensure startup registry entry: %s", exc)
        threading.Thread(target=self._load_leagues_bg, daemon=True).start()
        if not msix.is_packaged():
            threading.Thread(target=self._check_updates_bg, daemon=True).start()

    def _stop_background(self) -> None:
        if self._hotkeys:
            try:
                self._hotkeys.stop()
            except Exception as exc:
                log.debug("Failed to stop hotkeys: %s", exc)
            self._hotkeys = None
        if self._tray:
            try:
                self._tray.stop()
            except Exception as exc:
                log.debug("Failed to stop tray: %s", exc)
        if self._watcher:
            self._watcher.stop()
        if self._log_watcher:
            self._log_watcher.stop()
        if self._toast:
            self._toast.stop()

    def open_url(self, url: str) -> dict:
        if url and url.startswith(("https://", "http://")):
            webbrowser.open(url)
            return {"ok": True}
        return {"ok": False}

    def open_logs_folder(self) -> dict:
        logging_setup.flush_logging()
        target = config.logs_dir()
        try:
            if os.name == "nt":
                os.startfile(str(target))  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(target)])
            else:
                subprocess.Popen(["xdg-open", str(target)])
            return {"ok": True, "path": str(target)}
        except Exception as exc:
            log.warning("Failed to open logs folder %s: %s", target, exc)
            return {"ok": False, "error": i18n.t("logs_open_err", err=str(exc)), "path": str(target)}

    def open_startup_settings(self) -> dict:
        if os.name != "nt":
            return {"ok": False, "error": "Windows only"}
        uri = "ms-settings:startupapps"
        try:
            os.startfile(uri)  # type: ignore[attr-defined]
            return {"ok": True, "uri": uri}
        except Exception as exc:
            log.warning("Failed to open startup settings (%s): %s", uri, exc)
            return {"ok": False, "error": str(exc)}

    def get_clipboard_text(self) -> dict:
        return {"ok": True, "text": clipboard.get_clipboard_text()}

    def copy_text(self, text: str) -> dict:
        ok = clipboard.set_clipboard_text(str(text))
        return {"ok": ok}

    def preview_toast(self, opts: dict | None = None) -> dict:
        o = opts if isinstance(opts, dict) else {}
        tmp = config.Settings(
            toast_duration_sec=o.get("duration_sec", self._s.toast_duration_sec),
            toast_placement=str(o.get("placement", self._s.toast_placement) or "cursor"),
            toast_font_scale=o.get("font_scale", self._s.toast_font_scale),
            toast_opacity=o.get("opacity", self._s.toast_opacity),
        )
        config.clamp_overlay_settings(tmp)
        shown = False
        if self._toast is not None:
            is_uk = self._s.language == "uk"
            slot_lbl = i18n.slot("Helmet")
            verdict = "Схоже на апгрейд" if is_uk else "Looks like an upgrade"
            price_line = i18n.t("price_line", text="~12 exalted (preview)" if not is_uk else "~12 exalted (приклад)")
            rows = [
                ("Life", "+85", "#5b9a62"),
                ("Fire Res", "+38%", "#5b9a62"),
                ("Armour", "+140", "#5b9a62"),
            ]
            self._toast.show_comparison(
                "Doom Crown",
                slot_lbl,
                verdict,
                VERDICT_COLOR["up"],
                rows,
                duration_ms=int(round(tmp.toast_duration_sec * 1000)),
                price_line=price_line,
                style_override={
                    "placement": tmp.toast_placement,
                    "font_scale": tmp.toast_font_scale,
                    "opacity": tmp.toast_opacity,
                },
            )
            shown = True
        return {
            "ok": True,
            "shown": shown,
            "placement": tmp.toast_placement,
            "duration_sec": tmp.toast_duration_sec,
            "font_scale": tmp.toast_font_scale,
            "opacity": tmp.toast_opacity,
        }

    def win_minimize(self) -> dict:
        if self._can_minimize_to_tray():
            self._hide_window()
            return {"ok": True, "minimized_to_tray": True}
        if self._win:
            try:
                self._win.minimize()
            except Exception as exc:
                log.debug("win.minimize() failed: %s", exc)
        return {"ok": True, "minimized_to_tray": False}

    def win_toggle_maximize(self) -> dict:
        if self._win:
            try:
                # Snap, title bar double-click and Win+arrows change the state without this method.
                native = getattr(self._win, "native", None)
                if native is not None:
                    self._is_max = str(native.WindowState) == "Maximized"
                if self._is_max:
                    self._win.restore()
                    self._is_max = False
                else:
                    self._win.maximize()
                    self._is_max = True
            except Exception as exc:
                log.debug("win_toggle_maximize failed: %s", exc)
        return {"ok": True, "maximized": self._is_max}

    def win_close(self) -> dict:
        if self._can_minimize_to_tray():
            self._hide_window()
            return {"ok": True, "minimized_to_tray": True}
        self._quit_app()
        return {"ok": True, "minimized_to_tray": False}
