"""Trade searches, Price Check, clipboard comparison, loot history, and one-click equip service."""
from __future__ import annotations

import logging
import threading

from .. import clipboard, i18n, manual, trade
from ..compare import Comparison, compare, res_after
from ..items import STAT_LABELS, parse_game_item
from . import VERDICT_COLOR

log = logging.getLogger(__name__)


class TradeServiceMixin:
    def _load_leagues_bg(self) -> None:
        names = trade.leagues()
        if names:
            self._leagues = names
            if not self._s.league or self._s.league not in names:
                pref = next((n for n in names if not n.startswith(("HC", "Hardcore", "SSF", "Standard"))), names[0])
                self._s.league = pref
            self._emit("leagues", {"leagues": names, "selected": self._s.league})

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
            rows = [
                (r["label"], f"{r['delta']:+g}", "#5b9a62" if r["delta"] > 0 else "#e06a6c" if r["delta"] < 0 else "#aaaaaa")
                for r in sc["diff"]
            ]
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
