"""Tests for multimodal LLM client, streaming, retries, and prompt helpers."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from poe2advisor import (
    analysis,
    app_api,
    config,
    llm,
    pob,
    prompts,
    trade,
)
from tests.helpers import (
    _sample_analysis_no_tree,
)


class TestLlmPrompts(unittest.TestCase):
    def _mock_resp(self, body):
        r = mock.MagicMock()
        r.status_code = 200
        r.json.return_value = body
        return r

    def _mock_stream_resp(self, lines, status_code=200, headers=None, raise_after=None):
        r = mock.MagicMock()
        r.status_code = status_code
        r.headers = headers or {}
        r.__enter__ = mock.MagicMock(return_value=r)
        r.__exit__ = mock.MagicMock(return_value=False)

        def _gen():
            yield from lines
            if raise_after is not None:
                raise raise_after

        r.iter_lines.side_effect = lambda decode_unicode=True: _gen()
        return r

    def test_image_payload_formats(self):
        msgs = [{"role": "user", "content": "Read", "images": [("image/png", "QUJD")]}]

        with mock.patch("requests.post", return_value=self._mock_resp(
            {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}
        )) as p:
            llm.chat(config.Settings(provider="gemini", api_keys={"gemini": "k"}), "sys", msgs)
            parts = p.call_args.kwargs["json"]["contents"][0]["parts"]
            self.assertEqual(parts[1]["inline_data"]["data"], "QUJD")

        with mock.patch("requests.post", return_value=self._mock_resp(
            {"choices": [{"message": {"content": "ok"}}]}
        )) as p:
            llm.chat(config.Settings(provider="openai", api_keys={"openai": "k"}), "sys", msgs)
            content = p.call_args.kwargs["json"]["messages"][1]["content"]
            self.assertEqual(content[1]["type"], "image_url")

        with mock.patch("requests.post", return_value=self._mock_resp(
            {"content": [{"text": "ok"}]}
        )) as p:
            llm.chat(config.Settings(provider="anthropic", api_keys={"anthropic": "k"}), "sys", msgs)
            content = p.call_args.kwargs["json"]["messages"][0]["content"]
            self.assertEqual(content[0]["type"], "image")

        with mock.patch("requests.post", return_value=self._mock_resp(
            {"message": {"content": "ok"}}
        )) as p:
            llm.chat(config.Settings(provider="ollama"), "sys", msgs)
            msg = p.call_args.kwargs["json"]["messages"][1]
            self.assertEqual(msg["images"], ["QUJD"])

    def test_prompts_and_trade(self):
        a = _sample_analysis_no_tree()
        ctx = prompts.build_context(a, 20, "exalted", "Standard")
        self.assertIn("Rolling Slam", ctx)
        md, spec = prompts.extract_trade_json('Advice\n```json\n{"trade":[{"slot":"Helmet","stats":[{"text":"+# total maximum Life","min":60}]}]}\n```')
        self.assertNotIn("```json", md)
        self.assertEqual(len(spec), 1)
        searches = trade.rule_searches(a, count=3)
        q = trade.build_query(searches[0], level=42, budget=15, currency="exalted")
        self.assertEqual(q["query"]["filters"]["trade_filters"]["filters"]["price"]["max"], 15)

    def test_extract_structured_json_goals_and_trade(self):
        raw = """## 1. Advice
Upgrade boots.
```json
{"goals":[{"priority":1,"category":"gear","title":"New boots","slot":"Boots"}],"trade":[{"slot":"Boots","stats":[{"text":"+# total maximum Life","min":50}]}]}
```"""
        md, tr_spec, g_spec = prompts.extract_structured_json(raw)
        self.assertNotIn("```json", md)
        self.assertEqual(len(tr_spec), 1)
        self.assertEqual(len(g_spec), 1)
        self.assertEqual(g_spec[0]["slot"], "Boots")
        # Backwards-compatible wrapper
        md2, tr2 = prompts.extract_trade_json(raw)
        self.assertEqual(md2, md)
        self.assertEqual(tr2, tr_spec)

    def test_llm_retry_on_503_and_no_retry_on_401(self):
        r503 = mock.MagicMock()
        r503.status_code = 503
        r503.headers = {}
        r503.json.return_value = {"error": {"message": "overloaded"}}
        r200 = mock.MagicMock()
        r200.status_code = 200
        r200.json.return_value = {"candidates": [{"content": {"parts": [{"text": "recovered"}]}}]}
        r401 = mock.MagicMock()
        r401.status_code = 401
        r401.headers = {}
        r401.json.return_value = {"error": {"message": "invalid key"}}

        s = config.Settings(provider="gemini", api_keys={"gemini": "k"})
        retries_seen = []
        with mock.patch("requests.post", side_effect=[r503, r200]) as mp, \
             mock.patch("time.sleep"):
            out = llm.chat(s, "sys", [{"role": "user", "content": "hi"}], retries=2,
                           on_retry=lambda cur, tot, err: retries_seen.append((cur, tot)))
            self.assertEqual(out, "recovered")
            self.assertEqual(mp.call_count, 2)
            self.assertEqual(retries_seen, [(2, 3)])

        with mock.patch("requests.post", return_value=r401) as mp, \
             mock.patch("time.sleep"):
            with self.assertRaises(llm.LLMError):
                llm.chat(s, "sys", [{"role": "user", "content": "hi"}], retries=2)
            self.assertEqual(mp.call_count, 1)

    def test_llm_streaming_all_providers_and_retry_rules(self):
        import json as _json

        import requests as _req

        msgs = [{"role": "user", "content": "hi"}]

        # Gemini SSE
        g_lines = [
            "data: " + _json.dumps({"candidates": [{"content": {"parts": [{"text": "Hel"}]}}]}),
            "data: " + _json.dumps({"candidates": [{"content": {"parts": [{"text": "lo"}]}}]}),
            "data: [DONE]",
        ]
        seen = []
        with mock.patch("requests.post", return_value=self._mock_stream_resp(g_lines)) as mp:
            out = llm.chat(
                config.Settings(provider="gemini", api_keys={"gemini": "k"}),
                "sys", msgs, on_chunk=lambda d, f: seen.append((d, f)),
            )
            self.assertEqual(out, "Hello")
            self.assertEqual(seen, [("Hel", "Hel"), ("lo", "Hello")])
            self.assertIn("streamGenerateContent?alt=sse", mp.call_args.args[0])
            self.assertTrue(mp.call_args.kwargs["stream"])

        # OpenAI SSE
        o_lines = [
            "data: " + _json.dumps({"choices": [{"delta": {"content": "One "}}]}),
            "data: " + _json.dumps({"choices": [{"delta": {"content": "Two"}}]}),
            "data: [DONE]",
        ]
        seen = []
        with mock.patch("requests.post", return_value=self._mock_stream_resp(o_lines)) as mp:
            out = llm.chat(
                config.Settings(provider="openai", api_keys={"openai": "k"}),
                "sys", msgs, on_chunk=lambda d, f: seen.append(d),
            )
            self.assertEqual(out, "One Two")
            self.assertEqual(seen, ["One ", "Two"])
            self.assertTrue(mp.call_args.kwargs["json"]["stream"])

        # Anthropic SSE
        a_lines = [
            "event: content_block_delta",
            "data: " + _json.dumps({"type": "content_block_delta", "delta": {"type": "text_delta", "text": "A"}}),
            "data: " + _json.dumps({"type": "content_block_delta", "delta": {"type": "text_delta", "text": "B"}}),
            "data: " + _json.dumps({"type": "message_stop"}),
        ]
        seen = []
        with mock.patch("requests.post", return_value=self._mock_stream_resp(a_lines)) as mp:
            out = llm.chat(
                config.Settings(provider="anthropic", api_keys={"anthropic": "k"}),
                "sys", msgs, on_chunk=lambda d, f: seen.append(d),
            )
            self.assertEqual(out, "AB")
            self.assertEqual(seen, ["A", "B"])
            self.assertTrue(mp.call_args.kwargs["json"]["stream"])

        # Ollama NDJSON
        ol_lines = [
            _json.dumps({"message": {"content": "Lo"}, "done": False}),
            _json.dumps({"message": {"content": "cal"}, "done": True}),
        ]
        seen = []
        with mock.patch("requests.post", return_value=self._mock_stream_resp(ol_lines)) as mp:
            out = llm.chat(
                config.Settings(provider="ollama"),
                "sys", msgs, on_chunk=lambda d, f: seen.append(d),
            )
            self.assertEqual(out, "Local")
            self.assertEqual(seen, ["Lo", "cal"])
            self.assertTrue(mp.call_args.kwargs["json"]["stream"])

        # Retry allowed BEFORE first chunk is emitted
        r503 = self._mock_stream_resp([], status_code=503)
        r503.json.return_value = {"error": {"message": "busy"}}
        retries = []
        with mock.patch("requests.post", side_effect=[r503, self._mock_stream_resp(g_lines)]) as mp, \
             mock.patch("time.sleep"):
            out = llm.chat(
                config.Settings(provider="gemini", api_keys={"gemini": "k"}),
                "sys", msgs, retries=2,
                on_retry=lambda cur, tot, err: retries.append((cur, tot)),
                on_chunk=lambda d, f: None,
            )
            self.assertEqual(out, "Hello")
            self.assertEqual(mp.call_count, 2)
            self.assertEqual(retries, [(2, 3)])

        # NO retry AFTER partial chunk was emitted
        partial = self._mock_stream_resp(
            ["data: " + _json.dumps({"candidates": [{"content": {"parts": [{"text": "part"}]}}]})],
            raise_after=_req.ConnectionError("drop"),
        )
        seen = []
        with mock.patch("requests.post", return_value=partial) as mp, \
             mock.patch("time.sleep"):
            with self.assertRaises(llm.LLMError):
                llm.chat(
                    config.Settings(provider="gemini", api_keys={"gemini": "k"}),
                    "sys", msgs, retries=2,
                    on_chunk=lambda d, f: seen.append(d),
                )
            self.assertEqual(seen, ["part"])
            self.assertEqual(mp.call_count, 1)

        # Empty stream raises retryable LLMError
        with mock.patch("requests.post", return_value=self._mock_stream_resp(["data: [DONE]"])) as mp, \
             mock.patch("time.sleep"):
            with self.assertRaises(llm.LLMError) as ctx:
                llm.chat(
                    config.Settings(provider="gemini", api_keys={"gemini": "k"}),
                    "sys", msgs, retries=0,
                    on_chunk=lambda d, f: None,
                )
            self.assertTrue(ctx.exception.retryable)
            self.assertIn("Empty streamed response", str(ctx.exception))

    def test_llm_streaming_and_http_utf8_without_charset_header(self):
        import io
        import json as _json

        import requests as _req
        from requests.structures import CaseInsensitiveDict

        sample = "Привіт! Підніми Life до 1,800–2,000 💪"
        part1 = "Привіт! Підніми Life до "
        part2 = "1,800–2,000 💪"
        msgs = [{"role": "user", "content": "дай пораду"}]

        def _make_response(content_type: str, raw_bytes: bytes, status_code: int = 200, streamed: bool = True):
            r = _req.Response()
            r.status_code = status_code
            r.headers = CaseInsensitiveDict({"Content-Type": content_type})
            r.encoding = _req.utils.get_encoding_from_headers(r.headers)
            if streamed:
                r.raw = io.BytesIO(raw_bytes)
            else:
                r._content = raw_bytes
            return r

        # 1. Gemini SSE without charset (requests defaults text/* to ISO-8859-1)
        g_body = (
            "data: " + _json.dumps({"candidates": [{"content": {"parts": [{"text": part1}]}}]}, ensure_ascii=False) + "\n\n"
            "data: " + _json.dumps({"candidates": [{"content": {"parts": [{"text": part2}]}}]}, ensure_ascii=False) + "\n\n"
            "data: [DONE]\n\n"
        ).encode("utf-8")
        r_gem = _make_response("text/event-stream", g_body)
        self.assertEqual(r_gem.encoding, "ISO-8859-1")
        chunks = []
        with mock.patch("requests.post", return_value=r_gem):
            out = llm.chat(
                config.Settings(provider="gemini", api_keys={"gemini": "k"}),
                "sys", msgs, on_chunk=lambda d, _f: chunks.append(d),
            )
        self.assertEqual(out, sample)
        self.assertEqual(chunks, [part1, part2])
        self.assertNotIn("â\x80\x93", out)
        self.assertNotIn("Ð", out)

        # 2. OpenAI SSE without charset
        o_body = (
            "data: " + _json.dumps({"choices": [{"delta": {"content": sample}}]}, ensure_ascii=False) + "\n\n"
            "data: [DONE]\n\n"
        ).encode("utf-8")
        r_oa = _make_response("text/event-stream", o_body)
        self.assertEqual(r_oa.encoding, "ISO-8859-1")
        with mock.patch("requests.post", return_value=r_oa):
            out_oa = llm.chat(
                config.Settings(provider="openai", api_keys={"openai": "k"}),
                "sys", msgs, on_chunk=lambda _d, _f: None,
            )
        self.assertEqual(out_oa, sample)

        # 3. Ollama NDJSON with text/plain without charset (with optional UTF-8 BOM)
        ol_body = ("\ufeff" + _json.dumps({"message": {"content": sample}, "done": True}, ensure_ascii=False) + "\n").encode("utf-8")
        r_ol = _make_response("text/plain", ol_body)
        self.assertEqual(r_ol.encoding, "ISO-8859-1")
        with mock.patch("requests.post", return_value=r_ol):
            out_ol = llm.chat(
                config.Settings(provider="ollama"),
                "sys", msgs, on_chunk=lambda _d, _f: None,
            )
        self.assertEqual(out_ol, sample)

        # 4. Non-streaming _chat_once with text/plain UTF-8 JSON body without charset
        ns_body = _json.dumps({"candidates": [{"content": {"parts": [{"text": sample}]}}]}, ensure_ascii=False).encode("utf-8")
        r_ns = _make_response("text/plain", ns_body, streamed=False)
        self.assertEqual(r_ns.encoding, "ISO-8859-1")
        with mock.patch("requests.post", return_value=r_ns):
            out_ns = llm.chat(config.Settings(provider="gemini", api_keys={"gemini": "k"}), "sys", msgs)
        self.assertEqual(out_ns, sample)

        # 5. HTTP 500 error body with text/plain Ukrainian text without charset
        err_msg = "Помилка сервера: діапазон 1,800–2,000"
        r_err = _make_response("text/plain", err_msg.encode("utf-8"), status_code=500, streamed=False)
        self.assertEqual(r_err.encoding, "ISO-8859-1")
        with mock.patch("requests.post", return_value=r_err):
            with self.assertRaises(llm.LLMError) as ctx:
                llm.chat(config.Settings(provider="gemini", api_keys={"gemini": "k"}), "sys", msgs, retries=0)
        self.assertIn(err_msg, str(ctx.exception))
        self.assertNotIn("Ð", str(ctx.exception))

    def test_default_models_migration_and_anthropic_thinking_filter(self):
        import json as _json

        self.assertEqual(config.DEFAULT_MODELS["gemini"], "gemini-3.5-flash-lite")
        self.assertEqual(config.DEFAULT_MODELS["openai"], "gpt-6-luna")
        self.assertEqual(config.DEFAULT_MODELS["anthropic"], "claude-sonnet-5-6")
        self.assertEqual(config.DEFAULT_MODELS["ollama"], "llama3.1")

        with tempfile.TemporaryDirectory() as td:
            cfg_p = Path(td) / "config.json"
            cfg_p.write_text(
                _json.dumps({"models": {"anthropic": "claude-sonnet-4-5"}}),
                encoding="utf-8",
            )
            with mock.patch.object(config, "_path", return_value=cfg_p):
                loaded = config.load()
            self.assertEqual(loaded.models["anthropic"], "claude-sonnet-5-6")

        resp = mock.MagicMock(status_code=200)
        resp.json.return_value = {
            "content": [
                {"type": "thinking", "thinking": "internal scratchpad"},
                {"type": "text", "text": "Final "},
                {"type": "text", "text": "answer"},
            ]
        }
        s = config.Settings(provider="anthropic", api_keys={"anthropic": "k"})
        with mock.patch("requests.post", return_value=resp) as mp:
            out = llm.chat(s, "sys", [{"role": "user", "content": "hi"}])
        self.assertEqual(out, "Final answer")
        self.assertEqual(mp.call_args.kwargs["json"]["max_tokens"], 12000)

    def test_fresh_ai_chat_delta_and_rollback(self):
        import time

        b1 = pob.Build(level=50, stats={"Life": 1200, "FireResist": 50, "ColdResist": 75, "LightningResist": 75})
        a1 = analysis.analyze(b1)
        snap1 = prompts.character_snapshot(a1)
        b2 = pob.Build(level=55, stats={"Life": 1500, "FireResist": 75, "ColdResist": 75, "LightningResist": 75})
        a2 = analysis.analyze(b2)
        snap2 = prompts.character_snapshot(a2)
        delta = prompts.character_delta(snap1, snap2)
        self.assertIn("50", delta)
        self.assertIn("55", delta)

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            with mock.patch.object(config, "_path", return_value=tdp / "c.json"), \
                 mock.patch.object(config, "manual_profile_path", return_value=tdp / "m.json"), \
                 mock.patch.object(config, "goals_path", return_value=tdp / "g.json"), \
                 mock.patch.object(config, "chat_path", return_value=tdp / "ch.json"):
                br = app_api.Bridge(config.Settings(language="en", provider="gemini", api_keys={"gemini": "k"}))
                br._set_active_build(b1, "manual")
                br._chat_history = [{"role": "assistant", "content": "Initial advice."}]
                br._chat_char_snap = snap1
                br._build = b2
                br._analysis = a2
                seen = {}
                events = []
                br._emit = lambda kind, data=None: events.append((kind, data))

                def _ok_chat(_s, _sys, msgs, **_kw):
                    seen["msgs"] = msgs
                    return "Looks good now!"

                with mock.patch.object(llm, "chat", side_effect=_ok_chat):
                    res = br.send_chat("Am I ready for maps?")
                    self.assertTrue(res["ok"])
                    for _ in range(40):
                        if any(k == "chat_done" for k, _ in events):
                            break
                        time.sleep(0.03)
                self.assertIn("Character update", seen["msgs"][-1]["content"])
                # UI chat display stays clean without internal delta header
                user_msg = [m for m in res["full_chat"] if m["role"] == "user"][-1]
                self.assertEqual(user_msg["content"], "Am I ready for maps?")
                self.assertEqual(br._chat_char_snap["level"], 55)

                # Rollback _chat_char_snap on error
                b3 = pob.Build(level=60, stats={"Life": 1800, "FireResist": 75, "ColdResist": 75, "LightningResist": 75})
                br._build = b3
                br._analysis = analysis.analyze(b3)
                events.clear()
                with mock.patch.object(llm, "chat", side_effect=RuntimeError("boom")):
                    br.send_chat("Next question")
                    for _ in range(40):
                        if any(k == "ai_error" for k, _ in events):
                            break
                        time.sleep(0.03)
                self.assertEqual(br._chat_char_snap["level"], 55)

    def test_stream_error_event_is_not_a_finished_answer(self):
        cases = {
            "gemini": [b'data: {"candidates":[{"content":{"parts":[{"text":"half"}]}}]}',
                       b'data: {"error":{"message":"overloaded"}}'],
            "openai": [b'data: {"choices":[{"delta":{"content":"half"}}]}',
                       b'data: {"error":{"message":"overloaded"}}'],
            "anthropic": [b'data: {"type":"content_block_delta","delta":{"type":"text_delta","text":"half"}}',
                          b'data: {"type":"error","error":{"message":"overloaded"}}'],
            "ollama": [b'{"message":{"content":"half"}}', b'{"error":"overloaded"}'],
        }
        for provider, lines in cases.items():
            resp = mock.MagicMock(status_code=200, headers={}, encoding="utf-8")
            resp.__enter__.return_value = resp
            resp.iter_lines.return_value = lines
            with self.subTest(provider), mock.patch("requests.post", return_value=resp):
                with self.assertRaisesRegex(llm.LLMError, "overloaded"):
                    llm.chat(config.Settings(provider=provider, api_keys={provider: "k"}), "s",
                             [{"role": "user", "content": "q"}], on_chunk=lambda *_: None)
