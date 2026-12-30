"""Profile lifecycle, persistence helpers, backup export/import, and goals API."""
from __future__ import annotations

import logging
from dataclasses import asdict
from pathlib import Path

from .. import analysis as analysis_mod
from .. import backup, i18n, manual
from .. import goals as goals_mod
from .. import profiles as profiles_mod

log = logging.getLogger(__name__)


def _pick_dialog_path(win, dialog_type: int, save_filename: str = "", file_types: tuple[str, ...] = ()) -> str:
    if win is None or not hasattr(win, "create_file_dialog"):
        return ""
    res = win.create_file_dialog(dialog_type, save_filename=save_filename, file_types=file_types)
    if not res:
        return ""
    if isinstance(res, str):
        return res
    return str(res[0]) if len(res) > 0 and res[0] else ""


class ProfilesServiceMixin:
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

    def _serialize_goals(self) -> list[dict]:
        return [asdict(g) for g in goals_mod.sort_goals(self._goals)]

    def _reload_profile_state(self, profile_id: str) -> dict:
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
        return {"ok": True, **self._reload_profile_state(profile_id)}

    def delete_profile(self, profile_id: str) -> dict:
        if len(self._profiles_index.get("profiles", [])) <= 1:
            return {"ok": False, "error": "Cannot delete the last profile"}
        with self._lock:
            if self._busy_ai:
                return {"ok": False, "error": i18n.t("ai_busy")}
        idx, _removed = profiles_mod.delete_profile(profile_id)
        self._profiles_index = idx
        if self._active_profile_id == profile_id:
            self._reload_profile_state(idx["active_id"])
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

    def export_profile_json(self, file_path: str = "") -> dict:
        target = str(file_path or "").strip()
        if not target:
            import webview

            cur_meta = next(
                (p for p in self._profiles_index.get("profiles", []) if p.get("id") == self._active_profile_id),
                {},
            )
            slug = backup._safe_slug(cur_meta.get("name") or self._active_profile_id)
            target = _pick_dialog_path(
                self._win,
                webview.FileDialog.SAVE,
                save_filename=f"poe2-profile-{slug}.json",
                file_types=("JSON files (*.json)",),
            )
            if not target:
                return {"ok": True, "cancelled": True}
        with self._lock:
            self._save_chat_locked()
        self._save_manual()
        self._save_goals()
        try:
            res = backup.export_profile_json(Path(target), self._active_profile_id, self._profiles_index)
            return {"ok": True, **res}
        except Exception as exc:
            log.warning("Failed to export profile JSON: %s", exc)
            return {"ok": False, "error": i18n.t("backup_write_err", err=str(exc))}

    def export_profiles_zip(self, file_path: str = "") -> dict:
        target = str(file_path or "").strip()
        if not target:
            import webview

            target = _pick_dialog_path(
                self._win,
                webview.FileDialog.SAVE,
                save_filename="poe2-advisor-backup.zip",
                file_types=("ZIP archives (*.zip)",),
            )
            if not target:
                return {"ok": True, "cancelled": True}
        with self._lock:
            self._save_chat_locked()
        self._save_manual()
        self._save_goals()
        try:
            res = backup.export_all_profiles_zip(Path(target), self._profiles_index, settings=self._s)
            return {"ok": True, **res}
        except Exception as exc:
            log.warning("Failed to export profiles ZIP backup: %s", exc)
            return {"ok": False, "error": i18n.t("backup_write_err", err=str(exc))}

    def import_profiles_file(self, file_path: str = "") -> dict:
        with self._lock:
            if self._busy_ai:
                return {"ok": False, "error": i18n.t("ai_busy")}
        target = str(file_path or "").strip()
        if not target:
            import webview

            target = _pick_dialog_path(
                self._win,
                webview.FileDialog.OPEN,
                file_types=("PoE2 Advisor Backups (*.json;*.zip)", "JSON files (*.json)", "ZIP archives (*.zip)"),
            )
            if not target:
                return {"ok": True, "cancelled": True}
        with self._lock:
            self._save_chat_locked()
        self._save_manual()
        self._save_goals()
        try:
            res = backup.import_backup_file(Path(target))
        except Exception as exc:
            log.warning("Failed to import backup %s: %s", target, exc)
            return {"ok": False, "error": str(exc) or i18n.t("backup_invalid")}
        self._profiles_index = profiles_mod.load_index()
        state_payload = self._reload_profile_state(res["active_id"])
        return {"ok": True, "count": res["count"], "imported_ids": res["imported_ids"], **state_payload}

    def get_goals(self) -> dict:
        return {"ok": True, "goals": self._serialize_goals()}

    def toggle_goal(self, goal_id: str) -> dict:
        for g in self._goals:
            if g.id == goal_id:
                g.done = not g.done
                self._save_goals()
                return {"ok": True, "goals": self._serialize_goals()}
        return {"ok": False, "error": "Goal not found"}

    def add_goal(
        self,
        title: str,
        category: str = "other",
        priority: int = 2,
        details: str = "",
        slot: str = "",
    ) -> dict:
        if not (title or "").strip():
            return {"ok": False, "error": "Empty title"}
        g = goals_mod.new_goal(title=title, category=category, priority=priority, details=details, slot=slot, source="user")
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
