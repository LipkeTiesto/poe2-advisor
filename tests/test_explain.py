"""Tests for bilingual item explainer and JSON data files."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from poe2advisor import (
    analysis,
    app_api,
    compare,
    config,
    economy,
    explain,
    items,
    llm,
    manual,
    pob,
    trade,
)
from tests.helpers import (
    AGNAR_TEXT,
    SKILL_GEM_TEXT,
    _sample_analysis_no_tree,
)


class TestExplain(unittest.TestCase):
    def test_agnar_parsing_scaling_and_compare_protection(self):
        agnar = items.parse_game_item(AGNAR_TEXT)
        self.assertIsNotNone(agnar)
        self.assertEqual(agnar.item_class, "Two Hand Swords")
        self.assertEqual(agnar.properties.get("Grants Skill"), "Level 19 Fangs of Agnar")
        self.assertEqual(agnar.requirements.get("level"), 9)
        self.assertEqual(agnar.requirements.get("str"), 14)
        self.assertEqual(agnar.requirements.get("dex"), 11)
        self.assertTrue(any("Agnar's runes" in d for d in agnar.description))
        self.assertFalse(any("Agnar's runes" in e for e in agnar.explicits))

        # PoB item inference for Vampiric Longsword
        pob_agnar = items.parse_pob_item("""Rarity: UNIQUE
Agnar
Vampiric Longsword
Physical Damage: 15-25
Critical Hit Chance: 10.01%
Attacks per Second: 1.25
Grants Skill: Level 19 Fangs of Agnar
Implicits: 0
Hits with this Weapon have 3 to 5 Added Cold Damage per Player Level""")
        self.assertEqual(pob_agnar.item_class, "Two Hand Swords")
        self.assertEqual(pob_agnar.properties.get("Grants Skill"), "Level 19 Fangs of Agnar")

        # Level-scaled DPS
        st50 = items.extract_stats(agnar, player_level=50)
        st80 = items.extract_stats(agnar, player_level=80)
        self.assertEqual(st50["weapon_dps"], 275.0)
        self.assertEqual(st80["weapon_dps"], 425.0)
        self.assertEqual(st50["weapon_crit"], 10.01)
        self.assertEqual(st50["crit_dmg"], 10.0)
        self.assertEqual(st50["penetration"], 50)
        self.assertGreaterEqual(len(items.unmodelled_mods(agnar)), 2)

        # Build with Agnar equipped at Lv 50
        b = pob.Build(
            level=50,
            class_name="Duelist",
            stats={"Life": "1400", "FireResist": "75", "ColdResist": "75", "LightningResist": "75",
                   "Str": "80", "Dex": "70", "Int": "30"},
        )
        b.items["Weapon 1"] = agnar
        a = analysis.analyze(b)
        self.assertEqual(a.archetype, "attack")

        # Weak/mediocre rare 2H sword with local mods must NOT beat Agnar
        weak_sword = items.parse_game_item("""Item Class: Two Hand Swords
Rarity: Rare
Dull Blade
Longsword
--------
Physical Damage: 70-110
Critical Hit Chance: 5%
Attacks per Second: 1.2
--------
80% increased Physical Damage
Adds 12 to 20 Physical Damage
+150 to Accuracy Rating
+25 to Strength
""")
        c_weak = compare.compare(weak_sword, a, lang="uk")
        self.assertEqual(c_weak.verdict, "down")
        self.assertIn("Гірше", c_weak.where_to_use)

        # Huge paper-DPS rare 2H sword must trigger check_unique (not blind up)
        huge_sword = items.parse_game_item("""Item Class: Two Hand Swords
Rarity: Rare
Godslayer Edge
Bastard Sword
--------
Physical Damage: 350-550
Critical Hit Chance: 9%
Attacks per Second: 1.5
--------
+4 to Level of all Attack Skills
+35% to Critical Damage Bonus
""")
        c_huge = compare.compare(huge_sword, a, lang="uk")
        self.assertEqual(c_huge.verdict, "check_unique")
        self.assertTrue(any("Agnar" in n for n in c_huge.notes))

        # Different weapon class (Mace / Wand) against Agnar -> mismatch
        mace = items.parse_game_item("""Item Class: Two Hand Maces
Rarity: Rare
Huge Maul
Great Maul
--------
Physical Damage: 400-600
Attacks per Second: 1.2
""")
        self.assertEqual(compare.compare(mace, a, lang="uk").verdict, "mismatch")
        wand = items.parse_game_item("""Item Class: Wands
Rarity: Rare
Spell Stick
Twisted Wand
--------
+4 to Level of all Spell Skills
80% increased Spell Damage
""")
        self.assertEqual(compare.compare(wand, a, lang="en").verdict, "mismatch")

    def test_local_armour_dedup_archetype_boots_unid_and_poe2_10_classes(self):
        b = pob.Build(
            level=55,
            class_name="Warrior",
            stats={"Life": "1500", "FireResist": "75", "ColdResist": "75", "LightningResist": "75",
                   "Str": "90", "Dex": "40", "Int": "30"},
        )
        good_chest = items.parse_game_item("""Item Class: Body Armours
Rarity: Rare
Iron Plate
Full Plate
--------
Armour: 650
--------
+95 to maximum Life
""")
        good_boots = items.parse_game_item("""Item Class: Boots
Rarity: Rare
Swift Greaves
Iron Greaves
--------
Armour: 120
--------
25% increased Movement Speed
+50 to maximum Life
""")
        b.items["Body Armour"] = good_chest
        b.items["Boots"] = good_boots
        b.items["Weapon 1"] = items.parse_game_item("""Item Class: Two Hand Swords
Rarity: Rare
Starter Blade
Longsword
--------
Physical Damage: 80-120
Attacks per Second: 1.3
""")
        a = analysis.analyze(b)

        # Low-armour chest with local 120% increased Armour + off-archetype minion/spell mods must NOT beat good_chest
        bad_chest = items.parse_game_item("""Item Class: Body Armours
Rarity: Rare
Trash Coat
Full Plate
--------
Armour: 200
--------
120% increased Armour
+2 to Level of all Minion Skills
60% increased Spell Damage
20% increased Cast Speed
""")
        bad_st = items.extract_stats(bad_chest)
        self.assertNotIn("def_inc", bad_st)
        self.assertEqual(compare.compare(bad_chest, a, lang="uk").verdict, "down")

        # Boots losing 25% MS must NOT be marked as upgrade
        slow_boots = items.parse_game_item("""Item Class: Boots
Rarity: Rare
Heavy Boots
Iron Greaves
--------
Armour: 220
--------
+65 to maximum Life
+15 to Strength
""")
        c_boots = compare.compare(slow_boots, a, lang="uk")
        self.assertNotEqual(c_boots.verdict, "up")
        self.assertTrue(any("MS" in n for n in c_boots.notes))

        # Unidentified item
        unid_helm = items.parse_game_item("""Item Class: Helmets
Rarity: Rare
Iron Helmet
--------
Unidentified
""")
        self.assertEqual(compare.compare(unid_helm, a, lang="uk").verdict, "unid")

        # PoE2 1.0 split Shield classes and Traps
        mc = manual.ManualCharacter(level=40, class_name="Duelist")
        for cls_name, base_name, expected_slot in (
            ("Tower Shields", "Stone Tower Shield", "Weapon 2"),
            ("Crest Shields", "Seer Crest Shield", "Weapon 2"),
            ("Targes", "Iron Targe", "Weapon 2"),
            ("Traps", "Shrapnel Trap", "Weapon 1"),
        ):
            it = items.parse_game_item(f"Item Class: {cls_name}\nRarity: Rare\nTest {cls_name}\n{base_name}\n--------\n+20 to maximum Life\n")
            self.assertEqual(compare.compare(it, a).slot, expected_slot)
            placed, _ = manual.add_clipboard_item(mc, f"Item Class: {cls_name}\nRarity: Rare\nTest {cls_name}\n{base_name}\n--------\n+20 to maximum Life\n")
            self.assertEqual(placed, expected_slot)

    def test_universal_explainer_uk_and_en(self):
        a = _sample_analysis_no_tree()  # Warrior Lv42, Rolling Slam Lv11 (1 sup), Leap Slam Lv8 (0 sup), Spirit 60 free, Fire/Light missing

        # 1. Skill gem level upgrade
        rs_hi = items.parse_game_item("""Item Class: Skill Gems
Rarity: Gem
Rolling Slam
--------
Attack, AoE, Melee, Slam
Level: 14
--------
Requires: Two Hand Mace
--------
Slam the ground twice.
""")
        ex_uk = explain.explain_item(rs_hi, a, lang="uk")
        ex_en = explain.explain_item(rs_hi, a, lang="en")
        self.assertEqual(ex_uk["category"], "skill_gem")
        self.assertIn("11", ex_uk["where_to_use"])
        self.assertIn("14", ex_uk["where_to_use"])
        self.assertIn("Direct upgrade", ex_en["where_to_use"])

        # 2. Spirit buff with free Spirit
        herald = items.parse_game_item("""Item Class: Skill Gems
Rarity: Gem
Herald of Ash
--------
Persistent, Buff, Herald, Fire
Level: 10
Reservation: 30 Spirit
""")
        self.assertIn("60", explain.explain_item(herald, a, lang="uk")["where_to_use"])

        # 3. Support gem recommends unlinked Leap Slam first
        sup = items.parse_game_item("""Item Class: Support Gems
Rarity: Gem
Impact Shockwave
--------
Attack, Melee, Slam
Cost Multiplier: 120%
--------
Creates an aftershock.
""")
        sup_ex = explain.explain_item(sup, a, lang="uk")
        self.assertEqual(sup_ex["category"], "support_gem")
        self.assertIn("Leap Slam", sup_ex["where_to_use"])

        # 4. Uncut Skill / Support / Spirit Gems
        uncut_sk = items.parse_game_item("Item Class: Uncut Skill Gems\nRarity: Currency\nUncut Skill Gem (Level 14)\n--------\nLevel: 14\n")
        usk_ex = explain.explain_item(uncut_sk, a, lang="uk")
        self.assertEqual(usk_ex["category"], "uncut_gem")
        self.assertIn("Rolling Slam", usk_ex["where_to_use"])
        self.assertIn("Leap Slam", usk_ex["where_to_use"])

        uncut_sup = items.parse_game_item("Item Class: Uncut Support Gems\nRarity: Currency\nUncut Support Gem (Level 2)\n--------\nLevel: 2\n")
        self.assertIn("Leap Slam", explain.explain_item(uncut_sup, a, lang="en")["where_to_use"])

        uncut_sp = items.parse_game_item("Item Class: Uncut Spirit Gems\nRarity: Currency\nUncut Spirit Gem (Level 10)\n--------\nLevel: 10\n")
        self.assertIn("Spirit", explain.explain_item(uncut_sp, a, lang="uk")["where_to_use"])

        # 5. Currencies
        for cname, expected_uk in (
            ("Divine Orb", "Не витрачай"),
            ("Exalted Orb", "Rare"),
            ("Lesser Jeweller's Orb", "Rolling Slam"),
            ("Artificer's Orb", "сокет"),
            ("Blacksmith's Whetstone", "зброю"),
            ("Greater Essence of Flames", "крафт"),
            ("Flesh Catalyst", "кільце"),
        ):
            cur = items.parse_game_item(f"Item Class: Stackable Currency\nRarity: Currency\n{cname}\n--------\nStack Size: 1/20\n")
            cex = explain.explain_item(cur, a, lang="uk")
            self.assertEqual(cex["category"], "currency", cname)
            self.assertTrue(cex["what_it_is"])
            self.assertTrue(expected_uk.lower() in (cex["what_it_is"] + " " + cex["where_to_use"]).lower(), (cname, cex))

        # 6. Augment / Rune matches Fire Res deficit
        rune = items.parse_game_item("""Item Class: Augment
Rarity: Currency
Desert Rune
--------
Martial Weapons: Adds 7 to 11 Fire Damage
Armour: +12% to Fire Resistance
""")
        rex = explain.explain_item(rune, a, lang="uk")
        self.assertEqual(rex["category"], "augment")
        self.assertIn("Fire", rex["where_to_use"])

        # 7. Omen, Jewel, Waystone danger warning, Djinn Barya
        omen = items.parse_game_item("Item Class: Omen\nRarity: Currency\nOmen of Whittling\n--------\nYour next Chaos Orb removes the lowest level modifier.\n")
        self.assertEqual(explain.explain_item(omen, a, lang="uk")["category"], "omen")

        jewel = items.parse_game_item("Item Class: Jewels\nRarity: Rare\nRuby Spark\nRuby\n--------\n+10% increased Damage\n")
        self.assertEqual(compare.compare(jewel, a).verdict, "noslot")
        self.assertTrue(compare.compare(jewel, a).what_it_is)

        ws = items.parse_game_item("""Item Class: Waystones
Rarity: Rare
Dangerous Map
Waystone (Tier 10)
--------
Waystone Tier: 10
--------
Monsters penetrate 15% Elemental Resistances
Monsters deal 25% of Damage as Extra Chaos Damage
""")
        ws_ex = explain.explain_item(ws, a, lang="uk")
        self.assertEqual(ws_ex["category"], "waystone")
        self.assertGreaterEqual(len(ws_ex["tips"]), 2)

        barya = items.parse_game_item("Item Class: Trial Coins\nRarity: Currency\nDjinn Barya\n--------\nArea Level: 45\n")
        self.assertEqual(explain.explain_item(barya, a, lang="uk")["category"], "trial")

    def test_bridge_explain_ai_and_non_gear_price_check(self):
        import json as _json
        import time

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            with mock.patch.object(config, "_path", return_value=tdp / "c.json"), \
                 mock.patch.object(config, "manual_profile_path", return_value=tdp / "m.json"), \
                 mock.patch.object(config, "goals_path", return_value=tdp / "g.json"):
                s = config.Settings(language="uk", provider="gemini", api_keys={"gemini": "k"})
                br = app_api.Bridge(s)
                br._analysis = _sample_analysis_no_tree()
                br._build = br._analysis.build

                res = br.compare_text("Item Class: Uncut Skill Gems\nRarity: Currency\nUncut Skill Gem (Level 14)\n--------\nLevel: 14\n")
                self.assertTrue(res["ok"])
                cmp = res["comparison"]
                self.assertEqual(cmp["category"], "uncut_gem")
                self.assertIn("Rolling Slam", cmp["where_to_use"])
                self.assertTrue(cmp["what_it_is"])

                captured = {}
                events = []
                br._emit = lambda kind, data=None: events.append((kind, data))

                def _fake_chat(_s, _sys, msgs, **_kw):
                    captured["msgs"] = msgs
                    return "Use on Rolling Slam."

                with mock.patch.object(llm, "chat", side_effect=_fake_chat):
                    ai_res = br.ask_ai_compare()
                    self.assertTrue(ai_res["ok"])
                    for _ in range(30):
                        if any(k == "compare_ai_done" for k, _ in events):
                            break
                        time.sleep(0.05)
                self.assertIn("EXACTLY where/how", captured["msgs"][0]["content"])

        # Trade price check queries Currency and Skill Gems by type
        req_seen = {}

        def _fake_req(method, url, data=None, **kw):
            resp = mock.MagicMock(status_code=200)
            if method == "POST":
                req_seen["q"] = _json.loads(data)
                resp.json.return_value = {"id": "c1", "total": 5, "result": ["x1"]}
            else:
                resp.json.return_value = {"result": [{"listing": {"price": {"amount": 3, "currency": "exalted"}}}]}
            return resp

        div_orb = items.parse_game_item("Item Class: Stackable Currency\nRarity: Currency\nDivine Orb\n--------\nStack Size: 1/10\n")
        with mock.patch.object(economy, "lookup_item", return_value=None), \
             mock.patch.object(trade, "_request", side_effect=_fake_req):
            pc = trade.price_check_item(div_orb, "Standard")
        self.assertEqual(req_seen["q"]["query"]["type"], "Divine Orb")
        self.assertEqual(pc["price_text"], "3–3 exalted")

        gem = items.parse_game_item(SKILL_GEM_TEXT)
        with mock.patch.object(economy, "lookup_item", return_value=None), \
             mock.patch.object(trade, "_request", side_effect=_fake_req):
            trade.price_check_item(gem, "Standard")
        self.assertEqual(req_seen["q"]["query"]["type"], "Rolling Slam")

    def test_explain_json_data_files_valid_and_bilingual(self):
        import json

        data_dir = explain._data_dir()
        for fname in (
            "explain_badges.json",
            "explain_currency.json",
            "explain_items.json",
            "explain_gems.json",
        ):
            p = data_dir / fname
            self.assertTrue(p.is_file(), f"Missing {p}")
            parsed = json.loads(p.read_text(encoding="utf-8"))
            self.assertIsInstance(parsed, dict)
        badges = json.loads((data_dir / "explain_badges.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(badges), 16)
        for key, val in badges.items():
            self.assertTrue(val.get("uk") and val.get("en") and val.get("color"), f"Bad badge entry {key}")
        cur = json.loads((data_dir / "explain_currency.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(cur["entries"]), 29)
        self.assertIn("default", cur["hints"])
        for entry in cur["entries"]:
            self.assertTrue(entry.get("keys") and entry.get("uk") and entry.get("en") and entry.get("tag"))
