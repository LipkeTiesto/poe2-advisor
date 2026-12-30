"""Tests for PoB2 parsing, game item parsing, and manual import."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from poe2advisor import (
    analysis,
    config,
    items,
    llm,
    manual,
    oauth,
    pob,
    prompts,
)
from tests.helpers import (
    HELM_TEXT,
    RING1_TEXT,
    RING2_TEXT,
    SAMPLE_XML,
    SKILL_GEM_TEXT,
    SUPPORT_GEM_TEXT,
    _encode_pob,
)


class TestItemsPob(unittest.TestCase):
    def test_decode_compressed_and_raw(self):
        code = _encode_pob(SAMPLE_XML)
        self.assertIn("<PathOfBuilding2>", pob.decode(code))
        self.assertEqual(pob.decode(SAMPLE_XML), SAMPLE_XML)

    def test_parse_build(self):
        b = pob.load(_encode_pob(SAMPLE_XML))
        self.assertEqual(b.level, 42)
        self.assertEqual(b.ascendancy, "Titan")
        self.assertEqual([g.name for g in b.skills[0].active], ["Rolling Slam"])
        self.assertEqual([g.name for g in b.skills[0].supports], ["Brutality"])
        self.assertIn("Helmet", b.items)
        self.assertEqual(b.notes, "Test build notes")

    def test_parse_pob_item(self):
        raw = """Rarity: UNIQUE
Test Crown
Iron Helmet
Armour: 200
Item Level: 50
Implicits: 1
+10% to all Elemental Resistances
+55 to maximum Life
{range:0.5}+(20-30)% to Fire Resistance
Corrupted"""
        it = items.parse_pob_item(raw)
        self.assertEqual(it.rarity, "Unique")
        self.assertTrue(it.corrupted)
        st = items.extract_stats(it)
        self.assertEqual(st["life"], 55)
        self.assertEqual(st["fire_res"], 35)  # 10 implicit + 25 rolled from (20-30)
        self.assertEqual(st["base_armour"], 200)

    def test_parse_game_item_with_tags_and_alt_c(self):
        it = items.parse_game_item(HELM_TEXT)
        self.assertIsNotNone(it)
        self.assertEqual(len(it.implicits), 2)
        st = items.extract_stats(it)
        self.assertEqual(st["life"], 68)
        self.assertEqual(st["fire_res"], 38)
        self.assertEqual(st["cold_res"], 12)
        self.assertEqual(st["lightning_res"], 24)
        self.assertEqual(st["total_ele_res"], 74)

    def test_parse_non_item_returns_none(self):
        self.assertIsNone(items.parse_game_item("just some random clipboard text"))

    def test_capture_auto_slot_ring_alternation_and_gems(self):
        mc = manual.ManualCharacter(level=40, class_name="Warrior")
        res1 = manual.add_clipboard_item(mc, HELM_TEXT)
        self.assertEqual(res1[0], "Helmet")
        r1 = manual.add_clipboard_item(mc, RING1_TEXT)
        r2 = manual.add_clipboard_item(mc, RING2_TEXT)
        self.assertEqual(r1[0], "Ring 1")
        self.assertEqual(r2[0], "Ring 2")
        # Next different ring should alternate
        r3 = manual.add_clipboard_item(mc, "Item Class: Rings\nRarity: Rare\nTopaz Band\nTopaz Ring\n--------\n+20% to Lightning Resistance (implicit)\n")
        self.assertEqual(r3[0], "Ring 1")

        # Skill + support capture
        g1 = manual.add_clipboard_item(mc, SKILL_GEM_TEXT)
        g2 = manual.add_clipboard_item(mc, SUPPORT_GEM_TEXT)
        self.assertEqual(g1[0], "Skill")
        self.assertEqual(g2[0], "Skill")
        self.assertEqual(mc.skills[0]["active"], "Rolling Slam")
        self.assertEqual(mc.skills[0]["supports"], ["Brutality"])

        b = manual.to_build(mc)
        self.assertEqual(b.level, 40)
        self.assertIn("FireResist", b.stats)
        self.assertEqual(b.skills[0].active[0].name, "Rolling Slam")
        self.assertEqual(b.skills[0].active[0].level, 11)
        self.assertEqual(b.skills[0].supports[0].name, "Brutality")

    def test_save_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "manual_character.json"
            with mock.patch.object(config, "manual_profile_path", return_value=p):
                mc = manual.ManualCharacter(name="IronVanguard", level=44, class_name="Warrior", stats={"Life": 1100})
                manual.add_clipboard_item(mc, HELM_TEXT)
                manual.save(mc)
                loaded = manual.load()
                self.assertEqual(loaded.name, "IronVanguard")
                self.assertEqual(loaded.level, 44)
                self.assertEqual(loaded.stats["Life"], 1100)
                self.assertIn("Helmet", loaded.items)

    def test_extract_from_screenshot_merges_non_null(self):
        s = config.Settings(provider="gemini", api_keys={"gemini": "fake"})
        fake_json = """```json
{"name": "IronVanguard", "level": 45, "class_name": "Warrior", "ascendancy": "Titan",
 "stats": {"Life": 1250, "FireResist": "62%", "ColdResist": null, "LightningResist": 75, "ChaosResist": -10},
 "skills": [{"active": "Rolling Slam", "level": 12, "supports": ["Brutality"]}]}
```"""
        mc = manual.ManualCharacter(stats={"ColdResist": 40})
        with mock.patch.object(llm, "chat", return_value=fake_json):
            data = manual.extract_from_screenshot(s, "ZmFrZQ==", "image/png")
        updated = manual.merge_extracted(mc, data)
        self.assertIn("Life", updated)
        self.assertEqual(mc.stats["Life"], 1250)
        self.assertEqual(mc.stats["FireResist"], 62)
        self.assertEqual(mc.stats["ColdResist"], 40)  # preserved when null in screenshot
        self.assertEqual(mc.skills[0]["active"], "Rolling Slam")

    def test_parse_ggg_character(self):
        payload = {
            "character": {
                "name": "IronVanguard",
                "class": "Titan",
                "level": 48,
                "equipment": [
                    {
                        "inventoryId": "Helm",
                        "frameType": 2,
                        "name": "Doom Visor",
                        "typeLine": "Iron Helmet",
                        "ilvl": 45,
                        "properties": [{"name": "Armour", "values": [["160", 1]]}],
                        "implicitMods": ["+10% to [Fire Resistance|Fire Resistance]"],
                        "explicitMods": ["+70 to maximum Life", "+25% to Cold Resistance"],
                        "corrupted": False,
                    }
                ],
                "skills": [
                    {
                        "typeLine": "Rolling Slam",
                        "properties": [{"name": "Level", "values": [["11", 0]]}],
                        "socketedItems": [
                            {"typeLine": "Brutality", "properties": [{"name": "Level", "values": [["1", 0]]}]}
                        ],
                    }
                ],
                "passives": {"hashes": [4, 11578], "specialisations": {"set1": [30]}},
            }
        }
        b = oauth.parse_ggg_character(payload)
        self.assertEqual(b.level, 48)
        self.assertEqual(b.class_name, "Warrior")
        self.assertEqual(b.ascendancy, "Titan")
        self.assertIn("Helmet", b.items)
        self.assertEqual(b.items["Helmet"].rarity, "Rare")
        self.assertEqual(b.items["Helmet"].implicits[0], "+10% to Fire Resistance")
        self.assertEqual(b.skills[0].active[0].name, "Rolling Slam")
        self.assertEqual(b.skills[0].supports[0].name, "Brutality")
        self.assertEqual(b.nodes, [4, 11578, 30])

    def test_email_template(self):
        tpl = oauth.ggg_email_template("test@example.com")
        self.assertIn("oauth@grindinggear.com", tpl)
        self.assertIn("PKCE", tpl)
        self.assertIn("test@example.com", tpl)

    def test_negative_mods_poe2_mods_and_weapon_properties(self):
        ventor = items.parse_game_item("""Item Class: Rings
Rarity: Unique
Ventor's Gamble
Gold Ring
--------
+15% to Fire Resistance (implicit)
--------
-12% to Cold Resistance
+35 to maximum Life
12% increased Skill Speed
15% increased Attack and Cast Speed
10% increased maximum Energy Shield
Regenerate 18.5 Life per second
+120 to Accuracy Rating
+1% to Maximum Fire Resistance
""")
        st = items.extract_stats(ventor)
        self.assertEqual(st["fire_res"], 15)
        self.assertEqual(st["cold_res"], -12)
        self.assertEqual(st["life"], 35)
        self.assertEqual(st["speed"], 27)
        self.assertEqual(st["es_inc"], 10)
        self.assertEqual(st["sustain"], 1)
        self.assertEqual(st["accuracy"], 120)
        self.assertEqual(st["max_res"], 1)

        sceptre = items.parse_game_item("""Item Class: Sceptres
Rarity: Rare
Spirit Stick
Rattling Sceptre
--------
Spirit: 100
--------
+2 to Level of all Minion Skills
""")
        self.assertEqual(items.extract_stats(sceptre)["spirit"], 100)

        shield = items.parse_game_item("""Item Class: Shields
Rarity: Rare
Iron Wall
Tower Shield
--------
Block chance: 28%
Armour: 240
--------
+40 to maximum Life
""")
        self.assertEqual(items.extract_stats(shield)["block_chance"], 28)

        wep = items.parse_game_item("""Item Class: One Hand Maces
Rarity: Rare
Thunder Mace
Spiked Club
--------
Physical Damage: 40-60
Elemental Damage: 10-30
Critical Hit Chance: 6.5%
Attacks per Second: 1.5
""")
        wst = items.extract_stats(wep)
        self.assertEqual(wst["weapon_pdps"], 75.0)
        self.assertEqual(wst["weapon_edps"], 30.0)
        self.assertEqual(wst["weapon_dps"], 105.0)
        self.assertEqual(wst["weapon_crit"], 6.5)

    def test_pob_and_oauth_2h_blocking_and_name_no_duplicate(self):
        pob_2h = items.parse_pob_item("""Rarity: RARE
Big Bonk
Great Maul
Physical Damage: 100-150
Item Level: 60
Implicits: 0
+50 to Strength""")
        self.assertEqual(pob_2h.item_class, "Two Hand Maces")
        b_pob = pob.Build(level=60, class_name="Warrior")
        b_pob.items["Weapon 1"] = pob_2h
        self.assertIn("Weapon 2", analysis.analyze(b_pob).blocked_slots)

        ggg_2h = {
            "character": {
                "name": "Bonker",
                "class": "Titan",
                "level": 60,
                "equipment": [{
                    "inventoryId": "Weapon",
                    "frameType": 2,
                    "name": "Big Bonk",
                    "typeLine": "Great Maul",
                    "baseType": "Great Maul",
                    "ilvl": 60,
                    "properties": [{"name": "Two Handed Mace", "values": []}],
                    "explicitMods": ["+50 to Strength"],
                }],
                "skills": [],
                "passives": {"hashes": []},
            }
        }
        b_ggg = oauth.parse_ggg_character(ggg_2h)
        self.assertEqual(b_ggg.name, "Bonker")
        self.assertEqual(b_ggg.class_name, "Warrior")
        self.assertEqual(b_ggg.ascendancy, "Titan")
        a_ggg = analysis.analyze(b_ggg)
        self.assertIn("Weapon 2", a_ggg.blocked_slots)
        ctx = prompts.build_context(a_ggg, 10, "exalted", "Standard")
        self.assertIn("Bonker — level 60 Titan (Warrior)", ctx)
        self.assertNotIn("Titan (Titan)", ctx)

    def test_pob_ranges_are_rolled(self):
        it = items.parse_pob_item(
            "Rarity: RARE\nX\nLeather Belt\nImplicits: 0\n"
            "{range:0.25}+(60-80) to maximum Life\n"
            "{range:1}Adds (5-8) to (10-14) Physical Damage\n"
            "{range:0}+(-10-10)% to Fire Resistance\n"
            "{range:0.5}(1.5-2.5)% increased Something"
        )
        self.assertEqual(it.explicits, [
            "+65 to maximum Life", "Adds 8 to 14 Physical Damage",
            "-10% to Fire Resistance", "2% increased Something",
        ])
