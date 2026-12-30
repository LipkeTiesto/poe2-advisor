"""pywebview JS bridge connecting the dark WebView2 UI to Python backend services."""
from __future__ import annotations

import json
import logging
import os
import threading
import webbrowser
from collections import deque

from . import __version__, client_log, clipboard, config, i18n, llm, manual, msix, oauth, pob, trade, updater
from . import analysis as analysis_mod
from . import goals as goals_mod
from . import hotkeys as hotkeys_mod
from . import profiles as profiles_mod
from . import tray as tray_mod
from . import tree as tree_mod
from .items import GEAR_SLOTS, STAT_LABELS, empty_sockets, extract_stats
from .services import VERDICT_COLOR
from .services.ai_service import AIServiceMixin
from .services.desktop_service import DesktopServiceMixin
from .services.import_service import ImportServiceMixin
from .services.profiles_service import ProfilesServiceMixin
from .services.trade_service import TradeServiceMixin
from .services.tree_service import TreeServiceMixin
from .services.updater_service import UpdaterServiceMixin

log = logging.getLogger(__name__)

__all__ = [
    "VERDICT_COLOR",
    "Bridge",
    "clipboard",
    "config",
    "llm",
    "manual",
    "oauth",
    "os",
    "pob",
    "trade",
    "tray_mod",
    "tree_mod",
    "updater",
    "webbrowser",
]


class Bridge(
    DesktopServiceMixin,
    ProfilesServiceMixin,
    ImportServiceMixin,
    AIServiceMixin,
    TradeServiceMixin,
    TreeServiceMixin,
    UpdaterServiceMixin,
):
    """Exposed to JavaScript via pywebview js_api.

    All internal attributes and helper methods MUST start with '_' so pywebview ignores them.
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
        self._last_compare = None
        self._compare_seq: int = 0
        # Session-only Ctrl+C history (newest first: {"id", "item", "price"}).
        self._history: deque[dict] = deque(maxlen=30)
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

        # Restore persisted PoB2/OAuth snapshot or manual character on startup.
        self._load_active_build()

    def _emit(self, event_type: str, payload=None) -> None:
        if not self._win:
            return
        msg = json.dumps({"type": event_type, "data": payload}, ensure_ascii=True)
        try:
            self._win.evaluate_js(f"window.onAppEvent && window.onAppEvent({msg});")
        except Exception as exc:
            log.debug("Failed to emit JS event %r: %s", event_type, exc)

    # ------------------------------------------------------------ core serializers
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
            "logs_dir": str(config.logs_dir()),
            "is_store_package": msix.is_packaged(),
            "providers": [{"id": p, "name": llm.PROVIDER_NAMES[p]} for p in llm.PROVIDERS],
            "default_models": dict(config.DEFAULT_MODELS),
            "has_api_key": bool(self._s.provider == "ollama" or self._s.api_key),
        }

    # ------------------------------------------------------------ JS API entry points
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
            if not msix.is_packaged():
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
            except Exception as exc:
                log.debug("Failed to hide toast after saving settings: %s", exc)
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
