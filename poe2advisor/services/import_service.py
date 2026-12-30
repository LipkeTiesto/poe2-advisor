"""Character import service: manual capture, screenshots, PoB2, and GGG OAuth."""
from __future__ import annotations

import base64
import io
import logging
import threading

from .. import analysis as analysis_mod
from .. import clipboard, config, i18n, manual, oauth, pob
from .. import profiles as profiles_mod
from .. import tree as tree_mod

log = logging.getLogger(__name__)


class ImportServiceMixin:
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
            log.warning("Screenshot extraction failed: %s", e)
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
            except Exception as exc:
                log.debug("Screenshot Pillow resize skipped: %s", exc)
            return self._run_screenshot_extraction(mime, b64)
        except Exception as e:
            log.warning("import_screenshot_data_url failed: %s", e)
            return {"ok": False, "error": str(e)}

    def import_pob(self, code: str) -> dict:
        code = (code or "").strip()
        if not code:
            return {"ok": False, "error": i18n.t("err_no_code")}
        try:
            b = pob.load(code)
            self._s.last_pob_code = code
            a_dict = self._set_active_build(b, "pob", reset_chat=True, pob_code=code)
            return {
                "ok": True,
                "analysis": a_dict,
                "pob_code": code,
                "profiles": self._serialize_profiles(),
                "chat": [],
                "ai_passives": [],
                "trade": [],
            }
        except Exception as e:
            log.warning("import_pob failed: %s", e)
            return {"ok": False, "error": str(e)}

    def oauth_login(self) -> dict:
        def worker():
            try:
                oauth.authorize(self._s)
                chars = oauth.list_characters(self._s)
                self._emit("oauth_done", {"ok": True, "characters": chars})
            except Exception as e:
                log.warning("oauth_login failed: %s", e)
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
            log.warning("oauth_list_characters failed: %s", e)
            return {"ok": False, "error": str(e)}

    def oauth_import_character(self, name: str) -> dict:
        try:
            b = oauth.fetch_character(self._s, name)
            self._s.oauth_last_character = name
            a_dict = self._set_active_build(b, "oauth", reset_chat=True)
            return {
                "ok": True,
                "analysis": a_dict,
                "profiles": self._serialize_profiles(),
                "chat": [],
                "ai_passives": [],
                "trade": [],
            }
        except Exception as e:
            log.warning("oauth_import_character failed: %s", e)
            return {"ok": False, "error": str(e)}
