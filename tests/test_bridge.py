"""Tests for Bridge lifecycle, concurrency, capture, compare AI, and reliability flows."""
from __future__ import annotations

import base64
import tempfile
import threading
import unittest
import zlib
from pathlib import Path
from unittest import mock

from poe2advisor import (
    analysis,
    app_api,
    config,
    i18n,
    llm,
    manual,
    trade,
)
from tests.helpers import (
    HELM_TEXT,
    SAMPLE_XML,
    THIEFS_TORMENT_TEXT,
    _encode_pob,
    _sample_analysis_no_tree,
)


class TestBridge(unittest.TestCase):
    def test_bridge_lifecycle_and_actions(self):
        i18n.set_lang("uk")
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "manual.json"
            cfg_p = Path(td) / "config.json"
            with mock.patch.object(config, "manual_profile_path", return_value=p), \
                 mock.patch.object(config, "_path", return_value=cfg_p):
                br = app_api.Bridge(config.Settings(language="uk"))
                st = br.get_init_state()
                self.assertIn("settings", st)
                self.assertIn("oauth_email_template", st)
                self.assertTrue(br.set_capture_mode(True)["capture_mode"])

                res = br.paste_manual_item(HELM_TEXT)
                self.assertTrue(res["ok"])
                self.assertEqual(res["slot"], "Helmet")

                cmp_res = br.compare_text(HELM_TEXT)
                self.assertTrue(cmp_res["ok"])
                self.assertEqual(cmp_res["comparison"]["slot"], "Helmet")

                pob_res = br.import_pob(_encode_pob(SAMPLE_XML))
                self.assertTrue(pob_res["ok"])
                self.assertEqual(pob_res["analysis"]["source"], "pob")

    def test_bridge_party_safe_level_up_goals_and_chat_rollback(self):
        import time

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            with mock.patch.object(config, "manual_profile_path", return_value=tdp / "m.json"), \
                 mock.patch.object(config, "goals_path", return_value=tdp / "g.json"), \
                 mock.patch.object(config, "_path", return_value=tdp / "c.json"):
                s = config.Settings(language="uk", provider="gemini", api_keys={"gemini": "fake"})
                br = app_api.Bridge(s)
                br.apply_client_character("IronVanguard", "Master at Arms", 48)

                # Party member level-up MUST be ignored
                br._on_client_level_up("PartyRanger", "Amazon", 49)
                self.assertEqual(br._manual.level, 48)

                # Own character level-up MUST update level
                br._on_client_level_up("IronVanguard", "Master at Arms", 49)
                self.assertEqual(br._manual.level, 49)

                # Goals CRUD
                res = br.add_goal("Test goal", "gear", 1)
                self.assertTrue(res["ok"])
                gid = res["goals"][0]["id"]
                t_res = br.toggle_goal(gid)
                self.assertTrue(t_res["goals"][0]["done"])
                d_res = br.delete_goal(gid)
                self.assertEqual(len(d_res["goals"]), 0)

                # Failed chat rolls back history and stores retryable question
                events = []
                br._emit = lambda kind, data=None: events.append((kind, data))
                with mock.patch.object(llm, "chat", side_effect=llm.LLMError("HTTP 503: busy", 503, True)):
                    br.send_chat("Що краще качати?")
                    for _ in range(30):
                        if any(k == "ai_error" for k, _ in events):
                            break
                        time.sleep(0.05)
                err_ev = next((d for k, d in events if k == "ai_error"), None)
                self.assertIsNotNone(err_ev)
                self.assertEqual(err_ev["question"], "Що краще качати?")
                self.assertEqual(len(br._chat_history), 0)
                self.assertEqual(br._last_failed_ai["question"], "Що краще качати?")

    def test_bridge_concurrency_guard_goal_trade_clipboard_and_screenshot_resize(self):
        import io

        from PIL import Image

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            with mock.patch.object(config, "_path", return_value=tdp / "c.json"), \
                 mock.patch.object(config, "manual_profile_path", return_value=tdp / "m.json"), \
                 mock.patch.object(config, "goals_path", return_value=tdp / "g.json"):
                s = config.Settings(provider="gemini", api_keys={"gemini": "k"})
                br = app_api.Bridge(s)
                br._analysis = _sample_analysis_no_tree()
                br._build = br._analysis.build

                br._busy_ai = True
                self.assertFalse(br.send_chat("hi")["ok"])
                self.assertFalse(br.run_analysis()["ok"])
                br._busy_ai = False

                with mock.patch.object(trade, "run_search", side_effect=lambda ts, *a, **kw: ts):
                    res = br.open_goal_trade("Boots")
                    self.assertTrue(res["ok"])
                    self.assertTrue(any(r["slot"] == "Boots" for r in res["trade"]))

                self.assertIn("text", br.get_clipboard_text())

                # Oversized screenshot gets resized down to <= 1600px
                img = Image.new("RGB", (2000, 1000), color=(40, 80, 120))
                buf = io.BytesIO()
                img.save(buf, format="PNG")
                data_url = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
                captured = {}

                def fake_extract(_s, b64_arg, mime_arg):
                    raw = base64.b64decode(b64_arg)
                    out_im = Image.open(io.BytesIO(raw))
                    captured["size"] = out_im.size
                    captured["mime"] = mime_arg
                    return {"level": 51, "stats": {}, "skills": []}

                with mock.patch.object(manual, "extract_from_screenshot", side_effect=fake_extract):
                    sr = br.import_screenshot_data_url(data_url)
                    self.assertTrue(sr["ok"])
                    self.assertLessEqual(max(captured["size"]), 1600)
                    self.assertEqual(captured["mime"], "image/png")

    def test_auto_price_check_race_guard_and_toast_update(self):
        import threading
        import time

        gate_a = threading.Event()
        item_a_txt = "Item Class: Rings\nRarity: Rare\nRing Alpha\nRuby Ring\n--------\n+40 to maximum Life\n"
        item_b_txt = "Item Class: Rings\nRarity: Rare\nRing Beta\nSapphire Ring\n--------\n+50 to maximum Life\n"

        def _fake_pc(item, _league):
            if item.name == "Ring Alpha":
                gate_a.wait(timeout=3.0)
                return {"item_title": item.title, "total": 1, "price_text": "999 divine", "error": ""}
            return {"item_title": item.title, "total": 7, "price_text": "4–6 exalted", "error": ""}

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            with mock.patch.object(config, "_path", return_value=tdp / "c.json"), \
                 mock.patch.object(config, "manual_profile_path", return_value=tdp / "m.json"), \
                 mock.patch.object(config, "goals_path", return_value=tdp / "g.json"), \
                 mock.patch.object(config, "chat_path", return_value=tdp / "ch.json"):
                br = app_api.Bridge(config.Settings(watch_clipboard=True, show_popup=True, auto_price_check=True))
                events = []
                br._emit = lambda kind, data=None: events.append((kind, data))
                br._toast = mock.MagicMock()

                with mock.patch.object(trade, "price_check_item", side_effect=_fake_pc):
                    br._on_clipboard_change(item_a_txt)
                    seq_a = br._compare_seq
                    br._on_clipboard_change(item_b_txt)
                    seq_b = br._compare_seq
                    for _ in range(40):
                        if any(k == "price_check_done" for k, _ in events):
                            break
                        time.sleep(0.03)
                    # Now let slower item A finish; it MUST be discarded
                    gate_a.set()
                    time.sleep(0.15)

                pc_events = [d for k, d in events if k == "price_check_done"]
                self.assertEqual(len(pc_events), 1)
                self.assertEqual(pc_events[0]["compare_seq"], seq_b)
                self.assertEqual(pc_events[0]["price_text"], "4–6 exalted")
                self.assertGreater(seq_b, seq_a)
                br._toast.update_price.assert_called_once()
                self.assertEqual(br._toast.update_price.call_args.args[0], seq_b)
                self.assertIn("4–6 exalted", br._toast.update_price.call_args.args[1])

    def test_compare_streaming_cancel_ai_and_equip_last_compare(self):
        import threading
        import time

        # 1. llm.chat stops streaming immediately when cancel_event is set
        ev = threading.Event()
        stream_resp = mock.MagicMock(status_code=200, headers={})
        stream_resp.__enter__ = mock.MagicMock(return_value=stream_resp)
        stream_resp.__exit__ = mock.MagicMock(return_value=False)

        def _lines(**_kw):
            yield b'data: {"candidates":[{"content":{"parts":[{"text":"part1"}]}}]}\n'
            ev.set()
            yield b'data: {"candidates":[{"content":{"parts":[{"text":"part2"}]}}]}\n'

        stream_resp.iter_lines.side_effect = _lines
        chunks_seen = []
        with mock.patch("requests.post", return_value=stream_resp):
            with self.assertRaises(llm.LLMCancelled):
                llm.chat(
                    config.Settings(provider="gemini", api_keys={"gemini": "k"}),
                    "sys",
                    [{"role": "user", "content": "hi"}],
                    on_chunk=lambda d, _f: chunks_seen.append(d),
                    cancel_event=ev,
                )
        self.assertEqual(chunks_seen, ["part1"])

        # 2. Bridge cancel_ai rolls back pending chat turn, suppresses stale completion, and ask_ai_compare streams
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            with mock.patch.object(config, "_path", return_value=tdp / "c.json"), \
                 mock.patch.object(config, "manual_profile_path", return_value=tdp / "m.json"), \
                 mock.patch.object(config, "goals_path", return_value=tdp / "g.json"), \
                 mock.patch.object(config, "chat_path", return_value=tdp / "ch.json"):
                br = app_api.Bridge(config.Settings(language="uk", provider="gemini", api_keys={"gemini": "k"}))
                br.paste_manual_item(HELM_TEXT)
                events = []
                br._emit = lambda kind, data=None: events.append((kind, data))

                started = threading.Event()
                release = threading.Event()

                def _slow_chat(_s, _sys, _msgs, on_retry=None, on_chunk=None, cancel_event=None):
                    started.set()
                    release.wait(timeout=3.0)
                    if cancel_event and cancel_event.is_set():
                        raise llm.LLMCancelled("Cancelled")
                    return "Should never land"

                with mock.patch.object(llm, "chat", side_effect=_slow_chat):
                    res = br.send_chat("Питання для скасування")
                    self.assertTrue(res["ok"])
                    self.assertTrue(started.wait(timeout=2.0))
                    c_res = br.cancel_ai("main")
                    self.assertTrue(c_res["ok"])
                    self.assertFalse(br._busy_ai)
                    release.set()
                    time.sleep(0.1)

                self.assertTrue(any(k == "ai_cancelled" for k, _ in events))
                self.assertFalse(any(k == "chat_done" for k, _ in events))
                self.assertEqual(br._build_chat_view(), [])

                # Streaming ask_ai_compare
                events.clear()
                cmp_item_txt = (
                    "Item Class: Helmets\nRarity: Rare\nNew Great Helm\nIron Helmet\n"
                    "--------\nArmour: 240\n--------\n+90 to maximum Life\n+35% to Fire Resistance\n"
                )
                cmp_res = br.compare_text(cmp_item_txt)
                self.assertTrue(cmp_res["ok"])

                def _cmp_stream(_s, _sys, _msgs, on_retry=None, on_chunk=None, cancel_event=None):
                    if on_chunk:
                        on_chunk("Hel", "Hel")
                        time.sleep(0.08)
                        on_chunk("met!", "Helmet!")
                    return "Helmet!"

                with mock.patch.object(llm, "chat", side_effect=_cmp_stream):
                    ai_cmp = br.ask_ai_compare()
                    self.assertTrue(ai_cmp["ok"])
                    for _ in range(40):
                        if any(k == "compare_ai_done" for k, _ in events):
                            break
                        time.sleep(0.04)
                self.assertTrue(any(k == "compare_ai_chunk" for k, _ in events))
                self.assertTrue(any(k == "compare_ai_done" and d["markdown"] == "Helmet!" for k, d in events))

                # One-click equip_last_compare updates ManualCharacter directly without re-parsing to_text()
                eq = br.equip_last_compare()
                self.assertTrue(eq["ok"])
                self.assertEqual(eq["slot"], "Helmet")
                self.assertEqual(br._manual.items["Helmet"].name, "New Great Helm")
                helm_entry = next(s for s in eq["analysis"]["slots"] if s["slot"] == "Helmet")
                self.assertEqual(helm_entry["item"]["name"], "New Great Helm")

    def test_import_drops_previous_character_chat_route_and_running_ai(self):
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            with mock.patch.object(config, "_path", return_value=tdp / "c.json"), \
                 mock.patch.object(config, "manual_profile_path", return_value=tdp / "m.json"), \
                 mock.patch.object(config, "goals_path", return_value=tdp / "g.json"), \
                 mock.patch.object(analysis.tree_mod, "load", return_value=None):
                br = app_api.Bridge(config.Settings(provider="gemini", api_keys={"gemini": "k"}))
                br.paste_manual_item(HELM_TEXT)
                br._ai_passive_specs = [{"name": "Old"}]
                br._trade_rows = [trade.TradeSearch("Helmet", "armour.helmet", [])]
                started, release = threading.Event(), threading.Event()

                def _slow(*_a, **_k):
                    started.set()
                    release.wait(3)
                    return "answer about the old character"

                before = set(threading.enumerate())
                with mock.patch.object(llm, "chat", side_effect=_slow):
                    self.assertTrue(br.send_chat("q")["ok"])
                    self.assertTrue(started.wait(2))
                    # a second analysis is refused before it touches the current rows
                    self.assertFalse(br.run_analysis()["ok"])
                    self.assertEqual(len(br._trade_rows), 1)
                    res = br.import_pob(base64.urlsafe_b64encode(zlib.compress(SAMPLE_XML.encode())).decode())
                    release.set()
                    for th in set(threading.enumerate()) - before:
                        th.join(3)
                self.assertTrue(res["ok"], res)
                self.assertEqual((br._chat_history, br._ai_passive_specs, br._trade_rows), ([], [], []))
                self.assertFalse(br._busy_ai)

    def test_copied_items_history(self):
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            with mock.patch.object(config, "_path", return_value=tdp / "c.json"), \
                 mock.patch.object(config, "manual_profile_path", return_value=tdp / "m.json"), \
                 mock.patch.object(config, "goals_path", return_value=tdp / "g.json"):
                br = app_api.Bridge(config.Settings())
                first = br.compare_text(HELM_TEXT)["comparison"]["history"]
                self.assertEqual((len(first), first[0]["active"], first[0]["verdict"]), (1, True, "nobuild"))

                # A price that arrives after the next Ctrl+C still lands on its own item
                release = threading.Event()

                def _slow_price(*_a, **_k):
                    release.wait(3)
                    return {"price_text": "5 exalted", "total": 1, "error": ""}

                before = set(threading.enumerate())
                with mock.patch.object(trade, "price_check_item", side_effect=_slow_price):
                    br.price_check_last()
                    br._on_clipboard_change(THIEFS_TORMENT_TEXT)
                    release.set()
                    for th in set(threading.enumerate()) - before:
                        th.join(3)
                self.assertIsNone(br._last_price_check)
                hist = br._serialize_history()
                self.assertEqual([h["price"] for h in hist], ["", "5 exalted"])
                self.assertEqual([h["active"] for h in hist], [True, False])

                # Opening an old item keeps the order; copying it again moves it up with its price
                opened = br.open_history_item(hist[1]["id"])["comparison"]
                self.assertEqual(opened["new"]["name"], hist[1]["name"])
                self.assertEqual([h["active"] for h in opened["history"]], [False, True])
                again = br.compare_text(HELM_TEXT)["comparison"]["history"]
                self.assertEqual([h["price"] for h in again], ["5 exalted", ""])
                self.assertFalse(br.open_history_item(999)["ok"])

                # The verdict follows the gear worn now
                self.assertTrue(br.equip_last_compare()["ok"])
                self.assertNotEqual(br._serialize_history()[0]["verdict"], "nobuild")

                for i in range(40):
                    br.compare_text(HELM_TEXT.replace("68", str(100 + i)))
                self.assertEqual(len(br._serialize_history()), 30)
