"""Always-on-top, non-focus-stealing dark toast popup using tkinter + Win32 WS_EX_NOACTIVATE."""
from __future__ import annotations

import ctypes
import queue
import threading
from ctypes import wintypes

from .clipboard import _POINT, get_cursor_pos

GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
SW_SHOWNOACTIVATE = 4
MONITOR_DEFAULTTONEAREST = 2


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
    except Exception:
        pass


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
    except Exception:
        pass
    return 0, 0, fallback_w, fallback_h


def compute_toast_pos(
    cx: int,
    cy: int,
    w: int,
    h: int,
    work_area: tuple[int, int, int, int],
) -> tuple[int, int]:
    """Clamp toast position cleanly inside the given monitor work area (supports negative coords)."""
    left, top, right, bottom = work_area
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
    except Exception:
        pass


class CompareToast:
    """Shows compact dark comparison / capture toasts without stealing focus from PoE2."""

    def __init__(self):
        self._q: queue.Queue = queue.Queue()
        self._started = False

    def start(self) -> None:
        if self._started:
            return
        self._started = True
        t = threading.Thread(target=self._loop, daemon=True)
        t.start()

    def stop(self) -> None:
        if self._started:
            self._q.put(("quit", None))

    def show_message(self, title: str, subtitle: str, color: str = "#34d399", duration_ms: int = 3000) -> None:
        if not self._started:
            self.start()
        self._q.put(("toast", {
            "token": 0,
            "title": title,
            "verdict": subtitle,
            "verdict_color": color,
            "price_line": "",
            "price_color": "#d9b468",
            "rows": [],
            "duration_ms": duration_ms,
        }))

    def show_comparison(
        self,
        title: str,
        slot: str,
        verdict: str,
        verdict_color: str,
        rows: list[tuple[str, str, str]],
        duration_ms: int = 8000,
        what_it_is: str = "",
        where_to_use: str = "",
        notes: list[str] | None = None,
        token: int = 0,
        price_line: str = "",
    ) -> None:
        if not self._started:
            self.start()
        self._q.put(("toast", {
            "token": int(token or 0),
            "title": f"{title}  →  {slot}" if slot else title,
            "verdict": verdict,
            "verdict_color": verdict_color,
            "price_line": price_line or "",
            "price_color": "#d9b468",
            "what_it_is": what_it_is or "",
            "where_to_use": where_to_use or "",
            "notes": list(notes or [])[:2],
            "rows": rows,
            "duration_ms": duration_ms,
        }))

    def update_price(self, token: int, price_line: str, color: str = "#d9b468") -> None:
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
        root.configure(bg="#262b36")

        frame = tk.Frame(root, bg="#14171d", padx=12, pady=10)
        frame.pack(fill="both", expand=True, padx=1, pady=1)

        hide_job = {"id": None}
        current = {"token": 0, "payload": None, "visible": False, "cursor": (100, 100)}

        def hide(_event=None):
            if hide_job["id"] is not None:
                try:
                    root.after_cancel(hide_job["id"])
                except Exception:
                    pass
                hide_job["id"] = None
            current["visible"] = False
            root.withdraw()

        frame.bind("<Button-1>", hide)

        def render(payload: dict, keep_pos: bool = False):
            for w in frame.winfo_children():
                w.destroy()
            current["token"] = int(payload.get("token") or 0)
            current["payload"] = dict(payload)

            lbl_t = tk.Label(frame, text=payload["title"], bg="#14171d", fg="#edf0f5",
                             font=("Segoe UI", 9, "bold"), anchor="w", justify="left", wraplength=360)
            lbl_t.pack(fill="x")
            lbl_t.bind("<Button-1>", hide)

            lbl_v = tk.Label(frame, text=payload["verdict"], bg="#14171d", fg=payload["verdict_color"],
                             font=("Segoe UI", 10, "bold"), anchor="w", justify="left", pady=2, wraplength=360)
            lbl_v.pack(fill="x")
            lbl_v.bind("<Button-1>", hide)

            price_line = payload.get("price_line")
            if price_line:
                lbl_p = tk.Label(frame, text=price_line, bg="#14171d", fg=payload.get("price_color", "#d9b468"),
                                 font=("Segoe UI", 8, "bold"), anchor="w", justify="left", pady=1, wraplength=360)
                lbl_p.pack(fill="x")
                lbl_p.bind("<Button-1>", hide)

            what = payload.get("what_it_is")
            if what:
                lbl_w = tk.Label(frame, text=what, bg="#14171d", fg="#cfd5e2",
                                 font=("Segoe UI", 8), anchor="w", justify="left", pady=1, wraplength=360)
                lbl_w.pack(fill="x")
                lbl_w.bind("<Button-1>", hide)

            where = payload.get("where_to_use")
            if where:
                lbl_u = tk.Label(frame, text=where, bg="#14171d", fg="#d9b468",
                                 font=("Segoe UI", 8, "bold"), anchor="w", justify="left", pady=2, wraplength=360)
                lbl_u.pack(fill="x")
                lbl_u.bind("<Button-1>", hide)

            for note in (payload.get("notes") or [])[:2]:
                lbl_n = tk.Label(frame, text=f"⚠ {note}", bg="#14171d", fg="#fbbf24",
                                 font=("Segoe UI", 8), anchor="w", justify="left", pady=1, wraplength=360)
                lbl_n.pack(fill="x")
                lbl_n.bind("<Button-1>", hide)

            rows = payload.get("rows") or []
            if rows:
                tbl = tk.Frame(frame, bg="#14171d", pady=2)
                tbl.pack(fill="x")
                for i, (stat, delta, col) in enumerate(rows[:10]):
                    s_lbl = tk.Label(tbl, text=stat, bg="#14171d", fg="#8b93a5",
                                     font=("Segoe UI", 8), anchor="w")
                    s_lbl.grid(row=i, column=0, sticky="w", padx=(0, 14))
                    d_lbl = tk.Label(tbl, text=delta, bg="#14171d", fg=col,
                                     font=("Segoe UI", 8, "bold"), anchor="e")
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
            x, y = compute_toast_pos(cx, cy, w, h, work)
            root.geometry(f"{w}x{h}{x:+d}{y:+d}")

            try:
                hwnd = root.winfo_id()
                parent_hwnd = _user32.GetParent(hwnd) or hwnd
                _make_no_activate(parent_hwnd)
                _user32.ShowWindow(parent_hwnd, SW_SHOWNOACTIVATE)
            except Exception:
                root.deiconify()
            root.attributes("-topmost", True)
            current["visible"] = True

            if hide_job["id"] is not None:
                root.after_cancel(hide_job["id"])
            hide_job["id"] = root.after(payload.get("duration_ms", 8000), hide)

        def poll():
            try:
                while True:
                    kind, payload = self._q.get_nowait()
                    if kind == "quit":
                        root.destroy()
                        return
                    if kind == "toast":
                        render(payload, keep_pos=False)
                    elif kind == "price":
                        if (
                            current["visible"]
                            and current["payload"] is not None
                            and int(payload.get("token") or 0) == current["token"]
                        ):
                            updated = dict(current["payload"])
                            updated["price_line"] = payload.get("price_line", "")
                            updated["price_color"] = payload.get("color", "#d9b468")
                            updated["duration_ms"] = 7000
                            render(updated, keep_pos=True)
            except queue.Empty:
                pass
            root.after(80, poll)

        root.after(80, poll)
        try:
            root.mainloop()
        except Exception:
            pass
