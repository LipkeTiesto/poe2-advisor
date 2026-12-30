"""Tests for config, secret masking, atomic writes, profiles, goals, and chat persistence."""
from __future__ import annotations

import base64
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest import mock

from poe2advisor import (
    app_api,
    config,
    goals,
    items,
    llm,
    oauth,
    pob,
    profiles,
)
from tests.helpers import (
    HELM_TEXT,
    SAMPLE_XML,
    _sample_analysis_no_tree,
)


class TestStorageProfiles(unittest.TestCase):
    def test_goals_rules_ai_merge_and_persistence(self):
        a = _sample_analysis_no_tree()
        rule_goals = goals.from_rules(a, "uk")
        self.assertGreaterEqual(len(rule_goals), 2)
        self.assertEqual(rule_goals[0].priority, 1)

        user_g = goals.new_goal("Купити новий амулет", category="gear", priority=1, source="user")
        done_ai = goals.new_goal("Стара виконана ціль", category="skills", priority=2, source="ai")
        done_ai.done = True
        old_ai = goals.new_goal("Застаріла AI ціль", category="gear", priority=2, source="ai")

        ai_incoming = goals.from_ai_spec([
            {"priority": 1, "category": "gear", "title": "Знайти черевики 25% MS", "details": "+res", "slot": "Boots"},
            {"priority": 2, "category": "skills", "title": "Стара виконана ціль"},  # duplicate of done
        ])
        merged = goals.merge_generated([user_g, done_ai, old_ai], ai_incoming)
        titles = [g.title for g in merged]
        self.assertIn("Купити новий амулет", titles)
        self.assertIn("Стара виконана ціль", titles)
        self.assertIn("Знайти черевики 25% MS", titles)
        self.assertNotIn("Застаріла AI ціль", titles)
        self.assertEqual(titles.count("Стара виконана ціль"), 1)

        with tempfile.TemporaryDirectory() as td:
            gp = Path(td) / "goals.json"
            with mock.patch.object(config, "goals_path", return_value=gp):
                goals.save(merged)
                loaded = goals.load()
                self.assertEqual(len(loaded), len(merged))

    def test_secret_masking_save_preserve_clear_and_legacy_plaintext(self):
        import json
        import os

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            cfg_p = tdp / "config.json"
            cfg_p.write_text(json.dumps({"provider": "gemini", "api_keys": {"gemini": "AIzaSecret123456"}}), encoding="utf-8")
            with mock.patch.object(config, "_path", return_value=cfg_p), \
                 mock.patch.object(config, "manual_profile_path", return_value=tdp / "m.json"), \
                 mock.patch.object(config, "goals_path", return_value=tdp / "g.json"):
                loaded = config.load()
                self.assertEqual(loaded.api_keys["gemini"], "AIzaSecret123456")

                config.save(loaded)
                self.assertEqual(loaded.api_keys["gemini"], "AIzaSecret123456")
                if os.name != "nt":
                    self.assertEqual(cfg_p.stat().st_mode & 0o777, 0o600)

                br = app_api.Bridge(loaded)
                ser = br._serialize_settings()
                self.assertNotIn("api_keys", ser)
                self.assertTrue(ser["api_keys_configured"]["gemini"])
                self.assertNotIn("AIzaSecret123456", ser["api_keys_masked"]["gemini"])
                self.assertEqual(ser["version"], "0.8.1")

                # Blank string preserves existing key
                br.save_settings({"api_keys": {"gemini": ""}})
                self.assertEqual(br._s.api_keys["gemini"], "AIzaSecret123456")

                # Explicit None removes key
                br.save_settings({"api_keys": {"gemini": None}})
                self.assertNotIn("gemini", br._s.api_keys)

                # apply_client_character auto-resolves ascendancy and parent base class
                br.apply_client_character("Hero", "Titan", 50)
                self.assertEqual(br._manual.class_name, "Warrior")
                self.assertEqual(br._manual.ascendancy, "Titan")
                # Same character with older base-class line preserves matching ascendancy
                br.apply_client_character("Hero", "Warrior", 50)
                self.assertEqual(br._manual.class_name, "Warrior")
                self.assertEqual(br._manual.ascendancy, "Titan")
                # Different character with base class alone does not duplicate or leak ascendancy
                br.apply_client_character("BaseHero", "Warrior", 50)
                self.assertEqual(br._manual.class_name, "Warrior")
                self.assertEqual(br._manual.ascendancy, "")

    def test_profiles_isolation_and_non_active_level_up(self):
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            with mock.patch.object(config, "_path", return_value=tdp / "config.json"), \
                 mock.patch.object(config, "manual_profile_path", return_value=tdp / "manual.json"), \
                 mock.patch.object(config, "goals_path", return_value=tdp / "goals.json"), \
                 mock.patch.object(config, "chat_path", return_value=tdp / "chat.json"):
                br = app_api.Bridge(config.Settings(language="uk", watch_client_log=True))
                br.apply_client_character("IronVanguard", "Titan", 48)
                br.add_goal("Default goal", "gear", 1)
                default_id = br._active_profile_id
                with br._lock:
                    br._chat_history = [{"role": "user", "content": "Default Q"}, {"role": "assistant", "content": "Default A"}]
                    br._chat_started_direct = True
                    br._first_direct_q = "Default Q"
                    br._save_chat_locked()

                # Create second isolated profile
                cr = br.create_profile("RangerAlt")
                self.assertTrue(cr["ok"])
                alt_id = cr["active_profile_id"]
                self.assertNotEqual(alt_id, default_id)
                self.assertEqual(cr["goals"], [])
                self.assertEqual(cr["chat"], [])
                br.apply_client_character("RangerAlt", "Ranger", 30)
                br.add_goal("Alt goal", "skills", 2)

                # Switch back to default
                sw = br.switch_profile(default_id)
                self.assertTrue(sw["ok"])
                self.assertEqual(sw["manual"]["name"], "IronVanguard")
                self.assertEqual(sw["manual"]["level"], 48)
                self.assertEqual([g["title"] for g in sw["goals"]], ["Default goal"])
                self.assertEqual([m["content"] for m in sw["chat"]], ["Default Q", "Default A"])

                # Non-active saved profile level-up updates that profile without touching active
                events = []
                br._emit = lambda kind, data=None: events.append((kind, data))
                br._on_client_level_up("RangerAlt", "Ranger", 35)
                self.assertEqual(br._manual.level, 48)
                self.assertTrue(any(k == "profiles_update" for k, _ in events))
                alt_entry = next(p for p in br._serialize_profiles() if p["id"] == alt_id)
                self.assertEqual(alt_entry["level"], 35)

                # Unknown party member MUST be ignored
                events.clear()
                br._on_client_level_up("PartyStranger", "Witch", 99)
                self.assertEqual(br._manual.level, 48)
                self.assertEqual(events, [])

                # Switch to alt and verify updated level + isolated goal
                sw_alt = br.switch_profile(alt_id)
                self.assertEqual(sw_alt["manual"]["level"], 35)
                self.assertEqual([g["title"] for g in sw_alt["goals"]], ["Alt goal"])
                self.assertEqual(sw_alt["chat"], [])

                # Delete alt profile and verify fallback to default + last-profile guard
                dl = br.delete_profile(alt_id)
                self.assertTrue(dl["ok"])
                self.assertEqual(dl["active_profile_id"], default_id)
                self.assertFalse((tdp / "profiles" / alt_id).exists())
                self.assertFalse(br.delete_profile(default_id)["ok"])

    def test_chat_persistence_across_reload_and_clear(self):
        import time

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            with mock.patch.object(config, "_path", return_value=tdp / "config.json"), \
                 mock.patch.object(config, "manual_profile_path", return_value=tdp / "manual.json"), \
                 mock.patch.object(config, "goals_path", return_value=tdp / "goals.json"), \
                 mock.patch.object(config, "chat_path", return_value=tdp / "chat.json"):
                s = config.Settings(language="uk", provider="gemini", api_keys={"gemini": "k"})
                br = app_api.Bridge(s)
                events = []
                br._emit = lambda kind, data=None: events.append((kind, data))

                def _fake_stream(_s, _sys, _msgs, on_retry=None, on_chunk=None, **_kw):
                    if on_chunk:
                        on_chunk("При", "При")
                        time.sleep(0.08)
                        on_chunk("віт!", "Привіт!")
                    return "Привіт!"

                br.paste_manual_item(HELM_TEXT)
                with mock.patch.object(llm, "chat", side_effect=_fake_stream):
                    res = br.send_chat("Тест?")
                    self.assertTrue(res["ok"])
                    for _ in range(40):
                        if any(k == "chat_done" for k, _ in events):
                            break
                        time.sleep(0.05)

                self.assertTrue(any(k == "ai_chunk" for k, _ in events))
                done = next(d for k, d in events if k == "chat_done")
                self.assertEqual(done["full_chat"][-1]["content"], "Привіт!")

                # Reload a brand-new Bridge instance -> chat persists
                br2 = app_api.Bridge(s)
                chat2 = br2.get_init_state()["chat"]
                self.assertEqual(len(chat2), 2)
                self.assertEqual(chat2[0]["content"], "Тест?")
                self.assertEqual(chat2[1]["content"], "Привіт!")

                # Clear chat persists across reload
                self.assertEqual(br2.clear_chat()["full_chat"], [])
                br3 = app_api.Bridge(s)
                self.assertEqual(br3.get_init_state()["chat"], [])

    def test_atomic_write_text_and_failure_preserves_original(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "data.json"
            config.atomic_write_text(target, '{"ok": 1}', chmod_600=True)
            self.assertEqual(target.read_text(encoding="utf-8"), '{"ok": 1}')
            leftovers = [p for p in Path(td).iterdir() if p != target]
            self.assertEqual(leftovers, [])

            with mock.patch.object(config.os, "replace", side_effect=OSError("disk full")):
                with self.assertRaises(OSError):
                    config.atomic_write_text(target, '{"ok": 2}')
            self.assertEqual(target.read_text(encoding="utf-8"), '{"ok": 1}')
            leftovers = [p for p in Path(td).iterdir() if p != target]
            self.assertEqual(leftovers, [])

    def test_per_profile_pob_and_oauth_build_persistence(self):
        pob_code = base64.urlsafe_b64encode(zlib.compress(SAMPLE_XML.encode("utf-8"))).decode("ascii")
        oauth_build = pob.Build(
            name="OAuthWitch",
            level=65,
            class_name="Witch",
            ascendancy="Infernalist",
            stats={"Life": "1100", "FireResist": "75", "ColdResist": "75", "LightningResist": "75"},
            skills=[pob.SkillGroup(gems=[pob.Gem(name="Fireball", level=15, support=False)])],
            items={"Helmet": items.Item(rarity="Rare", name="Flame Crown", base="Twig Circlet", item_class="Helmets", explicits=["+70 to maximum Life"])},
            nodes=[10, 20],
        )
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            with mock.patch.object(config, "_path", return_value=tdp / "config.json"), \
                 mock.patch.object(config, "manual_profile_path", return_value=tdp / "manual.json"), \
                 mock.patch.object(config, "goals_path", return_value=tdp / "goals.json"), \
                 mock.patch.object(config, "chat_path", return_value=tdp / "chat.json"):
                s = config.Settings(language="uk")
                br = app_api.Bridge(s)
                default_id = br._active_profile_id
                imp = br.import_pob(pob_code)
                self.assertTrue(imp["ok"])
                self.assertEqual(imp["pob_code"], pob_code)
                self.assertEqual(br._source, "pob")

                cr = br.create_profile("WitchProfile")
                alt_id = cr["active_profile_id"]
                self.assertEqual(cr["pob_code"], "")
                with mock.patch.object(oauth, "fetch_character", return_value=oauth_build):
                    o_res = br.oauth_import_character("OAuthWitch")
                self.assertTrue(o_res["ok"])
                self.assertEqual(br._source, "oauth")

                # Switch back to default -> PoB2 build & code restored
                sw_def = br.switch_profile(default_id)
                self.assertEqual(sw_def["analysis"]["source"], "pob")
                self.assertEqual(sw_def["analysis"]["level"], 42)
                self.assertEqual(sw_def["pob_code"], pob_code)

                # Brand-new Bridge restores active PoB2 build snapshot cleanly
                br2 = app_api.Bridge(s)
                st2 = br2.get_init_state()
                self.assertEqual(st2["analysis"]["source"], "pob")
                self.assertEqual(st2["analysis"]["level"], 42)
                self.assertEqual(st2["pob_code"], pob_code)

                # Switching to alt profile restores OAuth build snapshot cleanly
                sw_alt = br2.switch_profile(alt_id)
                self.assertEqual(sw_alt["analysis"]["source"], "oauth")
                self.assertEqual(sw_alt["analysis"]["name"], "OAuthWitch")
                self.assertEqual(sw_alt["analysis"]["level"], 65)
                self.assertEqual(sw_alt["pob_code"], "")

                # Manual update removes build snapshot for that profile
                br2.apply_client_character("ManualHero", "Ranger", 12)
                self.assertFalse(profiles.build_snapshot_path(alt_id).exists())

    def test_damaged_config_is_kept_and_bad_fields_are_ignored(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "config.json"
            with mock.patch.object(config, "_path", return_value=p):
                p.write_text('{"language": "en", "api_keys": {"gemi', encoding="utf-8")
                self.assertEqual(config.load().language, "uk")
                self.assertIn("gemi", (Path(td) / "config.corrupt.json").read_text(encoding="utf-8"))
                p.write_text('{"language": "en", "budget_amount": 5, "models": null, "league": 7, "model": "x"}',
                             encoding="utf-8")
                s = config.load()
            self.assertEqual((s.language, s.budget_amount, s.league), ("en", 5, ""))
            self.assertEqual(s.models, config.DEFAULT_MODELS)

    def test_atomic_write_retries_when_file_is_briefly_locked(self):
        with tempfile.TemporaryDirectory() as td:
            target, real = Path(td) / "x.json", config.os.replace
            with mock.patch.object(config.os, "replace",
                                   side_effect=[PermissionError(), mock.DEFAULT], wraps=real) as m:
                config.atomic_write_text(target, "ok")
            self.assertEqual((m.call_count, target.read_text()), (2, "ok"))

    def test_long_chat_keeps_character_context(self):
        hist = [{"role": "user", "content": "CONTEXT"}]
        for i in range(60):
            hist += [{"role": "assistant", "content": f"a{i}"}, {"role": "user", "content": f"q{i}"}]
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "chat.json"
            profiles.save_chat(p, hist, False, "")
            got = profiles.load_chat(p)["history"]
        self.assertLessEqual(len(got), profiles.MAX_CHAT_MESSAGES)
        self.assertEqual(got[0]["content"], "CONTEXT")
        self.assertEqual((got[1]["role"], got[-1]["content"]), ("user", "q59"))
