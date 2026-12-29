"""pywebview JS bridge connecting the minimalist dark WebView2 UI to Python backend modules."""
from __future__ import annotations

import base64
import io
import json
import os
import sys
import threading
import time
import webbrowser
from collections import deque
from dataclasses import asdict

from pathlib import Path

from . import __version__
from . import analysis as analysis_mod
from . import (
    client_log,
    clipboard,
    config,
    goals as goals_mod,
    hotkeys as hotkeys_mod,
    i18n,
    llm,
    manual,
    oauth,
    pob,
    profiles as profiles_mod,
    prompts,
    trade,
    tray as tray_mod,
    tree as tree_mod,
    updater,
)
from .compare import Comparison, compare, res_after
from .items import GEAR_SLOTS, STAT_LABELS, empty_sockets, extract_stats, parse_game_item

VERDICT_COLOR = {
    "up": "#5b9a62",
    "up_unmet": "#d4a72c",
    "side": "#d4a72c",
    "down": "#e06a6c",
    "check_unique": "#d9813a",
    "mismatch": "#d4a72c",
    "unid": "#d4a72c",
    "noslot": "#aaaaaa",
    "nobuild": "#aaaaaa",
    "blocked": "#aaaaaa",
}


class Bridge:
    """Exposed to JavaScript via pywebview js_api.
    All internal attributes and helpers MUST start with '_' so pywebview ignores them.
    """

    def __init__(self, settings: config.Settings | None = None):
        self._s = settings or config.load()
        i18n.set_lang(self._s.language)
        self._profiles_index = profiles_mod.load_index()
        self._active_profile_id: str = self._profiles_index["active_id"]
        m_path, g_path, c_path = profiles_mod.profile_paths(self._active_profile_id)
        self._manual = manual.load(m_path)
        self._goals: list[goals_mod.Goal] = goals_mod.load(g_path)
        chat_data = profiles_mod.load_chat(c_path)
        self._build: pob.Build | None = None
        self._analysis: analysis_mod.Analysis | None = None
        self._source: str = self._s.active_source or "manual"
        self._active_pob_code: str = ""
        self._chat_history: list[dict] = list(chat_data["history"])
        self._chat_started_direct: bool = bool(chat_data["started_direct"])
        self._first_direct_q: str = str(chat_data["first_direct_q"])
        self._chat_char_snap: dict | None = chat_data.get("char_snap")
        self._ai_passive_specs: list[dict] = list(chat_data.get("ai_passives") or [])
        self._last_failed_ai: dict | None = None
        self._trade_rows: list[trade.TradeSearch] = []
        self._last_compare: Comparison | None = None
        self._compare_seq: int = 0
        # ponytail: last Ctrl+C items of this session only, save them to disk if someone misses them
        self._history: deque[dict] = deque(maxlen=30)  # newest first: {"id", "item", "price"}
        self._history_id: int = 0
        self._last_price_check: dict | None = None
        self._update_info: dict | None = None
        self._capture_mode: bool = False
        self._leagues: list[str] = [self._s.league] if self._s.league else ["Standard"]
        self._tree_payload_cache: dict[str, dict] = {}
        self._win = None
        self._toast = None
        self._tray = None
        self._hotkeys: hotkeys_mod.HotkeyManager | None = None
        self._hotkey_status: dict[str, str] = {}
        self._allow_close: bool = False
        self._window_hidden: bool = False
        self._tray_notified: bool = False
        self._watcher: clipboard.ClipboardWatcher | None = None
        self._log_watcher: client_log.ClientLogWatcher | None = None
        self._on_exit_hook = None
        self._lock = threading.Lock()
        self._busy_ai: bool = False
        self._ai_gen: int = 0
        self._ai_cancel: threading.Event | None = None
        self._pending_chat_rollback: tuple | None = None
        self._cmp_ai_gen: int = 0
        self._cmp_ai_cancel: threading.Event | None = None
        self._updating: bool = False
        self._is_max: bool = False

        # Restore persisted PoB2/OAuth snapshot or manual character on startup
        self._load_active_build()

    def _active_paths(self) -> tuple[Path, Path, Path]:
        return profiles_mod.profile_paths(self._active_profile_id)

    def _load_active_build(self) -> None:
        snap = profiles_mod.load_build_snapshot(profiles_mod.build_snapshot_path(self._active_profile_id))
        if snap is not None:
            self._build = snap["build"]
            self._source = snap["source"]
            self._active_pob_code = snap.get("pob_code", "")
            self._analysis = analysis_mod.analyze(self._build)
        elif self._manual.items or self._manual.stats or self._manual.skills or self._manual.nodes:
            self._build = manual.to_build(self._manual)
            self._analysis = analysis_mod.analyze(self._build)
            self._source = "manual"
            self._active_pob_code = ""
        else:
            self._build = None
            self._analysis = None
            self._source = "manual"
            self._active_pob_code = ""

    def _save_manual(self) -> None:
        m_path, _, _ = self._active_paths()
        manual.save(self._manual, m_path)

    def _save_goals(self) -> None:
        _, g_path, _ = self._active_paths()
        goals_mod.save(self._goals, g_path)

    def _save_chat_locked(self) -> None:
        _, _, c_path = self._active_paths()
        profiles_mod.save_chat(
            c_path,
            self._chat_history,
            self._chat_started_direct,
            self._first_direct_q,
            char_snap=self._chat_char_snap,
            ai_passives=self._ai_passive_specs,
        )

    def _serialize_profiles(self) -> list[dict]:
        return [dict(p) for p in self._profiles_index.get("profiles", [])]

    def _sync_active_profile_meta(self) -> None:
        name = self._manual.name if self._source == "manual" else (self._build.name if self._build else self._manual.name)
        cls = self._build.class_name if self._build else self._manual.class_name
        lvl = self._build.level if self._build else self._manual.level
        profiles_mod.update_profile_meta(
            self._profiles_index,
            self._active_profile_id,
            name=name,
            class_name=cls,
            level=lvl,
            source=self._source,
        )

    # ------------------------------------------------------------ lifecycle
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

    def _check_updates_bg(self) -> None:
        info = updater.check_latest_release()
        if info and info.get("available"):
            self._update_info = info
            self._emit("update_available", info)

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
            except Exception:
                pass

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
            except Exception:
                pass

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
                        except Exception:
                            pass

                    if getattr(native, "InvokeRequired", False):
                        native.Invoke(Func[Type](_do_show))
                    else:
                        _do_show()
                except Exception:
                    try:
                        win.show()
                    except Exception:
                        pass
            elif hasattr(win, "show"):
                try:
                    win.show()
                except Exception:
                    pass
            elif hasattr(win, "restore"):
                try:
                    win.restore()
                except Exception:
                    pass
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
                except Exception:
                    try:
                        win.hide()
                    except Exception:
                        pass
            elif hasattr(win, "hide"):
                try:
                    win.hide()
                except Exception:
                    pass
            elif hasattr(win, "minimize"):
                try:
                    win.minimize()
                except Exception:
                    pass
        if not self._tray_notified and self._tray_active():
            self._tray_notified = True
            try:
                self._tray.notify_minimized(self._s.language)
            except Exception:
                pass
        self._sync_tray()

    def _toggle_window(self) -> None:
        win = self._win
        visible = not self._window_hidden
        if win is not None:
            native = getattr(win, "native", None)
            if native is not None and sys.platform == "win32":
                try:
                    visible = bool(native.Visible) and str(native.WindowState) != "Minimized"
                except Exception:
                    pass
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
            except Exception:
                pass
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
            except Exception:
                pass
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
            except Exception:
                pass

    def _start_background(self) -> None:
        from .popup import CompareToast
        self._toast = CompareToast()
        self._sync_toast_config()
        self._toast.start()
        self._watcher = clipboard.ClipboardWatcher(self._on_clipboard_change)
        self._watcher.start()
        self._restart_log_watcher()
        self._hotkeys = hotkeys_mod.HotkeyManager()
        self._hotkeys.start()
        self._sync_hotkeys()
        if sys.platform == "win32" and self._s.start_with_windows:
            try:
                tray_mod.set_start_with_windows(True)
            except Exception:
                pass
        threading.Thread(target=self._load_leagues_bg, daemon=True).start()
        threading.Thread(target=self._check_updates_bg, daemon=True).start()

    def _stop_background(self) -> None:
        if self._hotkeys:
            try:
                self._hotkeys.stop()
            except Exception:
                pass
            self._hotkeys = None
        if self._tray:
            try:
                self._tray.stop()
            except Exception:
                pass
        if self._watcher:
            self._watcher.stop()
        if self._log_watcher:
            self._log_watcher.stop()
        if self._toast:
            self._toast.stop()

    def _emit(self, event_type: str, payload=None) -> None:
        if not self._win:
            return
        msg = json.dumps({"type": event_type, "data": payload}, ensure_ascii=True)
        try:
            self._win.evaluate_js(f"window.onAppEvent && window.onAppEvent({msg});")
        except Exception:
            pass

    def _load_leagues_bg(self) -> None:
        names = trade.leagues()
        if names:
            self._leagues = names
            if not self._s.league or self._s.league not in names:
                pref = next((n for n in names if not n.startswith(("HC", "Hardcore", "SSF", "Standard"))), names[0])
                self._s.league = pref
            self._emit("leagues", {"leagues": names, "selected": self._s.league})

    # ------------------------------------------------------------ serializers
    def _serialize_item(self, it) -> dict | None:
        if not it:
            return None
        return {
            "rarity": it.rarity,
            "name": it.name,
            "base": it.base,
            "title": it.title,
            "item_class": it.item_class,
            "item_level": it.item_level,
            "properties": dict(it.properties),
            "implicits": list(it.implicits),
            "explicits": list(it.explicits),
            "sockets": it.sockets,
            "runes": list(it.runes or []),
            "empty_sockets": empty_sockets(it),
            "corrupted": it.corrupted,
            "stats": extract_stats(it),
            "text": it.to_text(),
        }

    def _serialize_manual(self) -> dict:
        return {
            "name": self._manual.name,
            "level": self._manual.level,
            "class_name": self._manual.class_name,
            "ascendancy": self._manual.ascendancy,
            "stats": dict(self._manual.stats),
            "items": {slot: self._serialize_item(it) for slot, it in self._manual.items.items()},
            "skills": list(self._manual.skills),
            "nodes": [int(n) for n in (self._manual.nodes or []) if str(n).isdigit()],
            "node_variants": {
                str(k): int(v)
                for k, v in (getattr(self._manual, "node_variants", None) or {}).items()
                if str(k).isdigit() and str(v).isdigit()
            },
            "tree_version": self._manual.tree_version,
            "notes": self._manual.notes,
            "gear_count": sum(1 for s in GEAR_SLOTS if s in self._manual.items),
            "gear_total": len(GEAR_SLOTS),
        }

    def _serialize_issues(self, a: analysis_mod.Analysis) -> list[dict]:
        out = []
        for i in a.issues:
            p = dict(i.params)
            if "res" in p:
                p["res"] = STAT_LABELS.get(p["res"], p["res"])
                p.setdefault("cap", 75)
            out.append({
                "severity": i.severity,
                "key": i.key,
                "text": i18n.t("issue_" + i.key, **p),
                "params": dict(i.params),
            })
        return out

    def _serialize_tree_summary(
        self,
        t,
        nodes: list[int],
        class_name: str = "",
        ascendancy: str = "",
        node_variants: dict | None = None,
    ) -> dict:
        clean_nodes = [int(n) for n in (nodes or []) if str(n).isdigit()]
        nv = node_variants or {}
        ti = t.describe(clean_nodes, class_name=class_name, ascendancy=ascendancy, node_variants=nv)
        nearby = t.nearby_unallocated(clean_nodes, class_name=class_name, ascendancy=ascendancy, node_variants=nv)
        stats_summary = t.summarize_stats(clean_nodes, class_name=class_name, ascendancy=ascendancy, node_variants=nv)[:40]

        def _fmt_node(n):
            return {"id": n.id, "name": n.name, "stats": list(n.stats)}

        def _fmt_nearby(d, n):
            return {"id": n.id, "dist": d, "name": n.name, "stats": list(n.stats)}

        return {
            "allocated": len(clean_nodes),
            "small": ti["small"],
            "ascendancy_small": int(ti.get("ascendancy_small") or 0),
            "jewels": ti["jewel"],
            "keystones": [_fmt_node(n) for n in ti["keystone"]],
            "ascendancy": [_fmt_node(n) for n in ti["ascendancy"]],
            "notables": [_fmt_node(n) for n in ti["notable"]],
            "nearby": [_fmt_nearby(d, n) for d, n in nearby[:24]],
            "stats_summary": stats_summary,
        }

    def _serialize_analysis(self, a: analysis_mod.Analysis | None) -> dict | None:
        if not a:
            return None
        b = a.build
        weakest = a.slots[0].slot if a.slots else ""
        slots_out = []
        for ss in a.weapons + a.slots:
            slots_out.append({
                "slot": ss.slot,
                "score": None if ss.slot.startswith("Weapon") else round(ss.score, 1),
                "weakest": ss.slot == weakest and ss.slot in [x.slot for x in a.slots],
                "blocked_by": "",
                "item": self._serialize_item(ss.item),
                "stats": {k: v for k, v in ss.stats.items() if v and k != "total_ele_res"},
            })
        for bslot, reason in a.blocked_slots.items():
            if bslot.endswith(" Swap"):
                continue
            slots_out.append({
                "slot": bslot,
                "score": None,
                "weakest": False,
                "blocked_by": reason,
                "item": None,
                "stats": {},
            })
        weapon_swap_out = []
        for ss in getattr(a, "weapon_swap", []) or []:
            weapon_swap_out.append({
                "slot": ss.slot,
                "score": None,
                "weakest": False,
                "blocked_by": a.blocked_slots.get(ss.slot, "") if ss.item is None else "",
                "item": self._serialize_item(ss.item),
                "stats": {k: v for k, v in ss.stats.items() if v and k != "total_ele_res"},
            })
        if weapon_swap_out and "Weapon 2 Swap" in a.blocked_slots and not any(x["slot"] == "Weapon 2 Swap" for x in weapon_swap_out):
            weapon_swap_out.append({
                "slot": "Weapon 2 Swap",
                "score": None,
                "weakest": False,
                "blocked_by": a.blocked_slots["Weapon 2 Swap"],
                "item": None,
                "stats": {},
            })
        skills_out = []
        main = b.main_skill
        for g in b.skills:
            if not g.gems:
                continue
            skills_out.append({
                "is_main": g is main,
                "enabled": g.enabled,
                "slot": g.slot,
                "active": [{"name": x.name, "level": x.level, "quality": x.quality} for x in g.active],
                "supports": [{"name": x.name, "level": x.level, "quality": x.quality} for x in g.supports],
            })
        tree_out = None
        if a.tree_info:
            ti = a.tree_info
            tree_out = {
                "allocated": len(b.nodes),
                "small": ti["small"],
                "ascendancy_small": int(ti.get("ascendancy_small") or 0),
                "jewels": ti["jewel"],
                "keystones": [{"id": n.id, "name": n.name, "stats": n.stats} for n in ti["keystone"]],
                "ascendancy": [{"id": n.id, "name": n.name, "stats": n.stats} for n in ti["ascendancy"]],
                "notables": [{"id": n.id, "name": n.name, "stats": n.stats} for n in ti["notable"]],
                "nearby": [{"id": n.id, "dist": d, "name": n.name, "stats": n.stats} for d, n in a.nearby[:24]],
                "stats_summary": list(getattr(a, "tree_stats", None) or [])[:40],
            }
        stats_map = {}
        for k in (
            "Life", "EnergyShield", "Mana", "Spirit", "SpiritUnreserved",
            "CombinedDPS", "TotalDPS", "FullDPS", "TotalEHP", "Armour", "Evasion",
            "EvadeChance", "EffectiveBlockChance", "Str", "Dex", "Int",
            "ReqStr", "ReqDex", "ReqInt", "EffectiveMovementSpeedMod",
        ):
            if k in b.stats:
                try:
                    stats_map[k] = float(b.stats[k])
                except (TypeError, ValueError):
                    pass
        return {
            "source": self._source,
            "name": b.name,
            "level": b.level,
            "class_name": b.class_name,
            "ascendancy": b.ascendancy,
            "es_based": a.es_based,
            "ci": a.ci,
            "blocked_slots": dict(a.blocked_slots),
            "keystones": list(a.keystones),
            "res": dict(a.res),
            "res_caps": dict(getattr(a, "res_caps", None) or {"fire_res": 75.0, "cold_res": 75.0, "lightning_res": 75.0, "chaos_res": 75.0}),
            "pool": a.pool,
            "pool_target": a.pool_target,
            "stats": stats_map,
            "issues": self._serialize_issues(a),
            "slots": slots_out,
            "weapon_swap": weapon_swap_out,
            "skills": skills_out,
            "nodes": [int(n) for n in (b.nodes or []) if str(n).isdigit()],
            "node_variants": {
                str(k): int(v)
                for k, v in (getattr(b, "node_variants", None) or {}).items()
                if str(k).isdigit() and str(v).isdigit()
            },
            "tree_version": b.tree_version,
            "tree": tree_out,
            "notes": b.notes,
        }

    def _serialize_comparison(self, c: Comparison) -> dict:
        if c.verdict == "blocked":
            verdict_text = i18n.t("verdict_blocked", reason=c.blocked_reason)
            verdict_color = VERDICT_COLOR.get(c.verdict, "#aaaaaa")
        elif c.verdict == "mismatch" and c.mismatch_classes:
            verdict_text = i18n.t(
                "verdict_mismatch",
                new_cls=c.mismatch_classes[0],
                cur_cls=c.mismatch_classes[1],
            )
            verdict_color = VERDICT_COLOR.get(c.verdict, "#d4a72c")
        elif c.verdict == "noslot" and c.badge:
            verdict_text = c.badge
            verdict_color = c.badge_color or "#aaaaaa"
        else:
            verdict_text = i18n.t("verdict_" + c.verdict)
            verdict_color = VERDICT_COLOR.get(c.verdict, "#aaaaaa")
        return {
            "new": self._serialize_item(c.new),
            "current": self._serialize_item(c.current),
            "slot": c.slot,
            "verdict": c.verdict,
            "verdict_text": verdict_text,
            "verdict_color": verdict_color,
            "blocked_reason": c.blocked_reason,
            "category": c.category,
            "what_it_is": c.what_it_is,
            "where_to_use": c.where_to_use,
            "notes": list(c.notes),
            "delta_score": round(c.delta_score, 1),
            "res_after": res_after(c, self._analysis),
            "diff": [
                {"key": k, "label": STAT_LABELS.get(k, k), "new": n, "cur": o, "delta": d}
                for k, n, o, d in c.diff
            ],
        }

    def _serialize_trade(self) -> list[dict]:
        rows = []
        eq_labels = {"dps": "DPS", "pdps": "pDPS", "edps": "eDPS", "spirit": "Spirit"}
        for s in self._trade_rows:
            parts = [f"{STAT_LABELS.get(lbl, lbl)}{f' ≥{mn:g}' if mn else ''}" for _sid, lbl, mn in s.stats]
            for ek, ev in (getattr(s, "equipment_filters", None) or {}).items():
                if isinstance(ev, dict) and ev.get("min") is not None:
                    parts.append(f"{eq_labels.get(ek, ek)} ≥{ev['min']:g}")
            what = ", ".join(parts)
            rows.append({
                "slot": s.slot,
                "what": what,
                "total": s.total if s.url else None,
                "price": s.price_text if s.url else "…",
                "source": "AI" if s.source == "ai" else "rules",
                "url": s.url,
                "error": s.error,
            })
        return rows

    def _serialize_settings(self) -> dict:
        def _mask(k: str) -> str:
            if not k:
                return ""
            return f"{k[:4]}••••{k[-4:]}" if len(k) > 10 else "••••"

        return {
            "version": __version__,
            "language": self._s.language,
            "provider": self._s.provider,
            "api_keys_configured": {p: bool(self._s.api_keys.get(p)) for p in llm.PROVIDERS},
            "api_keys_masked": {p: _mask(self._s.api_keys.get(p, "")) for p in llm.PROVIDERS},
            "models": dict(self._s.models),
            "ollama_url": self._s.ollama_url,
            "league": self._s.league,
            "budget_amount": self._s.budget_amount,
            "budget_currency": self._s.budget_currency,
            "watch_clipboard": self._s.watch_clipboard,
            "show_popup": self._s.show_popup,
            "auto_price_check": self._s.auto_price_check,
            "watch_client_log": self._s.watch_client_log,
            "client_log_path": self._s.client_log_path,
            "last_pob_code": self._s.last_pob_code,
            "active_source": self._source,
            "oauth_client_id": self._s.oauth_client_id,
            "oauth_contact_email": self._s.oauth_contact_email,
            "oauth_signed_in": bool(self._s.oauth_access_token),
            "oauth_last_character": self._s.oauth_last_character,
            "minimize_to_tray": self._s.minimize_to_tray,
            "start_with_windows": self._s.start_with_windows,
            "hotkey_toggle_window": self._s.hotkey_toggle_window,
            "hotkey_toggle_overlay": self._s.hotkey_toggle_overlay,
            "hotkey_dismiss_esc": self._s.hotkey_dismiss_esc,
            "hotkey_status": dict(self._hotkey_status),
            "toast_duration_sec": self._s.toast_duration_sec,
            "toast_placement": self._s.toast_placement,
            "toast_font_scale": self._s.toast_font_scale,
            "toast_opacity": self._s.toast_opacity,
            "providers": [{"id": p, "name": llm.PROVIDER_NAMES[p]} for p in llm.PROVIDERS],
            "default_models": dict(config.DEFAULT_MODELS),
            "has_api_key": bool(self._s.provider == "ollama" or self._s.api_key),
        }

    def _set_active_build(self, b: pob.Build, source: str, reset_chat: bool = False, pob_code: str = "") -> dict:
        self._build = b
        self._source = source
        self._active_pob_code = str(pob_code or "") if source == "pob" else ""
        self._s.active_source = source
        self._analysis = analysis_mod.analyze(b)
        if reset_chat:
            self.cancel_ai("all")  # its answer is about the previous character
            with self._lock:
                self._chat_history = []
                self._chat_started_direct = False
                self._first_direct_q = ""
                self._chat_char_snap = None
                self._ai_passive_specs = []
                self._last_failed_ai = None
                self._trade_rows = []
                self._ai_gen += 1  # drop trade searches still coming from the last answer
                self._save_chat_locked()
        profiles_mod.save_build_snapshot(
            profiles_mod.build_snapshot_path(self._active_profile_id),
            source,
            b,
            pob_code=self._active_pob_code,
        )
        self._sync_active_profile_meta()
        config.save(self._s)
        return self._serialize_analysis(self._analysis)

    def _run_price_check_bg(
        self,
        item,
        seq: int | None = None,
        update_toast: bool = False,
        floor: float = 0.8,
        selected_filters: list[str] | None = None,
        use_economy: bool = True,
    ) -> None:
        lg = self._s.league or "Standard"
        with self._lock:
            target_seq = self._compare_seq if seq is None else int(seq)

        def worker():
            if selected_filters is None and floor == 0.8 and use_economy:
                res = trade.price_check_item(item, lg)
            else:
                res = trade.price_check_item(
                    item,
                    lg,
                    floor=floor,
                    selected_filters=selected_filters,
                    use_economy=use_economy,
                )
            if not res.get("error"):
                with self._lock:
                    for h in self._history:
                        if h["item"] is item:
                            h["price"] = str(res.get("price_text") or "")
                self._emit("compare_history", self._serialize_history())
            with self._lock:
                if target_seq != self._compare_seq:
                    return
                res["compare_seq"] = target_seq
                self._last_price_check = res
            self._emit("price_check_done", res)
            if update_toast and self._toast and self._s.show_popup:
                if res.get("error"):
                    price_line = i18n.t("price_line", text=res["error"])
                    color = "#aaaaaa"
                else:
                    price_line = i18n.t("price_line", text=f"{res['price_text']} ({res['total']})")
                    color = "#e6c656"
                self._toast.update_price(target_seq, price_line, color)

        threading.Thread(target=worker, daemon=True).start()

    def _compare_item(self, it) -> dict:
        """Make the item the current comparison and return it for the UI."""
        c = compare(it, self._analysis, lang=self._s.language)
        with self._lock:
            self._compare_seq += 1
            seq = self._compare_seq
            self._last_compare = c
            self._last_price_check = None
        sc = self._serialize_comparison(c)
        sc["compare_seq"] = seq
        sc["history"] = self._serialize_history()
        return sc

    def _remember_item(self, it) -> None:
        """Put a copied item on top of the history; the same item copied again moves up."""
        with self._lock:
            same = next((h for h in self._history if h["item"] == it), None)
            if same:
                self._history.remove(same)
            self._history_id += 1
            self._history.appendleft({"id": self._history_id, "item": it, "price": same["price"] if same else ""})

    def _serialize_history(self) -> list[dict]:
        with self._lock:
            entries = [dict(h) for h in self._history]
            shown = self._last_compare.new if self._last_compare else None
        out = []
        for h in entries:
            it = h["item"]
            # compared again, not stored: the verdict must follow the gear worn now
            sc = self._serialize_comparison(compare(it, self._analysis, lang=self._s.language))
            out.append({
                "id": h["id"],
                "name": it.name or it.base,
                "rarity": it.rarity,
                "price": h["price"],
                "active": it is shown,
                **{k: sc[k] for k in ("slot", "verdict", "verdict_text", "category")},
            })
        return out

    def _on_clipboard_change(self, text: str) -> None:
        if not text:
            return
        if self._capture_mode:
            res = manual.add_clipboard_item(self._manual, text)
            if res:
                slot, it = res
                self._save_manual()
                data = self._set_active_build(manual.to_build(self._manual), "manual")
                self._emit("manual_captured", {
                    "slot": slot,
                    "title": it.title,
                    "manual": self._serialize_manual(),
                    "analysis": data,
                    "profiles": self._serialize_profiles(),
                })
                if self._toast and self._s.show_popup:
                    label = f"✓ {i18n.slot(slot)}: {it.title}"
                    sub = "Додано до персонажа" if self._s.language == "uk" else "Added to character"
                    self._toast.show_message(label, sub, "#5b9a62", 2600)
                return
        if not self._s.watch_clipboard:
            return
        it = parse_game_item(text)
        if not it:
            return
        self._remember_item(it)
        sc = self._compare_item(it)
        seq = sc["compare_seq"]
        sc["auto_price_check"] = bool(self._s.auto_price_check)
        self._emit("clipboard_compare", sc)
        if self._toast and self._s.show_popup:
            rows = [(r["label"], f"{r['delta']:+g}", "#5b9a62" if r["delta"] > 0 else "#e06a6c" if r["delta"] < 0 else "#aaaaaa")
                    for r in sc["diff"]]
            self._toast.show_comparison(
                it.title,
                i18n.slot(sc["slot"]),
                sc["verdict_text"],
                sc["verdict_color"],
                rows,
                what_it_is=sc["what_it_is"],
                where_to_use=sc["where_to_use"],
                notes=sc["notes"],
                token=seq,
                price_line=i18n.t("price_line", text="…") if self._s.auto_price_check else "",
            )
        if self._s.auto_price_check:
            self._run_price_check_bg(it, seq=seq, update_toast=True)

    def _serialize_goals(self) -> list[dict]:
        return [asdict(g) for g in goals_mod.sort_goals(self._goals)]

    # ------------------------------------------------------------ JS API
    def get_init_state(self) -> dict:
        log_path = self._resolve_client_log()
        recent = client_log.scan_recent_characters(log_path) if log_path else []
        self._sync_char_from_client_log(recent)
        with self._lock:
            chat_view = self._build_chat_view()
        return {
            "settings": self._serialize_settings(),
            "leagues": list(self._leagues),
            "manual": self._serialize_manual(),
            "analysis": self._serialize_analysis(self._analysis),
            "trade": self._serialize_trade(),
            "goals": self._serialize_goals(),
            "chat": chat_view,
            "ai_passives": self._resolve_ai_passives(),
            "profiles": self._serialize_profiles(),
            "active_profile_id": self._active_profile_id,
            "pob_code": self._active_pob_code,
            "update_info": self._update_info,
            "price_check": self._last_price_check,
            "capture_mode": self._capture_mode,
            "detected_client_log": str(log_path) if log_path else "",
            "recent_client_chars": recent,
            "oauth_email_template": oauth.ggg_email_template(self._s.oauth_contact_email),
        }

    def save_settings(self, data: dict) -> dict:
        eff_lang = data["language"] if data.get("language") in ("uk", "en") else self._s.language

        def _hk_err(code: str) -> str:
            if code == "esc_reserved":
                return (
                    "Esc зарезервовано для закриття міні-вікна. Оберіть іншу клавішу."
                    if eff_lang == "uk"
                    else "Esc is reserved for dismissing the overlay. Pick another key."
                )
            if code == "modifier_required":
                return (
                    "Додайте модифікатор (Ctrl, Alt, Shift або Win), або використайте F1–F12."
                    if eff_lang == "uk"
                    else "Include a modifier (Ctrl, Alt, Shift, or Win), or use F1–F12."
                )
            if code == "duplicate":
                return (
                    "Гарячі клавіші мають відрізнятися."
                    if eff_lang == "uk"
                    else "Global hotkeys must be different."
                )
            return (
                "Непідтримувана комбінація клавіш."
                if eff_lang == "uk"
                else "Unsupported hotkey combination."
            )

        hk_changed = False
        new_hk_win = self._s.hotkey_toggle_window
        new_hk_ovl = self._s.hotkey_toggle_overlay
        if "hotkey_toggle_window" in data:
            try:
                new_hk_win = hotkeys_mod.normalize_hotkey(data.get("hotkey_toggle_window") or "")
            except ValueError as e:
                return {"ok": False, "error": _hk_err(str(e))}
        if "hotkey_toggle_overlay" in data:
            try:
                new_hk_ovl = hotkeys_mod.normalize_hotkey(data.get("hotkey_toggle_overlay") or "")
            except ValueError as e:
                return {"ok": False, "error": _hk_err(str(e))}
        if new_hk_win and new_hk_ovl and new_hk_win == new_hk_ovl:
            return {"ok": False, "error": _hk_err("duplicate")}

        if "language" in data and data["language"] in ("uk", "en"):
            self._s.language = data["language"]
            i18n.set_lang(self._s.language)
        if "provider" in data and data["provider"] in llm.PROVIDERS:
            self._s.provider = data["provider"]
        if isinstance(data.get("api_keys"), dict):
            for k, v in data["api_keys"].items():
                if v is None:
                    self._s.api_keys.pop(k, None)
                elif str(v).strip():
                    self._s.api_keys[k] = str(v).strip()
        if isinstance(data.get("models"), dict):
            merged = dict(config.DEFAULT_MODELS)
            merged.update({k: str(v).strip() for k, v in data["models"].items() if str(v).strip()})
            self._s.models = merged
        if "ollama_url" in data:
            self._s.ollama_url = str(data["ollama_url"]).strip() or "http://localhost:11434"
        if "watch_clipboard" in data:
            self._s.watch_clipboard = bool(data["watch_clipboard"])
        if "show_popup" in data:
            self._s.show_popup = bool(data["show_popup"])
        if "auto_price_check" in data:
            self._s.auto_price_check = bool(data["auto_price_check"])
        if "minimize_to_tray" in data:
            self._s.minimize_to_tray = bool(data["minimize_to_tray"])
        if "start_with_windows" in data:
            self._s.start_with_windows = bool(data["start_with_windows"])
            tray_mod.set_start_with_windows(self._s.start_with_windows)
        if "hotkey_toggle_window" in data and new_hk_win != self._s.hotkey_toggle_window:
            self._s.hotkey_toggle_window = new_hk_win
            hk_changed = True
        if "hotkey_toggle_overlay" in data and new_hk_ovl != self._s.hotkey_toggle_overlay:
            self._s.hotkey_toggle_overlay = new_hk_ovl
            hk_changed = True
        if "hotkey_dismiss_esc" in data:
            self._s.hotkey_dismiss_esc = bool(data["hotkey_dismiss_esc"])
        if "toast_duration_sec" in data:
            self._s.toast_duration_sec = data["toast_duration_sec"]
        if "toast_placement" in data:
            self._s.toast_placement = str(data["toast_placement"] or "cursor")
        if "toast_font_scale" in data:
            self._s.toast_font_scale = data["toast_font_scale"]
        if "toast_opacity" in data:
            self._s.toast_opacity = data["toast_opacity"]
        config.clamp_overlay_settings(self._s)
        log_changed = False
        if "watch_client_log" in data:
            new_watch = bool(data["watch_client_log"])
            if new_watch != self._s.watch_client_log:
                self._s.watch_client_log = new_watch
                log_changed = True
        if "client_log_path" in data:
            new_path = str(data["client_log_path"]).strip()
            if new_path != self._s.client_log_path:
                self._s.client_log_path = new_path
                log_changed = True
        if "oauth_client_id" in data:
            self._s.oauth_client_id = str(data["oauth_client_id"]).strip()
        if "oauth_contact_email" in data:
            self._s.oauth_contact_email = str(data["oauth_contact_email"]).strip()
        if "league" in data and data["league"]:
            self._s.league = str(data["league"])
        if "budget_amount" in data:
            try:
                self._s.budget_amount = max(0.1, float(data["budget_amount"]))
            except (TypeError, ValueError):
                pass
        if "budget_currency" in data and data["budget_currency"] in ("exalted", "divine", "chaos"):
            self._s.budget_currency = data["budget_currency"]
        config.save(self._s)
        self._sync_toast_config()
        self._sync_tray()
        if hk_changed:
            self._sync_hotkeys()
        if not self._s.show_popup and self._toast is not None:
            try:
                self._toast.hide()
            except Exception:
                pass
        if log_changed:
            self._restart_log_watcher()
        log_path = self._resolve_client_log()
        return {
            "ok": True,
            "settings": self._serialize_settings(),
            "analysis": self._serialize_analysis(self._analysis),
            "detected_client_log": str(log_path) if log_path else "",
            "oauth_email_template": oauth.ggg_email_template(self._s.oauth_contact_email),
        }

    # ------------------------------------------------------------ goals API
    def get_goals(self) -> dict:
        return {"ok": True, "goals": self._serialize_goals()}

    def toggle_goal(self, goal_id: str) -> dict:
        for g in self._goals:
            if g.id == goal_id:
                g.done = not g.done
                self._save_goals()
                return {"ok": True, "goals": self._serialize_goals()}
        return {"ok": False, "error": "Goal not found"}

    def add_goal(self, title: str, category: str = "other", priority: int = 2,
                 details: str = "", slot: str = "") -> dict:
        if not (title or "").strip():
            return {"ok": False, "error": "Empty title"}
        g = goals_mod.new_goal(title=title, category=category, priority=priority,
                               details=details, slot=slot, source="user")
        self._goals.append(g)
        self._save_goals()
        return {"ok": True, "goals": self._serialize_goals()}

    def delete_goal(self, goal_id: str) -> dict:
        self._goals = [g for g in self._goals if g.id != goal_id]
        self._save_goals()
        return {"ok": True, "goals": self._serialize_goals()}

    def clear_done_goals(self) -> dict:
        self._goals = [g for g in self._goals if not g.done]
        self._save_goals()
        return {"ok": True, "goals": self._serialize_goals()}

    def refresh_goals_from_rules(self) -> dict:
        if not self._analysis:
            return {"ok": False, "error": "No character loaded"}
        incoming = goals_mod.from_rules(self._analysis, self._s.language)
        self._goals = goals_mod.merge_generated(self._goals, incoming)
        self._save_goals()
        return {"ok": True, "goals": self._serialize_goals()}

    # ------------------------------------------------------------ Client.txt API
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

    def list_models(self, provider: str, key: str, ollama_url: str = "") -> dict:
        try:
            eff_key = key.strip() or self._s.api_keys.get(provider, "")
            models = llm.list_models(provider, eff_key, ollama_url.strip())
            return {"ok": True, "models": models}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def test_llm(self, provider: str, key: str, model: str, ollama_url: str = "") -> dict:
        try:
            eff_key = key.strip() or self._s.api_keys.get(provider, "")
            tmp = config.Settings(
                provider=provider,
                api_keys={provider: eff_key},
                models={provider: model.strip()},
                ollama_url=ollama_url.strip() or "http://localhost:11434",
            )
            reply = llm.chat(tmp, "Reply with one word.", [{"role": "user", "content": "Say OK"}], timeout=25)
            return {"ok": True, "reply": reply[:200]}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def set_capture_mode(self, enabled: bool) -> dict:
        self._capture_mode = bool(enabled)
        return {"ok": True, "capture_mode": self._capture_mode}

    def paste_manual_item(self, text: str = "", slot: str | None = None) -> dict:
        src = text or clipboard.get_clipboard_text()
        if not src:
            return {"ok": False, "error": i18n.t("compare_not_item")}
        res = manual.add_clipboard_item(self._manual, src, preferred_slot=slot)
        if not res:
            return {"ok": False, "error": i18n.t("compare_not_item")}
        assigned_slot, it = res
        self._save_manual()
        a_dict = self._set_active_build(manual.to_build(self._manual), "manual")
        return {
            "ok": True,
            "slot": assigned_slot,
            "title": it.title,
            "manual": self._serialize_manual(),
            "analysis": a_dict,
            "profiles": self._serialize_profiles(),
        }

    def remove_manual_item(self, slot: str) -> dict:
        self._manual.items.pop(slot, None)
        self._save_manual()
        a_dict = self._set_active_build(manual.to_build(self._manual), "manual")
        return {"ok": True, "manual": self._serialize_manual(), "analysis": a_dict}

    def remove_manual_skill(self, index: int) -> dict:
        if 0 <= int(index) < len(self._manual.skills):
            self._manual.skills.pop(int(index))
            self._save_manual()
            a_dict = self._set_active_build(manual.to_build(self._manual), "manual")
            return {"ok": True, "manual": self._serialize_manual(), "analysis": a_dict}
        return {"ok": False, "error": "Invalid skill index"}

    def clear_manual(self) -> dict:
        self._manual = manual.ManualCharacter()
        self._save_manual()
        if self._source == "manual":
            self._build = None
            self._analysis = None
        self._sync_active_profile_meta()
        return {
            "ok": True,
            "manual": self._serialize_manual(),
            "analysis": self._serialize_analysis(self._analysis),
            "profiles": self._serialize_profiles(),
        }

    def update_manual_meta(self, meta: dict) -> dict:
        if "name" in meta:
            self._manual.name = str(meta["name"]).strip()
        if "class_name" in meta:
            self._manual.class_name = str(meta["class_name"]).strip()
        if "ascendancy" in meta:
            self._manual.ascendancy = str(meta["ascendancy"]).strip()
        if "class_name" in meta or "ascendancy" in meta:
            self._manual.class_name, self._manual.ascendancy = tree_mod.normalize_class_ascendancy(
                self._manual.class_name,
                self._manual.ascendancy,
            )
        if "level" in meta:
            try:
                self._manual.level = max(1, int(meta["level"] or 1))
            except (TypeError, ValueError):
                pass
        if isinstance(meta.get("stats"), dict):
            for k in manual.STAT_KEYS:
                if k in meta["stats"]:
                    val = meta["stats"][k]
                    if val is None or str(val).strip() == "":
                        self._manual.stats.pop(k, None)
                    else:
                        try:
                            num = float(str(val).replace(",", "."))
                            self._manual.stats[k] = int(num) if num.is_integer() else num
                        except ValueError:
                            pass
        self._save_manual()
        a_dict = self._set_active_build(manual.to_build(self._manual), "manual")
        return {
            "ok": True,
            "manual": self._serialize_manual(),
            "analysis": a_dict,
            "profiles": self._serialize_profiles(),
        }

    def _run_screenshot_extraction(self, mime: str, b64: str) -> dict:
        if self._s.provider != "ollama" and not self._s.api_key:
            return {"ok": False, "error": i18n.t("ai_no_key")}
        try:
            extracted = manual.extract_from_screenshot(self._s, b64, mime)
            updated = manual.merge_extracted(self._manual, extracted)
            self._save_manual()
            a_dict = self._set_active_build(manual.to_build(self._manual), "manual")
            return {
                "ok": True,
                "updated": updated,
                "manual": self._serialize_manual(),
                "analysis": a_dict,
                "profiles": self._serialize_profiles(),
            }
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def import_screenshot_clipboard(self) -> dict:
        img = clipboard.get_clipboard_image_b64()
        if not img:
            msg = "У буфері обміну немає зображення." if self._s.language == "uk" else "Clipboard does not contain an image."
            return {"ok": False, "error": msg}
        mime, b64 = img
        return self._run_screenshot_extraction(mime, b64)

    def import_screenshot_data_url(self, data_url: str) -> dict:
        try:
            if "," not in data_url:
                raise ValueError("Invalid image data")
            header, b64 = data_url.split(",", 1)
            mime = "image/png"
            if header.startswith("data:") and ";" in header:
                mime = header[5:header.index(";")]
            raw = base64.b64decode(b64, validate=True)
            try:
                from PIL import Image
                img = Image.open(io.BytesIO(raw)).convert("RGB")
                if max(img.size) > 1600:
                    img.thumbnail((1600, 1600))
                buf = io.BytesIO()
                img.save(buf, format="PNG")
                mime = "image/png"
                b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            except Exception:
                pass
            return self._run_screenshot_extraction(mime, b64)
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def import_pob(self, code: str) -> dict:
        code = (code or "").strip()
        if not code:
            return {"ok": False, "error": i18n.t("err_no_code")}
        try:
            b = pob.load(code)
            self._s.last_pob_code = code
            a_dict = self._set_active_build(b, "pob", reset_chat=True, pob_code=code)
            return {"ok": True, "analysis": a_dict, "pob_code": code, "profiles": self._serialize_profiles(),
                    "chat": [], "ai_passives": [], "trade": []}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def oauth_login(self) -> dict:
        def worker():
            try:
                oauth.authorize(self._s)
                chars = oauth.list_characters(self._s)
                self._emit("oauth_done", {"ok": True, "characters": chars})
            except Exception as e:
                self._emit("oauth_done", {"ok": False, "error": str(e)})
        threading.Thread(target=worker, daemon=True).start()
        return {"ok": True, "started": True}

    def oauth_logout(self) -> dict:
        self._s.oauth_access_token = ""
        self._s.oauth_refresh_token = ""
        self._s.oauth_token_expiry = 0.0
        config.save(self._s)
        return {"ok": True, "settings": self._serialize_settings()}

    def oauth_list_characters(self) -> dict:
        try:
            chars = oauth.list_characters(self._s)
            return {"ok": True, "characters": chars}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def oauth_import_character(self, name: str) -> dict:
        try:
            b = oauth.fetch_character(self._s, name)
            self._s.oauth_last_character = name
            a_dict = self._set_active_build(b, "oauth", reset_chat=True)
            return {"ok": True, "analysis": a_dict, "profiles": self._serialize_profiles(),
                    "chat": [], "ai_passives": [], "trade": []}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def run_analysis(self, budget: float | None = None, currency: str | None = None, league: str | None = None) -> dict:
        with self._lock:
            if self._busy_ai:
                return {"ok": False, "error": i18n.t("ai_busy")}
        if budget is not None:
            try:
                self._s.budget_amount = max(0.1, float(budget))
            except (TypeError, ValueError):
                pass
        if currency in ("exalted", "divine", "chaos"):
            self._s.budget_currency = currency
        if league:
            self._s.league = league
        config.save(self._s)

        if not self._build:
            if self._manual.items or self._manual.stats or self._manual.skills or self._manual.nodes:
                self._set_active_build(manual.to_build(self._manual), "manual")
            else:
                msg = "Спершу додай персонажа (Ctrl+C, OAuth або PoB2)." if self._s.language == "uk" else "Import a character first (Ctrl+C, OAuth, or PoB2)."
                return {"ok": False, "error": msg}

        a = analysis_mod.analyze(self._build)
        self._analysis = a
        if not any(not g.done for g in self._goals):
            with self._lock:
                self._goals = goals_mod.merge_generated(self._goals, goals_mod.from_rules(a, self._s.language))
                self._save_goals()
        searches = trade.rule_searches(a)
        with self._lock:
            self._trade_rows = list(searches)

        lg = self._s.league or "Standard"
        b_amt = self._s.budget_amount
        b_cur = self._s.budget_currency
        lvl = a.build.level

        def run_trade_bg(items_to_search):
            for s in items_to_search:
                trade.run_search(s, lg, lvl, b_amt, b_cur)
                with self._lock:
                    snapshot = self._serialize_trade()
                self._emit("trade_update", snapshot)

        will_run_ai = bool(self._s.provider == "ollama" or self._s.api_key)
        ai_started = False
        if will_run_ai:
            with self._lock:
                if self._busy_ai:
                    return {"ok": False, "error": i18n.t("ai_busy")}
                self._busy_ai = True
                self._ai_gen += 1
                gen = self._ai_gen
                cancel_ev = threading.Event()
                self._ai_cancel = cancel_ev
                self._pending_chat_rollback = None
                ai_started = True
                msgs = prompts.analysis_messages(a, b_amt, b_cur, lg)
                self._chat_history = list(msgs)
                self._chat_started_direct = False
                self._first_direct_q = ""
                self._chat_char_snap = prompts.character_snapshot(a)
                self._last_failed_ai = None
            sysmsg = prompts.system_prompt(self._s.language)

            def on_retry(attempt, total, err):
                if cancel_ev.is_set() or gen != self._ai_gen:
                    return
                self._emit("ai_retry", {"attempt": attempt, "total": total, "error": err})

            last_emit = [0.0]

            def on_chunk(_delta: str, full_text: str):
                if cancel_ev.is_set() or gen != self._ai_gen:
                    return
                now = time.monotonic()
                if now - last_emit[0] >= 0.06:
                    last_emit[0] = now
                    self._emit("ai_chunk", {"text": full_text, "kind": "analysis"})

            def run_ai_bg():
                try:
                    reply = llm.chat(
                        self._s,
                        sysmsg,
                        msgs,
                        on_retry=on_retry,
                        on_chunk=on_chunk,
                        cancel_event=cancel_ev,
                    )
                    md, trade_spec, goals_spec, passives_spec = prompts.extract_structured_all(reply)
                    if not passives_spec:
                        t_fb = tree_mod.load(self._active_tree_version(), allow_network=False)
                        if t_fb is not None:
                            fb_cls, fb_asc = tree_mod.normalize_class_ascendancy(
                                a.build.class_name, a.build.ascendancy, tree=t_fb, nodes=a.build.nodes
                            )
                            passives_spec = t_fb.extract_passives_from_markdown(
                                md,
                                allocated=a.build.nodes,
                                class_name=fb_cls,
                                ascendancy=fb_asc,
                                node_variants=getattr(a.build, "node_variants", None) or {},
                            )
                    goals_snapshot = None
                    with self._lock:
                        if gen != self._ai_gen or cancel_ev.is_set():
                            return
                        self._chat_history.append({"role": "assistant", "content": reply})
                        self._ai_passive_specs = list(passives_spec or [])
                        self._busy_ai = False
                        self._ai_cancel = None
                        self._last_failed_ai = None
                        self._save_chat_locked()
                        if goals_spec:
                            incoming = goals_mod.from_ai_spec(goals_spec)
                            if incoming:
                                self._goals = goals_mod.merge_generated(self._goals, incoming)
                                self._save_goals()
                                goals_snapshot = self._serialize_goals()
                        chat_view = self._build_chat_view()
                    ai_passives_view = self._resolve_ai_passives()
                    if goals_snapshot is not None:
                        self._emit("goals_update", goals_snapshot)
                    self._emit("ai_done", {"markdown": md, "full_chat": chat_view, "ai_passives": ai_passives_view})
                    if trade_spec:
                        extra = trade.ai_searches(trade_spec, a)
                        if extra:
                            with self._lock:
                                if gen != self._ai_gen:
                                    return
                                self._trade_rows.extend(extra)
                                tr_snapshot = self._serialize_trade()
                            self._emit("trade_update", tr_snapshot)
                            run_trade_bg(extra)
                except llm.LLMCancelled:
                    return
                except Exception as e:
                    with self._lock:
                        if gen != self._ai_gen or cancel_ev.is_set():
                            return
                        self._busy_ai = False
                        self._ai_cancel = None
                        self._last_failed_ai = {"kind": "analysis"}
                        self._save_chat_locked()
                    self._emit("ai_error", {"error": str(e), "retryable": True, "kind": "analysis"})

            threading.Thread(target=run_ai_bg, daemon=True).start()

        threading.Thread(target=run_trade_bg, args=(searches,), daemon=True).start()

        with self._lock:
            tr_init = self._serialize_trade()
            g_init = self._serialize_goals()
        return {
            "ok": True,
            "analysis": self._serialize_analysis(a),
            "trade": tr_init,
            "goals": g_init,
            "ai_started": ai_started,
        }

    def _build_chat_view(self) -> list[dict]:
        out = []
        if self._chat_started_direct and self._first_direct_q:
            out.append({"role": "user", "content": self._first_direct_q})
        for m in self._chat_history[1:]:
            if m["role"] == "assistant":
                md, _, _ = prompts.extract_structured_json(m["content"])
                out.append({"role": "assistant", "content": md})
            else:
                out.append({"role": "user", "content": m.get("display", m["content"])})
        return out

    def send_chat(self, question: str) -> dict:
        q = (question or "").strip()
        if not q:
            return {"ok": False, "error": "Empty question"}
        if self._s.provider != "ollama" and not self._s.api_key:
            return {"ok": False, "error": i18n.t("ai_no_key")}
        with self._lock:
            if self._busy_ai:
                return {"ok": False, "error": i18n.t("ai_busy")}
            prev_len = len(self._chat_history)
            prev_direct = self._chat_started_direct
            prev_first_q = self._first_direct_q
            prev_snap = self._chat_char_snap
            if not self._chat_history:
                if not self._analysis:
                    msg = "Спершу імпортуй персонажа." if self._s.language == "uk" else "Import a character first."
                    return {"ok": False, "error": msg}
                ctx = prompts.build_context(self._analysis, self._s.budget_amount,
                                            self._s.budget_currency, self._s.league)
                self._chat_history = [{"role": "user", "content": f"{ctx}\n\n# Question\n{q}"}]
                self._chat_started_direct = True
                self._first_direct_q = q
                self._chat_char_snap = prompts.character_snapshot(self._analysis)
            else:
                curr_snap = prompts.character_snapshot(self._analysis)
                base_snap = self._chat_char_snap
                if base_snap is None and self._analysis is not None and (self._analysis.build.nodes or []):
                    base_snap = {
                        "level": 0,
                        "class_name": "",
                        "ascendancy": "",
                        "stats": {},
                        "items": {},
                        "nodes_count": 0,
                        "keystones": [],
                        "ascendancy_nodes": [],
                        "notables": [],
                        "tree_stats": [],
                        "skills": [],
                    }
                delta = prompts.character_delta(base_snap, curr_snap)
                if delta:
                    self._chat_history.append({"role": "user", "content": f"{delta}\n\n{q}", "display": q})
                    self._chat_char_snap = curr_snap
                else:
                    self._chat_history.append({"role": "user", "content": q})

            history_copy = list(self._chat_history)
            chat_view_initial = self._build_chat_view()
            self._busy_ai = True
            self._ai_gen += 1
            gen = self._ai_gen
            cancel_ev = threading.Event()
            self._ai_cancel = cancel_ev
            self._pending_chat_rollback = (prev_len, prev_direct, prev_first_q, prev_snap)
            self._last_failed_ai = None

        sysmsg = prompts.system_prompt(self._s.language)

        def on_retry(attempt, total, err):
            if cancel_ev.is_set() or gen != self._ai_gen:
                return
            self._emit("ai_retry", {"attempt": attempt, "total": total, "error": err})

        last_emit = [0.0]

        def on_chunk(_delta: str, full_text: str):
            if cancel_ev.is_set() or gen != self._ai_gen:
                return
            now = time.monotonic()
            if now - last_emit[0] >= 0.06:
                last_emit[0] = now
                self._emit("ai_chunk", {"text": full_text, "kind": "chat"})

        def worker():
            try:
                reply = llm.chat(
                    self._s,
                    sysmsg,
                    history_copy,
                    on_retry=on_retry,
                    on_chunk=on_chunk,
                    cancel_event=cancel_ev,
                )
                md, _tr_sp, _g_sp, passives_spec = prompts.extract_structured_all(reply)
                if not passives_spec:
                    t_fb = tree_mod.load(self._active_tree_version(), allow_network=False)
                    if t_fb is not None:
                        nodes_fb, variants_fb, cls_fb, asc_fb = self._active_tree_state(t_fb)
                        passives_spec = t_fb.extract_passives_from_markdown(
                            md,
                            allocated=nodes_fb,
                            class_name=cls_fb,
                            ascendancy=asc_fb,
                            node_variants=variants_fb,
                        )
                with self._lock:
                    if gen != self._ai_gen or cancel_ev.is_set():
                        return
                    self._chat_history.append({"role": "assistant", "content": reply})
                    if passives_spec:
                        self._ai_passive_specs = list(passives_spec)
                    self._busy_ai = False
                    self._ai_cancel = None
                    self._pending_chat_rollback = None
                    self._last_failed_ai = None
                    self._save_chat_locked()
                    chat_view = self._build_chat_view()
                self._emit("chat_done", {"full_chat": chat_view, "ai_passives": self._resolve_ai_passives()})
            except llm.LLMCancelled:
                return
            except Exception as e:
                # Roll back failed turn so user can retry cleanly without duplicating messages
                with self._lock:
                    if gen != self._ai_gen or cancel_ev.is_set():
                        return
                    self._chat_history = self._chat_history[:prev_len]
                    self._chat_started_direct = prev_direct
                    self._first_direct_q = prev_first_q
                    self._chat_char_snap = prev_snap
                    self._busy_ai = False
                    self._ai_cancel = None
                    self._pending_chat_rollback = None
                    self._last_failed_ai = {"kind": "chat", "question": q}
                    self._save_chat_locked()
                self._emit("ai_error", {"error": str(e), "retryable": True, "kind": "chat", "question": q})

        threading.Thread(target=worker, daemon=True).start()
        return {"ok": True, "full_chat": chat_view_initial}

    def cancel_ai(self, kind: str = "all") -> dict:
        target = str(kind or "all").lower()
        emit_main = None
        emit_cmp = False
        with self._lock:
            if target in ("all", "main") and self._busy_ai:
                self._ai_gen += 1
                if self._ai_cancel is not None:
                    self._ai_cancel.set()
                    self._ai_cancel = None
                self._busy_ai = False
                if self._pending_chat_rollback is not None:
                    prev_len, prev_direct, prev_first_q, prev_snap = self._pending_chat_rollback
                    self._chat_history = self._chat_history[:prev_len]
                    self._chat_started_direct = prev_direct
                    self._first_direct_q = prev_first_q
                    self._chat_char_snap = prev_snap
                    self._pending_chat_rollback = None
                    self._save_chat_locked()
                emit_main = {"full_chat": self._build_chat_view()}
            if target in ("all", "compare") and self._cmp_ai_cancel is not None:
                self._cmp_ai_gen += 1
                self._cmp_ai_cancel.set()
                self._cmp_ai_cancel = None
                emit_cmp = True
        if emit_main is not None:
            self._emit("ai_cancelled", emit_main)
        if emit_cmp:
            self._emit("compare_ai_cancelled", {})
        return {"ok": True}

    def clear_chat(self) -> dict:
        with self._lock:
            if self._busy_ai:
                return {"ok": False, "error": i18n.t("ai_busy")}
            self._chat_history = []
            self._chat_started_direct = False
            self._first_direct_q = ""
            self._chat_char_snap = None
            self._ai_passive_specs = []
            self._last_failed_ai = None
            self._save_chat_locked()
        return {"ok": True, "full_chat": [], "ai_passives": []}

    def retry_last_ai(self) -> dict:
        last = self._last_failed_ai
        if not last:
            return {"ok": False, "error": "Nothing to retry"}
        if last.get("kind") == "chat" and last.get("question"):
            return self.send_chat(last["question"])
        if last.get("kind") == "analysis":
            return self.run_analysis(self._s.budget_amount, self._s.budget_currency, self._s.league)
        return {"ok": False, "error": "Nothing to retry"}

    # ------------------------------------------------------------ profiles API
    def list_profiles(self) -> dict:
        return {
            "ok": True,
            "profiles": self._serialize_profiles(),
            "active_profile_id": self._active_profile_id,
        }

    def create_profile(self, name: str = "") -> dict:
        with self._lock:
            if self._busy_ai:
                return {"ok": False, "error": i18n.t("ai_busy")}
            self._save_chat_locked()
        self._save_manual()
        self._save_goals()
        idx, entry = profiles_mod.create_profile(name=name)
        self._profiles_index = idx
        self._active_profile_id = entry["id"]
        self._manual = manual.ManualCharacter(name=entry["name"])
        self._goals = []
        self._build = None
        self._analysis = None
        self._source = "manual"
        self._active_pob_code = ""
        self._trade_rows = []
        self._last_price_check = None
        with self._lock:
            self._chat_history = []
            self._chat_started_direct = False
            self._first_direct_q = ""
            self._chat_char_snap = None
            self._ai_gen += 1
            self._ai_passive_specs = []
            self._last_failed_ai = None
        self._save_manual()
        self._save_goals()
        return {
            "ok": True,
            "profiles": self._serialize_profiles(),
            "active_profile_id": self._active_profile_id,
            "pob_code": "",
            "manual": self._serialize_manual(),
            "analysis": None,
            "goals": [],
            "chat": [],
            "ai_passives": [],
            "trade": [],
        }

    def switch_profile(self, profile_id: str) -> dict:
        ids = {p["id"] for p in self._profiles_index.get("profiles", [])}
        if profile_id not in ids:
            return {"ok": False, "error": "Profile not found"}
        if profile_id == self._active_profile_id:
            with self._lock:
                chat_view = self._build_chat_view()
            return {
                "ok": True,
                "profiles": self._serialize_profiles(),
                "active_profile_id": self._active_profile_id,
                "pob_code": self._active_pob_code,
                "manual": self._serialize_manual(),
                "analysis": self._serialize_analysis(self._analysis),
                "goals": self._serialize_goals(),
                "chat": chat_view,
                "ai_passives": self._resolve_ai_passives(),
                "trade": self._serialize_trade(),
            }
        with self._lock:
            if self._busy_ai:
                return {"ok": False, "error": i18n.t("ai_busy")}
            self._save_chat_locked()
        self._save_manual()
        self._save_goals()
        self._profiles_index["active_id"] = profile_id
        profiles_mod.save_index(self._profiles_index)
        self._active_profile_id = profile_id
        m_path, g_path, c_path = self._active_paths()
        self._manual = manual.load(m_path)
        self._goals = goals_mod.load(g_path)
        chat_data = profiles_mod.load_chat(c_path)
        with self._lock:
            self._chat_history = list(chat_data["history"])
            self._chat_started_direct = bool(chat_data["started_direct"])
            self._first_direct_q = str(chat_data["first_direct_q"])
            self._chat_char_snap = chat_data.get("char_snap")
            self._ai_gen += 1
            self._ai_passive_specs = list(chat_data.get("ai_passives") or [])
            self._last_failed_ai = None
            chat_view = self._build_chat_view()
        self._trade_rows = []
        self._last_price_check = None
        self._load_active_build()
        return {
            "ok": True,
            "profiles": self._serialize_profiles(),
            "active_profile_id": self._active_profile_id,
            "pob_code": self._active_pob_code,
            "manual": self._serialize_manual(),
            "analysis": self._serialize_analysis(self._analysis),
            "goals": self._serialize_goals(),
            "chat": chat_view,
            "ai_passives": self._resolve_ai_passives(),
            "trade": [],
        }

    def delete_profile(self, profile_id: str) -> dict:
        if len(self._profiles_index.get("profiles", [])) <= 1:
            return {"ok": False, "error": "Cannot delete the last profile"}
        with self._lock:
            if self._busy_ai:
                return {"ok": False, "error": i18n.t("ai_busy")}
        idx, _removed = profiles_mod.delete_profile(profile_id)
        self._profiles_index = idx
        if self._active_profile_id == profile_id:
            self._active_profile_id = idx["active_id"]
            m_path, g_path, c_path = self._active_paths()
            self._manual = manual.load(m_path)
            self._goals = goals_mod.load(g_path)
            chat_data = profiles_mod.load_chat(c_path)
            with self._lock:
                self._chat_history = list(chat_data["history"])
                self._chat_started_direct = bool(chat_data["started_direct"])
                self._first_direct_q = str(chat_data["first_direct_q"])
                self._chat_char_snap = chat_data.get("char_snap")
                self._ai_gen += 1
                self._ai_passive_specs = list(chat_data.get("ai_passives") or [])
                self._last_failed_ai = None
            self._trade_rows = []
            self._last_price_check = None
            self._load_active_build()
        with self._lock:
            chat_view = self._build_chat_view()
        return {
            "ok": True,
            "profiles": self._serialize_profiles(),
            "active_profile_id": self._active_profile_id,
            "pob_code": self._active_pob_code,
            "manual": self._serialize_manual(),
            "analysis": self._serialize_analysis(self._analysis),
            "goals": self._serialize_goals(),
            "chat": chat_view,
            "ai_passives": self._resolve_ai_passives(),
            "trade": self._serialize_trade(),
        }

    # ------------------------------------------------------------ trade & price check
    def open_goal_trade(self, slot: str) -> dict:
        norm = str(slot or "").strip()
        if not norm:
            return {"ok": False, "error": "Empty slot"}
        to_run = None
        with self._lock:
            existing = next((r for r in self._trade_rows if r.slot.lower() == norm.lower()), None)
            if existing is None and self._analysis is not None:
                ts = trade.slot_search(self._analysis, norm)
                if ts is not None:
                    self._trade_rows.append(ts)
                    to_run = ts
            snapshot = self._serialize_trade()
        if to_run is not None and self._analysis is not None:
            lg = self._s.league or "Standard"
            b_amt = self._s.budget_amount
            b_cur = self._s.budget_currency
            lvl = self._analysis.build.level

            def _worker():
                trade.run_search(to_run, lg, lvl, b_amt, b_cur)
                with self._lock:
                    updated = self._serialize_trade()
                self._emit("trade_update", updated)

            threading.Thread(target=_worker, daemon=True).start()
        return {"ok": True, "slot": norm, "trade": snapshot}

    def price_check_last(self) -> dict:
        c = self._last_compare
        if not c or not c.new:
            return {"ok": False, "error": "Nothing to price check"}
        self._run_price_check_bg(c.new, seq=self._compare_seq, update_toast=False)
        return {"ok": True, "started": True}

    def price_check_text(self, text: str = "") -> dict:
        src = text or clipboard.get_clipboard_text()
        it = parse_game_item(src or "")
        if not it:
            return {"ok": False, "error": i18n.t("compare_not_item")}
        res = trade.price_check_item(it, self._s.league or "Standard")
        self._last_price_check = res
        return {"ok": True, "price_check": res}

    def price_check_custom(self, floor: float = 0.8, enabled_filters: list | None = None) -> dict:
        c = self._last_compare
        if not c or not c.new:
            return {"ok": False, "error": "Nothing to price check"}
        try:
            eff_floor = max(0.5, min(1.0, float(floor)))
        except (TypeError, ValueError):
            eff_floor = 0.8
        sel = [str(x) for x in enabled_filters] if isinstance(enabled_filters, list) else None
        self._run_price_check_bg(
            c.new,
            seq=self._compare_seq,
            update_toast=False,
            floor=eff_floor,
            selected_filters=sel,
            use_economy=False,
        )
        return {"ok": True, "started": True}

    # ------------------------------------------------------------ passive tree API
    def _active_tree_version(self, version: str = "") -> str:
        if version:
            return str(version)
        if self._build and self._build.tree_version:
            return self._build.tree_version
        if self._manual.tree_version:
            return self._manual.tree_version
        return "1_0"

    def _active_tree_state(self, t=None) -> tuple[list[int], dict[int, int], str, str]:
        if self._source in ("pob", "oauth") and self._build is not None:
            nodes = [int(x) for x in (self._build.nodes or []) if str(x).isdigit()]
            variants = {
                int(k): int(v)
                for k, v in (getattr(self._build, "node_variants", None) or {}).items()
                if str(k).isdigit() and str(v).isdigit()
            }
            raw_cls = self._build.class_name
            raw_asc = self._build.ascendancy
        else:
            nodes = [int(x) for x in (self._manual.nodes or []) if str(x).isdigit()]
            variants = {
                int(k): int(v)
                for k, v in (getattr(self._manual, "node_variants", None) or {}).items()
                if str(k).isdigit() and str(v).isdigit()
            }
            raw_cls = self._manual.class_name
            raw_asc = self._manual.ascendancy
        cls_name, asc_name = tree_mod.normalize_class_ascendancy(raw_cls, raw_asc, tree=t, nodes=nodes)
        return nodes, variants, cls_name, asc_name

    def _resolve_ai_passives(self, t=None) -> list[dict]:
        with self._lock:
            specs = list(self._ai_passive_specs or [])
        if not specs:
            return []
        if t is None:
            t = tree_mod.load(self._active_tree_version())
        if t is None:
            return []
        nodes, variants, cls_name, asc_name = self._active_tree_state(t)
        return t.plan_recommendations(
            specs,
            nodes,
            class_name=cls_name,
            ascendancy=asc_name,
            node_variants=variants,
        )

    def clear_ai_passives(self) -> dict:
        with self._lock:
            self._ai_passive_specs = []
            self._save_chat_locked()
        return {"ok": True, "ai_passives": []}

    def get_passive_tree(self, version: str = "") -> dict:
        ver = self._active_tree_version(version)
        t = tree_mod.load(ver)
        if t is None:
            msg = (
                "Не вдалося завантажити дані пасивного дерева."
                if self._s.language == "uk"
                else "Failed to load passive skill tree data."
            )
            return {"ok": False, "error": msg}
        t_ver = t.version or ver
        payload = self._tree_payload_cache.get(t_ver)
        if payload is None:
            payload = t.to_canvas_payload()
            self._tree_payload_cache[t_ver] = payload
        nodes, variants, class_name, ascendancy = self._active_tree_state(t)
        summary = self._serialize_tree_summary(
            t,
            nodes,
            class_name=class_name,
            ascendancy=ascendancy,
            node_variants=variants,
        )
        return {
            "ok": True,
            "tree": payload,
            "allocated": nodes,
            "node_variants": {str(k): int(v) for k, v in variants.items()},
            "source": self._source,
            "class_name": class_name,
            "ascendancy": ascendancy,
            "summary": summary,
            "ai_passives": self._resolve_ai_passives(t),
        }

    def toggle_passive_node(self, node_id: int, auto_path: bool = False) -> dict:
        try:
            nid = int(node_id)
        except (TypeError, ValueError):
            return {"ok": False, "error": "Invalid node ID"}
        ver = self._active_tree_version()
        t = tree_mod.load(ver)
        if t is None:
            return {"ok": False, "error": "Passive tree data unavailable"}
        if nid not in t.nodes:
            return {"ok": False, "error": "Node not found"}

        cur, variants, cls_name, asc_name = self._active_tree_state(t)

        cur_set = set(cur)
        if nid in cur_set:
            drop_ids = {nid}
            drop_ids.update(t.choice_group_children(nid))
            updated = [x for x in cur if x not in drop_ids]
            for did in drop_ids:
                variants.pop(did, None)
            # Drop child variantRequirement nodes that depended on the removed parent node
            updated = [
                x for x in updated
                if not ((tn := t.nodes.get(x)) and tn.variant_req and tn.variant_req["node_id"] in drop_ids)
            ]
        else:
            target_node = t.nodes.get(nid)
            if target_node and target_node.ascendancy and not asc_name:
                cls_name, asc_name = tree_mod.normalize_class_ascendancy(cls_name, target_node.ascendancy, tree=t)
            if auto_path:
                path = t.shortest_path(cur, nid, class_name=cls_name, ascendancy=asc_name, node_variants=variants)
                add_ids = path or [nid]
            else:
                add_ids = [nid]
            updated = list(cur)
            for aid in add_ids:
                tn = t.nodes.get(aid)
                if tn and tn.is_multiple_choice_option:
                    sibs = set(t.choice_group_siblings(aid))
                    if sibs:
                        updated = [x for x in updated if x not in sibs]
                        cur_set -= sibs
                        for sid in sibs:
                            variants.pop(sid, None)
                if aid not in cur_set:
                    updated.append(aid)
                    cur_set.add(aid)
                if tn and tn.variant_options and aid not in variants:
                    variants[aid] = tn.variant_options[0]["effect_id"]
                if tn and tn.ascendancy and not asc_name:
                    cls_name, asc_name = tree_mod.normalize_class_ascendancy(cls_name, tn.ascendancy, tree=t)

        if self._source in ("pob", "oauth") and self._build is not None:
            self._build.nodes = updated
            self._build.node_variants = variants
            self._build.class_name = cls_name
            self._build.ascendancy = asc_name
            if not self._build.tree_version:
                self._build.tree_version = t.version or ver
            a_dict = self._set_active_build(self._build, self._source, pob_code=self._active_pob_code)
        else:
            self._manual.nodes = updated
            self._manual.node_variants = variants
            self._manual.class_name = cls_name
            self._manual.ascendancy = asc_name
            self._manual.tree_version = t.version or ver
            self._save_manual()
            a_dict = self._set_active_build(manual.to_build(self._manual), "manual")

        return {
            "ok": True,
            "allocated": updated,
            "node_variants": {str(k): int(v) for k, v in variants.items()},
            "summary": self._serialize_tree_summary(t, updated, class_name=cls_name, ascendancy=asc_name, node_variants=variants),
            "ai_passives": self._resolve_ai_passives(t),
            "analysis": a_dict,
            "manual": self._serialize_manual(),
            "profiles": self._serialize_profiles(),
        }

    def set_passive_variant(self, node_id: int, effect_id: int, auto_path: bool = True) -> dict:
        try:
            nid = int(node_id)
            eid = int(effect_id)
        except (TypeError, ValueError):
            return {"ok": False, "error": "Invalid node or variant ID"}
        ver = self._active_tree_version()
        t = tree_mod.load(ver)
        if t is None:
            return {"ok": False, "error": "Passive tree data unavailable"}
        tn = t.nodes.get(nid)
        if tn is None:
            return {"ok": False, "error": "Node not found"}
        valid_eids = {int(o["effect_id"]) for o in (tn.variant_options or [])}
        if eid not in valid_eids:
            return {"ok": False, "error": "Invalid variant option"}

        cur, variants, cls_name, asc_name = self._active_tree_state(t)

        if tn.ascendancy and (not asc_name or not t._node_belongs_to_asc(tn, asc_name)):
            cls_name, asc_name = tree_mod.normalize_class_ascendancy(cls_name, tn.ascendancy, tree=t)

        updated = list(cur)
        if nid not in set(updated):
            add_ids = (
                t.shortest_path(updated, nid, class_name=cls_name, ascendancy=asc_name, node_variants=variants)
                if auto_path
                else [nid]
            )
            for aid in (add_ids or [nid]):
                if aid not in updated:
                    updated.append(aid)

        variants[nid] = eid
        # Remove allocated variantRequirement children belonging to a different option of this node
        updated = [
            x for x in updated
            if not (
                (cn := t.nodes.get(x))
                and cn.variant_req
                and cn.variant_req["node_id"] == nid
                and cn.variant_req["effect_id"] != eid
            )
        ]

        if self._source in ("pob", "oauth") and self._build is not None:
            self._build.nodes = updated
            self._build.node_variants = variants
            self._build.class_name = cls_name
            self._build.ascendancy = asc_name
            if not self._build.tree_version:
                self._build.tree_version = t.version or ver
            a_dict = self._set_active_build(self._build, self._source, pob_code=self._active_pob_code)
        else:
            self._manual.nodes = updated
            self._manual.node_variants = variants
            self._manual.class_name = cls_name
            self._manual.ascendancy = asc_name
            self._manual.tree_version = t.version or ver
            self._save_manual()
            a_dict = self._set_active_build(manual.to_build(self._manual), "manual")

        return {
            "ok": True,
            "allocated": updated,
            "node_variants": {str(k): int(v) for k, v in variants.items()},
            "summary": self._serialize_tree_summary(t, updated, class_name=cls_name, ascendancy=asc_name, node_variants=variants),
            "ai_passives": self._resolve_ai_passives(t),
            "analysis": a_dict,
            "manual": self._serialize_manual(),
            "profiles": self._serialize_profiles(),
        }

    def set_passive_nodes(
        self,
        node_ids: list,
        class_name: str | None = None,
        ascendancy: str | None = None,
    ) -> dict:
        seen: set[int] = set()
        clean: list[int] = []
        for raw in node_ids or []:
            if str(raw).isdigit():
                nid = int(raw)
                if nid not in seen:
                    seen.add(nid)
                    clean.append(nid)
        ver = self._active_tree_version()
        t = tree_mod.load(ver)

        if self._source in ("pob", "oauth") and self._build is not None:
            raw_cls = str(class_name).strip() if class_name is not None else self._build.class_name
            raw_asc = str(ascendancy).strip() if ascendancy is not None else self._build.ascendancy
            eff_cls, eff_asc = tree_mod.normalize_class_ascendancy(
                raw_cls, raw_asc, tree=t, nodes=None if ascendancy is not None else clean
            )
            variants = {
                int(k): int(v)
                for k, v in (getattr(self._build, "node_variants", None) or {}).items()
                if str(k).isdigit() and str(v).isdigit() and int(k) in seen
            }
            self._build.nodes = clean
            self._build.node_variants = variants
            self._build.class_name = eff_cls
            self._build.ascendancy = eff_asc
            if t is not None and not self._build.tree_version:
                self._build.tree_version = t.version or ver
            a_dict = self._set_active_build(self._build, self._source, pob_code=self._active_pob_code)
        else:
            raw_cls = str(class_name).strip() if class_name is not None else self._manual.class_name
            raw_asc = str(ascendancy).strip() if ascendancy is not None else self._manual.ascendancy
            eff_cls, eff_asc = tree_mod.normalize_class_ascendancy(
                raw_cls, raw_asc, tree=t, nodes=None if ascendancy is not None else clean
            )
            variants = {
                int(k): int(v)
                for k, v in (getattr(self._manual, "node_variants", None) or {}).items()
                if str(k).isdigit() and str(v).isdigit() and int(k) in seen
            }
            self._manual.nodes = clean
            self._manual.node_variants = variants
            self._manual.class_name = eff_cls
            self._manual.ascendancy = eff_asc
            if t is not None:
                self._manual.tree_version = t.version or ver
            self._save_manual()
            a_dict = self._set_active_build(manual.to_build(self._manual), "manual")

        return {
            "ok": True,
            "allocated": clean,
            "node_variants": {str(k): int(v) for k, v in variants.items()},
            "summary": self._serialize_tree_summary(t, clean, class_name=eff_cls, ascendancy=eff_asc, node_variants=variants) if t else None,
            "ai_passives": self._resolve_ai_passives(t),
            "analysis": a_dict,
            "manual": self._serialize_manual(),
            "profiles": self._serialize_profiles(),
        }

    def check_updates(self) -> dict:
        info = updater.check_latest_release()
        if info is None:
            msg = (
                "Не вдалося перевірити оновлення на GitHub."
                if self._s.language == "uk"
                else "Failed to check GitHub for updates."
            )
            return {"ok": False, "error": msg, "update_info": None}
        self._update_info = info
        self._emit("update_available", info)
        return {"ok": True, "update_info": info}

    def _exit_for_update(self) -> None:
        self._allow_close = True
        try:
            self._stop_background()
        except Exception:
            pass
        if self._on_exit_hook is not None:
            try:
                self._on_exit_hook()
            except Exception:
                pass
        if self._win:
            try:
                self._win.destroy()
            except Exception:
                pass

    def install_update(self) -> dict:
        with self._lock:
            if self._updating:
                msg = (
                    "Оновлення вже завантажується…"
                    if self._s.language == "uk"
                    else "Update is already downloading…"
                )
                return {"ok": False, "error": msg}

        info = self._update_info or updater.check_latest_release()
        if not info or not info.get("available"):
            msg = (
                "Новіших оновлень не знайдено."
                if self._s.language == "uk"
                else "No newer update available."
            )
            return {"ok": False, "error": msg}

        if os.name != "nt" or not info.get("is_installer"):
            url = str(info.get("url") or "")
            if url.startswith("https://"):
                webbrowser.open(url)
            return {"ok": True, "opened_browser": True, "url": url}

        with self._lock:
            if self._updating:
                msg = (
                    "Оновлення вже завантажується…"
                    if self._s.language == "uk"
                    else "Update is already downloading…"
                )
                return {"ok": False, "error": msg}
            self._updating = True

        total_est = int(info.get("asset_size") or 0)

        def worker():
            last_emit = [0.0]

            def on_progress(downloaded: int, total: int):
                now = time.monotonic()
                eff_total = total or total_est
                pct = int(min(100, (downloaded * 100) / eff_total)) if eff_total > 0 else 0
                if now - last_emit[0] >= 0.1 or (eff_total > 0 and downloaded >= eff_total):
                    last_emit[0] = now
                    self._emit("update_progress", {
                        "stage": "downloading",
                        "downloaded": downloaded,
                        "total": eff_total,
                        "percent": pct,
                    })

            try:
                self._emit("update_progress", {
                    "stage": "downloading",
                    "downloaded": 0,
                    "total": total_est,
                    "percent": 0,
                })
                exe_path = updater.download_installer(info, on_progress=on_progress)
                size = exe_path.stat().st_size if exe_path.exists() else total_est
                self._emit("update_progress", {
                    "stage": "launching",
                    "downloaded": size,
                    "total": size,
                    "percent": 100,
                })
                updater.launch_installer(exe_path)
                self._emit("update_ready", {
                    "launched": True,
                    "latest": info.get("latest"),
                    "path": str(exe_path),
                })
                t = threading.Timer(2.0, self._exit_for_update)  # time to read that the app will reopen
                t.daemon = True
                t.start()
            except Exception as e:
                with self._lock:
                    self._updating = False
                self._emit("update_error", {"error": str(e)})

        threading.Thread(target=worker, daemon=True).start()
        return {"ok": True, "started": True, "latest": info.get("latest")}

    def compare_clipboard(self) -> dict:
        txt = clipboard.get_clipboard_text()
        if not txt:
            return {"ok": False, "error": i18n.t("compare_not_item")}
        return self.compare_text(txt)

    def compare_text(self, text: str) -> dict:
        it = parse_game_item(text or "")
        if not it:
            return {"ok": False, "error": i18n.t("compare_not_item")}
        self._remember_item(it)
        return {"ok": True, "comparison": self._compare_item(it)}

    def open_history_item(self, item_id: int) -> dict:
        with self._lock:
            it = next((h["item"] for h in self._history if h["id"] == item_id), None)
        if it is None:
            return {"ok": False, "error": i18n.t("compare_not_item")}
        return {"ok": True, "comparison": self._compare_item(it)}

    def equip_last_compare(self) -> dict:
        c = self._last_compare
        if not c or not c.new or not c.slot or c.verdict in ("noslot", "blocked", "unid"):
            return {"ok": False, "error": "Cannot equip this item"}
        if self._source in ("pob", "oauth") and self._build is not None:
            self._build.items[c.slot] = c.new
            a_dict = self._set_active_build(self._build, self._source, pob_code=self._active_pob_code)
            assigned_slot = c.slot
        else:
            res = manual.equip_item(self._manual, c.new, preferred_slot=c.slot)
            if not res:
                return {"ok": False, "error": i18n.t("compare_not_item")}
            assigned_slot, _ = res
            self._save_manual()
            a_dict = self._set_active_build(manual.to_build(self._manual), "manual")
        sc = self._compare_item(c.new)
        return {
            "ok": True,
            "slot": assigned_slot,
            "title": c.new.title,
            "manual": self._serialize_manual(),
            "analysis": a_dict,
            "comparison": sc,
            "profiles": self._serialize_profiles(),
        }

    def ask_ai_compare(self) -> dict:
        c = self._last_compare
        if not c:
            return {"ok": False, "error": "Nothing to compare"}
        if self._s.provider != "ollama" and not self._s.api_key:
            return {"ok": False, "error": i18n.t("ai_no_key")}
        msgs = prompts.compare_prompt(
            self._analysis,
            c.slot,
            c.new.to_text(),
            c.current.to_text() if c.current else "",
            self._s.language,
            item_class=c.new.item_class,
        )
        sysmsg = prompts.system_prompt(self._s.language)
        with self._lock:
            if self._cmp_ai_cancel is not None:
                self._cmp_ai_cancel.set()
            self._cmp_ai_gen += 1
            gen = self._cmp_ai_gen
            cancel_ev = threading.Event()
            self._cmp_ai_cancel = cancel_ev

        def on_retry(attempt, total, err):
            if cancel_ev.is_set() or gen != self._cmp_ai_gen:
                return
            self._emit("compare_ai_retry", {"attempt": attempt, "total": total, "error": err})

        last_emit = [0.0]

        def on_chunk(_delta: str, full_text: str):
            if cancel_ev.is_set() or gen != self._cmp_ai_gen:
                return
            now = time.monotonic()
            if now - last_emit[0] >= 0.06:
                last_emit[0] = now
                self._emit("compare_ai_chunk", {"text": full_text})

        def worker():
            try:
                reply = llm.chat(
                    self._s,
                    sysmsg,
                    msgs,
                    on_retry=on_retry,
                    on_chunk=on_chunk,
                    cancel_event=cancel_ev,
                )
                with self._lock:
                    if gen != self._cmp_ai_gen or cancel_ev.is_set():
                        return
                    self._cmp_ai_cancel = None
                self._emit("compare_ai_done", {"markdown": reply})
            except llm.LLMCancelled:
                return
            except Exception as e:
                with self._lock:
                    if gen != self._cmp_ai_gen or cancel_ev.is_set():
                        return
                    self._cmp_ai_cancel = None
                self._emit("compare_ai_error", {"error": str(e)})

        threading.Thread(target=worker, daemon=True).start()
        return {"ok": True, "started": True}

    def open_url(self, url: str) -> dict:
        if url and url.startswith(("https://", "http://")):
            webbrowser.open(url)
            return {"ok": True}
        return {"ok": False}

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

    # ------------------------------------------------------------ window chrome
    def win_minimize(self) -> dict:
        if self._can_minimize_to_tray():
            self._hide_window()
            return {"ok": True, "minimized_to_tray": True}
        if self._win:
            try:
                self._win.minimize()
            except Exception:
                pass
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
            except Exception:
                pass
        return {"ok": True, "maximized": self._is_max}

    def win_close(self) -> dict:
        if self._can_minimize_to_tray():
            self._hide_window()
            return {"ok": True, "minimized_to_tray": True}
        self._quit_app()
        return {"ok": True, "minimized_to_tray": False}
