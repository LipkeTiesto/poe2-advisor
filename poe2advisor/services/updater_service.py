"""GitHub release check, verified download, and in-app updater service."""
from __future__ import annotations

import logging
import os
import threading
import time
import webbrowser

from .. import __version__, msix, updater

log = logging.getLogger(__name__)


class UpdaterServiceMixin:
    def _check_updates_bg(self) -> None:
        if msix.is_packaged():
            return
        info = updater.check_latest_release()
        if info and info.get("available"):
            self._update_info = info
            self._emit("update_available", info)

    def check_updates(self) -> dict:
        if msix.is_packaged():
            info = {"managed_by_store": True, "available": False, "current": __version__}
            self._update_info = info
            return {"ok": True, "managed_by_store": True, "update_info": info}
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
        except Exception as exc:
            log.debug("Failed to stop background tasks before update: %s", exc)
        if self._on_exit_hook is not None:
            try:
                self._on_exit_hook()
            except Exception as exc:
                log.debug("Update exit hook failed: %s", exc)
        if self._win:
            try:
                self._win.destroy()
            except Exception as exc:
                log.debug("win.destroy() failed before update: %s", exc)

    def install_update(self) -> dict:
        if msix.is_packaged():
            msg = (
                "Оновлення керуються автоматично через Microsoft Store."
                if self._s.language == "uk"
                else "Updates are managed automatically through Microsoft Store."
            )
            return {"ok": False, "managed_by_store": True, "error": msg}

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
                log.warning("Update download/launch failed: %s", e)
                with self._lock:
                    self._updating = False
                self._emit("update_error", {"error": str(e)})

        threading.Thread(target=worker, daemon=True).start()
        return {"ok": True, "started": True, "latest": info.get("latest")}
