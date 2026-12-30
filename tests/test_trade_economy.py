"""Tests for PoE2 Trade searches, Price Check, and economy caching."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from poe2advisor import (
    analysis,
    config,
    economy,
    items,
    pob,
    trade,
)
from tests.helpers import (
    HELM_TEXT,
    THIEFS_TORMENT_TEXT,
)


class TestTradeEconomy(unittest.TestCase):
    def test_price_check_unique_rare_and_error_fallback(self):
        import json as _json

        captured = {}

        def _fake_req_unique(method, url, data=None, **kw):
            resp = mock.MagicMock(status_code=200)
            if method == "POST":
                captured["unique_q"] = _json.loads(data)
                resp.json.return_value = {"id": "u123", "total": 42, "result": ["id1", "id2", "id3"]}
            else:
                resp.json.return_value = {"result": [
                    {"listing": {"price": {"amount": 2, "currency": "divine"}}},
                    {"listing": {"price": {"amount": 3, "currency": "divine"}}},
                    {"listing": {"price": {"amount": 100, "currency": "exalted"}}},
                ]}
            return resp

        unique_item = items.parse_game_item(THIEFS_TORMENT_TEXT)
        with mock.patch.object(economy, "lookup_item", return_value=None), \
             mock.patch.object(trade, "_request", side_effect=_fake_req_unique):
            res = trade.price_check_item(unique_item, "Standard")
        uq = captured["unique_q"]["query"]
        self.assertEqual(uq["name"], "Thief's Torment")
        self.assertEqual(uq["type"], "Emerald Ring")
        self.assertEqual(uq["filters"]["type_filters"]["filters"]["rarity"]["option"], "unique")
        self.assertEqual(res["total"], 42)
        self.assertEqual(res["min_price"], 2.0)
        self.assertEqual(res["median_price"], 2.5)
        self.assertEqual(res["price_text"], "2–2.5 divine")
        self.assertIn("u123", res["url"])

        def _fake_req_rare(method, url, data=None, **kw):
            resp = mock.MagicMock(status_code=200)
            if method == "POST":
                captured["rare_q"] = _json.loads(data)
                resp.json.return_value = {"id": "r456", "total": 5, "result": ["a"]}
            else:
                resp.json.return_value = {"result": [
                    {"listing": {"price": {"amount": 10, "currency": "exalted"}}},
                ]}
            return resp

        rare_item = items.parse_game_item(HELM_TEXT)
        with mock.patch.object(trade, "_request", side_effect=_fake_req_rare):
            res_r = trade.price_check_item(rare_item, "Dawn of the Hunt")
        rq = captured["rare_q"]["query"]
        self.assertEqual(rq["filters"]["type_filters"]["filters"]["category"]["option"], "armour.helmet")
        # HELM_TEXT has life=68 (->54), total_ele_res=74 (->59, skipping individual ele res), str=12 (->9)
        stat_block = rq["stats"][0]
        self.assertEqual(stat_block["type"], "count")
        self.assertEqual(stat_block["value"]["min"], 2)
        mins = {f["id"]: f["value"]["min"] for f in stat_block["filters"]}
        self.assertEqual(mins[trade.STAT_IDS["life"]], int(68 * 0.8))
        self.assertEqual(mins[trade.STAT_IDS["ele_res"]], int(74 * 0.8))
        self.assertEqual(mins[trade.STAT_IDS["str"]], max(1, int(12 * 0.8)))
        self.assertNotIn(trade.STAT_IDS["fire_res"], mins)
        self.assertEqual(res_r["price_text"], "10–10 exalted")

        # Error fallback returns URL & message without raising
        r_err = mock.MagicMock(status_code=429)
        r_err.json.return_value = {"error": {"message": "Rate limit exceeded"}}
        with mock.patch.object(trade, "_request", return_value=r_err):
            res_e = trade.price_check_item(rare_item, "Standard")
        self.assertEqual(res_e["error"], "Rate limit exceeded")
        self.assertEqual(res_e["price_text"], "Rate limit exceeded")
        self.assertIn("/trade2/search/poe2/Standard?q=", res_e["url"])

    def test_expanded_price_check_filters_and_spirit(self):
        import json as _json

        self.assertIn("spirit", trade.STAT_IDS)
        amulet_txt = (
            "Item Class: Amulets\nRarity: Rare\nSolar Collar\nSolar Amulet\n"
            "--------\nItem Level: 81\n--------\n"
            "+42 to Spirit\n"
            "18% increased Cast Speed\n"
            "25% increased Critical Hit Chance\n"
            "16% increased Rarity of Items found\n"
            "--------\nCorrupted\n"
        )
        am = items.parse_game_item(amulet_txt)
        cands = trade.build_price_check_candidates(am, floor=0.8)
        ids = {c["id"] for c in cands}
        self.assertIn(f"stat.{trade.STAT_IDS['spirit']}", ids)
        self.assertIn(f"stat.{trade.STAT_IDS['cast_speed']}", ids)
        self.assertIn(f"stat.{trade.STAT_IDS['rarity']}", ids)
        self.assertIn("type.ilvl", ids)
        self.assertIn("misc.corrupted", ids)

        captured = {}

        def _fake_req(method, _url, data=None, **_kw):
            resp = mock.MagicMock(status_code=200)
            if method == "POST":
                captured["q"] = _json.loads(data)
                resp.json.return_value = {"id": "p1", "total": 3, "result": ["a"]}
            else:
                resp.json.return_value = {"result": [{"listing": {"price": {"amount": 2, "currency": "divine"}}}]}
            return resp

        sceptre_txt = (
            "Item Class: Sceptres\nRarity: Rare\nBone Sceptre\nOmen Sceptre\n"
            "--------\nSpirit: 110 (augmented)\n--------\nItem Level: 78\n--------\n"
            "+2 to Level of all Minion Skills\n"
            "40% increased Minion Damage\n"
        )
        sc = items.parse_game_item(sceptre_txt)
        sc_cands = trade.build_price_check_candidates(sc, floor=0.9)
        sc_ids = {c["id"] for c in sc_cands}
        self.assertIn("eq.spirit", sc_ids)
        self.assertIn(f"stat.{trade.STAT_IDS['minion_skill_levels']}", sc_ids)

        selected = ["eq.spirit", f"stat.{trade.STAT_IDS['minion_skill_levels']}", "type.ilvl"]
        with mock.patch.object(trade, "_request", side_effect=_fake_req):
            pc = trade.price_check_item(sc, "Standard", floor=0.9, selected_filters=selected, use_economy=False)
        q = captured["q"]["query"]
        self.assertEqual(q["filters"]["equipment_filters"]["filters"]["spirit"]["min"], 99)
        self.assertEqual(q["filters"]["type_filters"]["filters"]["ilvl"]["min"], 78)
        self.assertEqual(pc["floor"], 0.9)
        self.assertEqual(len(pc["filter_options"]), len(sc_cands))

        mace_txt = (
            "Item Class: Two Hand Maces\nRarity: Rare\nEarth Maul\nFelled Greatmaul\n"
            "--------\nPhysical Damage: 200-300\nCritical Hit Chance: 5.00%\nAttacks per Second: 1.20\n"
            "--------\nItem Level: 79\n"
        )
        mace = items.parse_game_item(mace_txt)
        m_cands = {c["id"]: c for c in trade.build_price_check_candidates(mace, floor=0.7)}
        self.assertIn("eq.pdps", m_cands)
        self.assertEqual(m_cands["eq.pdps"]["value"]["min"], 210)

    def test_economy_cache_fallback_and_trade_trimmed_median(self):
        import datetime as dt

        economy.clear_cache()
        div_item = items.parse_game_item(
            "Item Class: Stackable Currency\nRarity: Currency\nDivine Orb\n--------\nStack Size: 1/10\n"
        )
        rare_item = items.parse_game_item(HELM_TEXT)
        self.assertTrue(economy.is_eligible(div_item))
        self.assertFalse(economy.is_eligible(rare_item))

        with tempfile.TemporaryDirectory() as td, \
             mock.patch.object(config, "cache_dir", return_value=Path(td)):
            scout_resp = mock.MagicMock(status_code=200)
            scout_resp.json.return_value = [
                {"Name": "Divine Orb", "CurrentPrice": 50.0, "CategoryApiId": "currency"},
                {"Name": "Thief's Torment", "CurrentPrice": 125.0, "CategoryApiId": "unique"},
            ]
            with mock.patch("requests.get", return_value=scout_resp) as m_get:
                hit = economy.lookup_item(div_item, "TestLeague")
                self.assertIsNotNone(hit)
                self.assertEqual(hit["source"], "poe2scout")
                self.assertEqual(hit["price_ex"], 50.0)
                # Second call uses memory/disk cache without HTTP request
                hit2 = economy.lookup_item(items.parse_game_item(THIEFS_TORMENT_TEXT), "TestLeague")
                self.assertIsNotNone(hit2)
                self.assertIn("divine", hit2["price_text"])
                self.assertEqual(m_get.call_count, 1)

            # Fallback to poe.ninja when poe2scout fails
            economy.clear_cache()
            fail_resp = mock.MagicMock(status_code=503)
            ninja_resp = mock.MagicMock(status_code=200)
            ninja_resp.json.return_value = {
                "lines": [{"currencyTypeName": "Divine Orb", "primaryValue": 40.0}]
            }

            def _side_get(url, **_kw):
                return fail_resp if "poe2scout" in url else ninja_resp

            with mock.patch("requests.get", side_effect=_side_get):
                ninja_hit = economy.lookup_item(div_item, "FallbackLeague")
                self.assertIsNotNone(ninja_hit)
                self.assertEqual(ninja_hit["source"], "poe.ninja")
                self.assertEqual(ninja_hit["price_ex"], 40.0)

        # Trimmed median + account deduplication + listing age
        now_iso = (dt.datetime.now(dt.UTC) - dt.timedelta(minutes=15)).isoformat().replace("+00:00", "Z")
        listings = [
            {"listing": {"account": {"name": "fixer1"}, "indexed": now_iso, "price": {"amount": 1, "currency": "exalted"}}},
            {"listing": {"account": {"name": "fixer1"}, "indexed": now_iso, "price": {"amount": 1, "currency": "exalted"}}},
            {"listing": {"account": {"name": "fixer2"}, "indexed": now_iso, "price": {"amount": 2, "currency": "exalted"}}},
            {"listing": {"account": {"name": "u3"}, "indexed": now_iso, "price": {"amount": 10, "currency": "exalted"}}},
            {"listing": {"account": {"name": "u4"}, "indexed": now_iso, "price": {"amount": 12, "currency": "exalted"}}},
            {"listing": {"account": {"name": "u5"}, "indexed": now_iso, "price": {"amount": 14, "currency": "exalted"}}},
            {"listing": {"account": {"name": "u6"}, "indexed": now_iso, "price": {"amount": 16, "currency": "exalted"}}},
        ]

        def _fake_trade(method, _url, data=None, **_kw):
            resp = mock.MagicMock(status_code=200)
            if method == "POST":
                resp.json.return_value = {"id": "t1", "total": 7, "result": ["x"]}
            else:
                resp.json.return_value = {"result": listings}
            return resp

        with mock.patch.object(trade, "_request", side_effect=_fake_trade):
            pc = trade.price_check_item(rare_item, "Standard", use_economy=False)
        self.assertEqual(pc["sample_count"], 6)
        self.assertEqual(pc["trimmed_count"], 2)
        self.assertEqual(pc["min_price"], 10.0)
        self.assertEqual(pc["median_price"], 13.0)
        self.assertTrue(pc["listing_age"].endswith("m"))

    def test_archetype_aware_weapon_and_offhand_trade_searches(self):
        # Martial weapon -> dps equipment filter
        w_build = pob.Build(
            level=70,
            items={"Weapon 1": items.parse_game_item("Item Class: Two Hand Maces\nRarity: Rare\nOld Maul\nGreatmaul\n--------\nPhysical Damage: 100-150\nAttacks per Second: 1.0\n")},
            skills=[pob.SkillGroup([pob.Gem("Rolling Slam", 16, 0, False)])],
        )
        ts_m = trade.slot_search(analysis.analyze(w_build), "Weapon 1")
        self.assertIsNotNone(ts_m)
        self.assertEqual(ts_m.category, "weapon.twomace")
        self.assertIn("dps", ts_m.equipment_filters)

        # Spell wand -> spell damage / cast speed
        s_build = pob.Build(
            level=70,
            items={"Weapon 1": items.parse_game_item("Item Class: Wands\nRarity: Rare\nOld Wand\nSiphoning Wand\n--------\n40% increased Spell Damage\n")},
            skills=[pob.SkillGroup([pob.Gem("Spark", 16, 0, False)])],
        )
        ts_w = trade.slot_search(analysis.analyze(s_build), "Weapon 1")
        self.assertIsNotNone(ts_w)
        self.assertEqual(ts_w.category, "weapon.wand")
        self.assertTrue(any(lbl in ("spell_damage_inc", "cast_speed", "spell_skill_levels") for _id, lbl, _mn in ts_w.stats))

        # Sceptre -> spirit & minion damage
        min_build = pob.Build(
            level=70,
            items={"Weapon 2": items.parse_game_item("Item Class: Sceptres\nRarity: Rare\nOld Sceptre\nOmen Sceptre\n--------\nSpirit: 100\n")},
            skills=[pob.SkillGroup([pob.Gem("Skeletal Arsonist", 16, 0, False)])],
        )
        ts_sc = trade.slot_search(analysis.analyze(min_build), "Weapon 2")
        self.assertIsNotNone(ts_sc)
        self.assertEqual(ts_sc.category, "weapon.sceptre")
        self.assertIn("spirit", ts_sc.equipment_filters)

        # Focus & Quiver offhands
        f_build = pob.Build(level=65, items={"Weapon 2": items.parse_game_item("Item Class: Foci\nRarity: Rare\nOld Focus\nTwig Focus\n--------\n+20 to maximum Energy Shield\n")})
        self.assertEqual(trade.slot_search(analysis.analyze(f_build), "Weapon 2").category, "armour.focus")
        q_build = pob.Build(level=65, items={"Weapon 2": items.parse_game_item("Item Class: Quivers\nRarity: Rare\nOld Quiver\nBroadhead Quiver\n--------\n+10% to Fire Resistance\n")})
        self.assertEqual(trade.slot_search(analysis.analyze(q_build), "Weapon 2").category, "armour.quiver")

    def test_poe_ninja_prices_are_converted_from_divine(self):
        data = {
            "core": {"primary": "divine", "rates": {"exalted": 24.0}},
            "items": [{"id": "divine", "name": "Divine Orb"}, {"id": "chaos", "name": "Chaos Orb"}],
            "lines": [{"id": "divine", "primaryValue": 1}, {"id": "chaos", "primaryValue": 0.5}],
        }
        idx, div = economy._parse_poe_ninja_payload(data, "Currency")
        self.assertEqual((div, idx["chaos orb"]["price_ex"]), (24.0, 12.0))
        data["core"]["rates"] = {}
        self.assertEqual(economy._parse_poe_ninja_payload(data, "Currency"), ({}, 0.0))
        self.assertEqual(economy.format_price(5000, 24), "~208 divine (5000 exalted)")
        self.assertEqual(economy.format_price(1234567), "~1234567 exalted")
        self.assertEqual(economy.format_price(0.0422), "~0.0422 exalted")

    def test_trade_stats_error_page_is_not_cached(self):
        with tempfile.TemporaryDirectory() as td, \
             mock.patch.object(trade, "cache_dir", return_value=Path(td)), \
             mock.patch.object(trade, "_stats_cache", None):
            bad = mock.MagicMock(status_code=429)
            bad.json.return_value = {"error": {"message": "Rate limit"}}
            with mock.patch("requests.get", return_value=bad):
                self.assertIsNone(trade.find_stat_id("+10 to maximum Life"))
            self.assertEqual(list(Path(td).iterdir()), [])
            ok = mock.MagicMock(status_code=200)
            ok.json.return_value = {"result": [{"id": "explicit", "entries": [
                {"id": "explicit.life", "text": "+# to maximum Life"}]}]}
            with mock.patch("requests.get", return_value=ok):
                self.assertEqual(trade.find_stat_id("+10 to maximum Life")[0], "explicit.life")
