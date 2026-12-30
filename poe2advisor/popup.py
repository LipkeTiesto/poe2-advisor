"""Always-on-top, non-focus-stealing dark toast popup using tkinter + Win32 WS_EX_NOACTIVATE."""
from __future__ import annotations

import ctypes
import gc
import logging
import queue
import threading
from ctypes import wintypes

from .clipboard import _POINT, get_cursor_pos

log = logging.getLogger(__name__)

GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
SW_SHOWNOACTIVATE = 4
MONITOR_DEFAULTTONEAREST = 2
VK_ESCAPE = 0x1B


class _RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


class _MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", ctypes.c_uint32),
        ("rcMonitor", _RECT),
        ("rcWork", _RECT),
        ("dwFlags", ctypes.c_uint32),
    ]


_user32 = ctypes.windll.user32 if hasattr(ctypes, "windll") else None
if _user32 is not None:
    try:
        _user32.MonitorFromPoint.argtypes = [_POINT, wintypes.DWORD]
        _user32.MonitorFromPoint.restype = wintypes.HANDLE
        _user32.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_MONITORINFO)]
        _user32.GetMonitorInfoW.restype = wintypes.BOOL
        _user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
        _user32.GetAsyncKeyState.restype = ctypes.c_short
    except Exception as exc:
        log.debug("Failed to configure popup user32 argtypes: %s", exc)


def scaled_font_size(base: int, font_scale: float) -> int:
    """Scale a base Tk font point size safely within the supported overlay range."""
    try:
        s = float(font_scale)
    except (TypeError, ValueError):
        s = 1.0
    return max(7, int(round(base * max(0.8, min(1.6, s)))))


def _prime_escape_state(state: dict, user32_mod=None) -> None:
    """Flush stale GetAsyncKeyState LSB before displaying a new toast."""
    u32 = user32_mod if user32_mod is not None else _user32
    if u32 is None:
        state["esc_down"] = False
        return
    try:
        raw = int(u32.GetAsyncKeyState(VK_ESCAPE))
        state["esc_down"] = bool(raw & 0x8000)
    except Exception as exc:
        log.debug("GetAsyncKeyState prime failed: %s", exc)
        state["esc_down"] = False


def _poll_escape_pressed(state: dict, user32_mod=None) -> bool:
    """Passively detect a fresh Escape press without swallowing the key from PoE2."""
    u32 = user32_mod if user32_mod is not None else _user32
    if u32 is None:
        return False
    try:
        raw = int(u32.GetAsyncKeyState(VK_ESCAPE))
    except Exception as exc:
        log.debug("GetAsyncKeyState poll failed: %s", exc)
        return False
    down = bool(raw & 0x8000)
    pressed_since = bool(raw & 0x0001)
    was_down = bool(state.get("esc_down"))
    state["esc_down"] = down
    return bool((down and not was_down) or (pressed_since and not was_down))


def get_monitor_work_area(cx: int, cy: int, fallback_w: int, fallback_h: int) -> tuple[int, int, int, int]:
    """Return (left, top, right, bottom) work area for the monitor containing (cx, cy)."""
    if _user32 is None:
        return 0, 0, fallback_w, fallback_h
    try:
        hmon = _user32.MonitorFromPoint(_POINT(int(cx), int(cy)), MONITOR_DEFAULTTONEAREST)
        if not hmon:
            return 0, 0, fallback_w, fallback_h
        mi = _MONITORINFO()
        mi.cbSize = ctypes.sizeof(_MONITORINFO)
        if _user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
            return int(mi.rcWork.left), int(mi.rcWork.top), int(mi.rcWork.right), int(mi.rcWork.bottom)
    except Exception as exc:
        log.debug("get_monitor_work_area failed: %s", exc)
    return 0, 0, fallback_w, fallback_h


def compute_toast_pos(
    cx: int,
    cy: int,
    w: int,
    h: int,
    work_area: tuple[int, int, int, int],
    placement: str = "cursor",
    margin: int = 16,
) -> tuple[int, int]:
    """Clamp toast position cleanly inside the given monitor work area (supports negative coords)."""
    left, top, right, bottom = work_area
    if placement == "top-left":
        return int(left + margin), int(top + margin)
    if placement == "top-right":
        return int(max(left + margin, right - w - margin)), int(top + margin)
    if placement == "bottom-left":
        return int(left + margin), int(max(top + margin, bottom - h - margin))
    if placement == "bottom-right":
        return int(max(left + margin, right - w - margin)), int(max(top + margin, bottom - h - margin))
    max_x = max(left + 8, right - w - 12)
    max_y = max(top + 8, bottom - h - 12)
    x = max(left + 8, min(cx + 18, max_x))
    y = max(top + 8, min(cy + 18, max_y))
    return int(x), int(y)


def _make_no_activate(hwnd: int) -> None:
    if _user32 is None:
        return
    try:
        style = _user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        _user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE)
    except Exception as exc:
        log.debug("_make_no_activate failed: %s", exc)


_VALID_PLACEMENTS = ("cursor", "top-left", "top-right", "bottom-left", "bottom-right")


class CompareToast:
    """Shows compact dark comparison / capture toasts without stealing focus from PoE2."""

    def __init__(self):
        self._q: queue.Queue = queue.Queue()
        self._started = False
        self._thread: threading.Thread | None = None
        self._cfg = {
            "duration_ms": 8000,
            "placement": "cursor",
            "font_scale": 1.0,
            "opacity": 0.95,
            "dismiss_esc": True,
        }

    def start(self) -> None:
        if self._started:
            return
        self._started = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._started:
            self._q.put(("quit", None))
            if self._thread is not None:
                self._thread.join(timeout=2.0)

    def configure(
        self,
        *,
        duration_sec: float | None = None,
        placement: str | None = None,
        font_scale: float | None = None,
        opacity: float | None = None,
        dismiss_esc: bool | None = None,
    ) -> None:
        if duration_sec is not None:
            try:
                dur = max(2.0, min(30.0, float(duration_sec)))
                self._cfg["duration_ms"] = int(round(dur * 1000))
            except (TypeError, ValueError):
                pass
        if placement is not None and placement in _VALID_PLACEMENTS:
            self._cfg["placement"] = str(placement)
        if font_scale is not None:
            try:
                self._cfg["font_scale"] = round(max(0.8, min(1.6, float(font_scale))), 2)
            except (TypeError, ValueError):
                pass
        if opacity is not None:
            try:
                self._cfg["opacity"] = round(max(0.4, min(1.0, float(opacity))), 2)
            except (TypeError, ValueError):
                pass
        if dismiss_esc is not None:
            self._cfg["dismiss_esc"] = bool(dismiss_esc)
        if self._started:
            self._q.put(("config", dict(self._cfg)))

    def hide(self) -> None:
        if self._started:
            self._q.put(("hide", None))

    def _run(self) -> None:
        self._loop()
        # Tk objects must die in the thread that made them, or Tcl aborts the process on exit.
        gc.collect()

    def show_message(self, title: str, subtitle: str, color: str = "#5b9a62", duration_ms: int = 3000) -> None:
        if not self._started:
            self.start()
        self._q.put(("toast", {
            "token": 0,
            "title": title,
            "verdict": subtitle,
            "verdict_color": color,
            "price_line": "",
            "price_color": "#e6c656",
            "rows": [],
            "duration_ms": int(duration_ms),
        }))

    def show_comparison(
        self,
        title: str,
        slot: str,
        verdict: str,
        verdict_color: str,
        rows: list[tuple[str, str, str]],
        duration_ms: int | None = None,
        what_it_is: str = "",
        where_to_use: str = "",
        notes: list[str] | None = None,
        token: int = 0,
        price_line: str = "",
        style_override: dict | None = None,
    ) -> None:
        if not self._started:
            self.start()
        eff_dur = int(self._cfg["duration_ms"]) if duration_ms is None else int(duration_ms)
        self._q.put(("toast", {
            "token": int(token or 0),
            "title": f"{title}  →  {slot}" if slot else title,
            "verdict": verdict,
            "verdict_color": verdict_color,
            "price_line": price_line or "",
            "price_color": "#e6c656",
            "what_it_is": what_it_is or "",
            "where_to_use": where_to_use or "",
            "notes": list(notes or [])[:2],
            "rows": rows,
            "duration_ms": eff_dur,
            "style_override": dict(style_override) if style_override else None,
        }))

    def update_price(self, token: int, price_line: str, color: str = "#e6c656") -> None:
        if not self._started:
            return
        self._q.put(("price", {
            "token": int(token or 0),
            "price_line": price_line or "",
            "color": color,
        }))

    def _loop(self) -> None:
        import tkinter as tk

        root = tk.Tk()
        root.withdraw()
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.configure(bg="#48484d")

        frame = tk.Frame(root, bg="#1b1b1e", padx=12, pady=10)
        frame.pack(fill="both", expand=True, padx=1, pady=1)

        cfg = dict(self._cfg)
        esc_state = {"esc_down": False}
        hide_job = {"id": None}
        current = {"token": 0, "payload": None, "visible": False, "cursor": (100, 100)}

        def hide(_event=None):
            if hide_job["id"] is not None:
                try:
                    root.after_cancel(hide_job["id"])
                except Exception as exc:
                    log.debug("after_cancel failed: %s", exc)
                hide_job["id"] = None
            current["visible"] = False
            root.withdraw()

        frame.bind("<Button-1>", hide)

        def render(payload: dict, keep_pos: bool = False):
            for w in frame.winfo_children():
                w.destroy()
            current["token"] = int(payload.get("token") or 0)
            current["payload"] = dict(payload)

            override = payload.get("style_override") or {}
            scale = float(override.get("font_scale", cfg["font_scale"]))
            opacity = float(override.get("opacity", cfg["opacity"]))
            placement = str(override.get("placement", cfg["placement"]))
            wrap = int(round(360 * max(0.8, min(1.6, scale))))
            frame.configure(padx=max(8, int(round(12 * scale))), pady=max(6, int(round(10 * scale))))

            f_title = ("Segoe UI", scaled_font_size(9, scale), "bold")
            f_verdict = ("Segoe UI", scaled_font_size(10, scale), "bold")
            f_small_bold = ("Segoe UI", scaled_font_size(8, scale), "bold")
            f_small = ("Segoe UI", scaled_font_size(8, scale))

            lbl_t = tk.Label(frame, text=payload["title"], bg="#1b1b1e", fg="#eeeeee",
                             font=f_title, anchor="w", justify="left", wraplength=wrap)
            lbl_t.pack(fill="x")
            lbl_t.bind("<Button-1>", hide)

            lbl_v = tk.Label(frame, text=payload["verdict"], bg="#1b1b1e", fg=payload["verdict_color"],
                             font=f_verdict, anchor="w", justify="left", pady=2, wraplength=wrap)
            lbl_v.pack(fill="x")
            lbl_v.bind("<Button-1>", hide)

            price_line = payload.get("price_line")
            if price_line:
                lbl_p = tk.Label(frame, text=price_line, bg="#1b1b1e", fg=payload.get("price_color", "#e6c656"),
                                 font=f_small_bold, anchor="w", justify="left", pady=1, wraplength=wrap)
                lbl_p.pack(fill="x")
                lbl_p.bind("<Button-1>", hide)

            what = payload.get("what_it_is")
            if what:
                lbl_w = tk.Label(frame, text=what, bg="#1b1b1e", fg="#aaaaaa",
                                 font=f_small, anchor="w", justify="left", pady=1, wraplength=wrap)
                lbl_w.pack(fill="x")
                lbl_w.bind("<Button-1>", hide)

            where = payload.get("where_to_use")
            if where:
                lbl_u = tk.Label(frame, text=where, bg="#1b1b1e", fg="#eeeeee",
                                 font=f_small_bold, anchor="w", justify="left", pady=2, wraplength=wrap)
                lbl_u.pack(fill="x")
                lbl_u.bind("<Button-1>", hide)

            for note in (payload.get("notes") or [])[:2]:
                lbl_n = tk.Label(frame, text=f"⚠ {note}", bg="#1b1b1e", fg="#d4a72c",
                                 font=f_small, anchor="w", justify="left", pady=1, wraplength=wrap)
                lbl_n.pack(fill="x")
                lbl_n.bind("<Button-1>", hide)

            rows = payload.get("rows") or []
            if rows:
                tbl = tk.Frame(frame, bg="#1b1b1e", pady=2)
                tbl.pack(fill="x")
                for i, (stat, delta, col) in enumerate(rows[:10]):
                    s_lbl = tk.Label(tbl, text=stat, bg="#1b1b1e", fg="#aaaaaa",
                                     font=f_small, anchor="w")
                    s_lbl.grid(row=i, column=0, sticky="w", padx=(0, 14))
                    d_lbl = tk.Label(tbl, text=delta, bg="#1b1b1e", fg=col,
                                     font=f_small_bold, anchor="e")
                    d_lbl.grid(row=i, column=1, sticky="e")
                    s_lbl.bind("<Button-1>", hide)
                    d_lbl.bind("<Button-1>", hide)

            root.update_idletasks()
            w = root.winfo_reqwidth()
            h = root.winfo_reqheight()
            if not keep_pos:
                cx, cy = get_cursor_pos()
                current["cursor"] = (cx, cy)
            else:
                cx, cy = current["cursor"]
            work = get_monitor_work_area(cx, cy, root.winfo_screenwidth(), root.winfo_screenheight())
            x, y = compute_toast_pos(cx, cy, w, h, work, placement=placement)
            root.geometry(f"{w}x{h}{x:+d}{y:+d}")

            try:
                root.attributes("-alpha", max(0.4, min(1.0, opacity)))
            except Exception as exc:
                log.debug("Failed to set toast alpha: %s", exc)

            try:
                hwnd = root.winfo_id()
                parent_hwnd = _user32.GetParent(hwnd) or hwnd
                _make_no_activate(parent_hwnd)
                _user32.ShowWindow(parent_hwnd, SW_SHOWNOACTIVATE)
            except Exception:
                root.deiconify()
            root.attributes("-topmost", True)
            if not keep_pos:
                _prime_escape_state(esc_state)
            current["visible"] = True

            if hide_job["id"] is not None:
                root.after_cancel(hide_job["id"])
            hide_job["id"] = root.after(int(payload.get("duration_ms") or cfg["duration_ms"]), hide)

        def poll():
            while True:
                try:
                    kind, payload = self._q.get_nowait()
                except queue.Empty:
                    break
                if kind == "quit":
                    root.destroy()
                    return
                try:
                    if kind == "config" and isinstance(payload, dict):
                        cfg.update(payload)
                        if current["visible"]:
                            try:
                                root.attributes("-alpha", max(0.4, min(1.0, float(cfg["opacity"]))))
                            except Exception as exc:
                                log.debug("Failed to update toast alpha: %s", exc)
                    elif kind == "hide":
                        hide()
                    elif kind == "toast":
                        render(payload, keep_pos=False)
                    elif kind == "price":
                        if (
                            current["visible"]
                            and current["payload"] is not None
                            and int(payload.get("token") or 0) == current["token"]
                        ):
                            updated = dict(current["payload"])
                            updated["price_line"] = payload.get("price_line", "")
                            updated["price_color"] = payload.get("color", "#e6c656")
                            updated["duration_ms"] = int(current["payload"].get("duration_ms") or cfg["duration_ms"])
                            render(updated, keep_pos=True)
                except Exception as exc:
                    log.warning("Toast event %r failed: %s", kind, exc)  # one bad toast must not stop the following ones
            if current["visible"] and cfg.get("dismiss_esc", True) and _poll_escape_pressed(esc_state):
                hide()
            root.after(50 if current["visible"] else 80, poll)

        root.after(80, poll)
        try:
            root.mainloop()
        except Exception as exc:
            log.warning("Toast Tk mainloop exited with error: %s", exc)
