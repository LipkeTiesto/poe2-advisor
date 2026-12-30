"""AI analysis, streaming chat, retry, cancel, and item comparison AI service."""
from __future__ import annotations

import logging
import threading
import time

from .. import analysis as analysis_mod
from .. import config, i18n, llm, manual, prompts, trade
from .. import goals as goals_mod
from .. import tree as tree_mod

log = logging.getLogger(__name__)


class AIServiceMixin:
    def list_models(self, provider: str, key: str, ollama_url: str = "") -> dict:
        try:
            eff_key = key.strip() or self._s.api_keys.get(provider, "")
            models = llm.list_models(provider, eff_key, ollama_url.strip())
            return {"ok": True, "models": models}
        except Exception as e:
            log.warning("list_models failed for %s: %s", provider, e)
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
            log.warning("test_llm failed for %s: %s", provider, e)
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
                msg = (
                    "Спершу додай персонажа (Ctrl+C, OAuth або PoB2)."
                    if self._s.language == "uk"
                    else "Import a character first (Ctrl+C, OAuth, or PoB2)."
                )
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
                    log.warning("AI analysis failed: %s", e)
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
                ctx = prompts.build_context(
                    self._analysis,
                    self._s.budget_amount,
                    self._s.budget_currency,
                    self._s.league,
                )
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
                log.warning("AI chat turn failed: %s", e)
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
                log.warning("Compare AI request failed: %s", e)
                with self._lock:
                    if gen != self._cmp_ai_gen or cancel_ev.is_set():
                        return
                    self._cmp_ai_cancel = None
                self._emit("compare_ai_error", {"error": str(e)})

        threading.Thread(target=worker, daemon=True).start()
        return {"ok": True, "started": True}
