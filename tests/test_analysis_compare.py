"""Tests for build analysis, slot blocking, keystones, and gear comparison."""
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
    items,
    manual,
    oauth,
    pob,
    prompts,
    trade,
)
from tests.helpers import (
    BOW_TEXT,
    BRINGER_OF_RAIN_TEXT,
    HELM_TEXT,
    QUARTERSTAFF_TEXT,
    RING1_TEXT,
    RING2_TEXT,
    SAMPLE_XML,
    THIEFS_TORMENT_TEXT,
    TWO_HAND_MACE_TEXT,
    _sample_analysis_no_tree,
)


class TestAnalysisCompare(unittest.TestCase):
    def test_detects_key_issues_and_sorts_slots(self):
        a = _sample_analysis_no_tree()
        keys = {i.key for i in a.issues}
        for k in ("res_uncapped", "chaos_negative", "low_pool", "spirit_free",
                  "attr_missing", "no_supports", "empty_slot", "low_rarity"):
            self.assertIn(k, keys)
        scores = [s.score for s in a.slots]
        self.assertEqual(scores, sorted(scores))

    def test_upgrade_downgrade_and_resist_hole(self):
        a = _sample_analysis_no_tree()
        c_up = compare.compare(items.parse_game_item(HELM_TEXT), a)
        self.assertEqual(c_up.verdict, "up")
        worse = items.parse_game_item("Item Class: Helmets\nRarity: Magic\nPlain Cap\nIron Helmet\n--------\n+5 to maximum Mana\n")
        self.assertEqual(compare.compare(worse, a).verdict, "down")

        b = pob.parse(SAMPLE_XML)
        b.nodes = []
        b.items["Ring 2"] = b.items["Ring 1"]
        a2 = analysis.analyze(b)
        ring = items.parse_game_item("Item Class: Rings\nRarity: Rare\nGlass Band\nIron Ring\n--------\n+120 to maximum Life\n")
        self.assertEqual(compare.compare(ring, a2).verdict, "down")

    def test_picks_weaker_ring_and_non_gear(self):
        a = _sample_analysis_no_tree()
        ring = items.parse_game_item(RING1_TEXT)
        self.assertEqual(compare.compare(ring, a).slot, "Ring 2")
        jewel = items.parse_game_item("Item Class: Jewels\nRarity: Rare\nSparkle\nRuby\n--------\n+10% increased Damage\n")
        self.assertEqual(compare.compare(jewel, a).verdict, "noslot")
        self.assertEqual(compare.compare(items.parse_game_item(HELM_TEXT), None).verdict, "nobuild")

    def test_thiefs_torment_blocks_ring2_everywhere(self):
        mc = manual.ManualCharacter(level=45, class_name="Mercenary")
        # Equip two normal rings first, then Thief's Torment replaces Ring 2 and clears the other
        manual.add_clipboard_item(mc, RING1_TEXT)
        manual.add_clipboard_item(mc, RING2_TEXT)
        manual.add_clipboard_item(mc, THIEFS_TORMENT_TEXT)
        self.assertEqual(len([s for s in ("Ring 1", "Ring 2") if s in mc.items]), 1)

        # Explicitly put Thief's Torment in Ring 1 to verify Ring 2 is blocked
        mc.items.pop("Ring 2", None)
        mc.items["Ring 1"] = items.parse_game_item(THIEFS_TORMENT_TEXT)
        st = items.extract_stats(mc.items["Ring 1"])
        self.assertGreaterEqual(st.get("sustain", 0), 2)

        b = manual.to_build(mc)
        a = analysis.analyze(b)
        self.assertIn("Ring 2", a.blocked_slots)
        empty_slots = [i.params["slot"] for i in a.issues if i.key == "empty_slot"]
        self.assertNotIn("Ring 2", empty_slots)
        self.assertNotIn("Ring 2", [s.slot for s in a.slots])

        # Trade searches (rules & AI) must skip Ring 2
        self.assertNotIn("Ring 2", [ts.slot for ts in trade.rule_searches(a, count=10)])
        ai_res = trade.ai_searches(
            [{"slot": "Ring 2", "stats": [{"text": "+# total maximum Life", "min": 50}]}],
            a,
        )
        self.assertEqual(ai_res, [])

        # Prompt must mention Ring 2 is BLOCKED
        ctx = prompts.build_context(a, 10, "exalted", "Standard")
        self.assertIn("Ring 2 (BLOCKED", ctx)

        # Comparing a new ring must target Ring 1, not the blocked Ring 2
        c = compare.compare(items.parse_game_item(RING2_TEXT), a)
        self.assertEqual(c.slot, "Ring 1")

        # Capturing another ring replaces Ring 1 (where Thief's Torment sits) instead of Ring 2
        placed_slot, _ = manual.add_clipboard_item(mc, RING2_TEXT)
        self.assertEqual(placed_slot, "Ring 1")

    def test_bringer_of_rain_blocks_body_and_allows_1h_2h_mace(self):
        b = pob.Build(level=60, class_name="Warrior", stats={"Life": "1500"})
        b.items["Helmet"] = items.parse_game_item(BRINGER_OF_RAIN_TEXT)
        b.items["Weapon 1"] = items.parse_game_item(TWO_HAND_MACE_TEXT)
        a = analysis.analyze(b)
        self.assertIn("Body Armour", a.blocked_slots)
        self.assertNotIn("Weapon 2", a.blocked_slots)
        empty_slots = [i.params["slot"] for i in a.issues if i.key == "empty_slot"]
        self.assertNotIn("Body Armour", empty_slots)

        body = items.parse_game_item("Item Class: Body Armours\nRarity: Rare\nPlate\nFull Plate\n--------\n+100 to maximum Life\n")
        c = compare.compare(body, a)
        self.assertEqual(c.verdict, "blocked")
        self.assertIn("Bringer of Rain", c.blocked_reason)

        # Manual capture with Bringer of Rain clears any equipped Body Armour
        mc = manual.ManualCharacter(level=60, class_name="Warrior")
        manual.add_clipboard_item(mc, "Item Class: Body Armours\nRarity: Rare\nPlate\nFull Plate\n--------\n+100 to maximum Life\n")
        self.assertIn("Body Armour", mc.items)
        manual.add_clipboard_item(mc, BRINGER_OF_RAIN_TEXT)
        self.assertNotIn("Body Armour", mc.items)

    def test_two_handed_weapon_blocks_offhand_except_bow(self):
        b1 = pob.Build(level=30, class_name="Monk", stats={"Life": "600"})
        b1.items["Weapon 1"] = items.parse_game_item(QUARTERSTAFF_TEXT)
        a1 = analysis.analyze(b1)
        self.assertIn("Weapon 2", a1.blocked_slots)

        b2 = pob.Build(level=30, class_name="Ranger", stats={"Life": "600"})
        b2.items["Weapon 1"] = items.parse_game_item(BOW_TEXT)
        a2 = analysis.analyze(b2)
        self.assertNotIn("Weapon 2", a2.blocked_slots)

    def test_chaos_inoculation_ignores_chaos_res_and_life_weight(self):
        b = pob.Build(
            level=70,
            class_name="Witch",
            stats={"Life": "1", "EnergyShield": "2500", "FireResist": "75", "ColdResist": "75",
                   "LightningResist": "75", "ChaosResist": "-60"},
        )
        a = analysis.analyze(b)
        self.assertTrue(a.ci)
        self.assertNotIn("chaos_negative", {i.key for i in a.issues})
        w = analysis.weights_for(b, a.deficits, ci=a.ci)
        self.assertEqual(w["life"], 0.0)
        self.assertEqual(w["chaos_res"], 0.0)

    def test_weapon_compare_dual_wield_and_resist_overcap_logic(self):
        b = pob.Build(level=50, class_name="Warrior", stats={"Life": "1000", "FireResist": "75", "ColdResist": "60", "LightningResist": "75"})
        w1 = items.parse_game_item("Item Class: One Hand Maces\nRarity: Rare\nWeak Mace\nSpiked Club\n--------\nPhysical Damage: 40-60\nAttacks per Second: 1.2\n")
        w2 = items.parse_game_item("Item Class: One Hand Maces\nRarity: Rare\nWeaker Mace\nSpiked Club\n--------\nPhysical Damage: 20-30\nAttacks per Second: 1.0\n")
        b.items["Weapon 1"] = w1
        b.items["Weapon 2"] = w2
        a = analysis.analyze(b)

        strong = items.parse_game_item("Item Class: One Hand Maces\nRarity: Rare\nBig Mace\nSpiked Club\n--------\nPhysical Damage: 90-140\nAttacks per Second: 1.5\n")
        c = compare.compare(strong, a)
        self.assertEqual(c.slot, "Weapon 2")
        self.assertEqual(c.verdict, "up")

        # Dropping already-uncapped Cold res 60 -> 40 must NOT be marked as upgrade
        b.items["Helmet"] = items.parse_game_item("Item Class: Helmets\nRarity: Rare\nOld Helm\nIron Helmet\n--------\n+20% to Cold Resistance\n+40 to maximum Life\n")
        a2 = analysis.analyze(b)
        new_helm = items.parse_game_item("Item Class: Helmets\nRarity: Rare\nNo Res Helm\nIron Helmet\n--------\n+100 to maximum Life\n")
        self.assertEqual(compare.compare(new_helm, a2).verdict, "down")

        # Overcapped Fire res allows dropping 15% Fire res without false downgrade
        b_oc = pob.Build(
            level=60,
            class_name="Warrior",
            stats={"Life": "1200", "FireResist": "75", "FireResistOverCap": "30", "ColdResist": "75", "LightningResist": "75"},
        )
        b_oc.items["Helmet"] = items.parse_game_item("Item Class: Helmets\nRarity: Rare\nOld\nIron Helmet\n--------\n+15% to Fire Resistance\n+30 to maximum Life\n")
        a_oc = analysis.analyze(b_oc)
        up_helm = items.parse_game_item("Item Class: Helmets\nRarity: Rare\nNew\nIron Helmet\n--------\n+110 to maximum Life\n")
        self.assertEqual(compare.compare(up_helm, a_oc).verdict, "up")

    def _analysis(self, **stats):
        b = pob.Build(level=68, stats={"Life": 560, "EnergyShield": 90, "FireResist": 75, "ColdResist": 54,
                                       "LightningResist": 75, "ChaosResist": -15, **stats})
        return analysis.analyze(b)

    def _cmp(self, *diff):
        return compare.Comparison(new=items.Item(), diff=[(k, 0, 0, d) for k, d in diff])

    def test_res_after_caps_and_skips_unchanged(self):
        c = self._cmp(("cold_res", 34), ("fire_res", 0), ("chaos_res", 10), ("life", 50))
        self.assertEqual(compare.res_after(c, self._analysis()), {"cold_res": 75, "chaos_res": -5})
        self.assertEqual(compare.res_after(c, None), {})

    def test_res_after_uses_overcap_and_raised_cap(self):
        a = self._analysis(FireResistOverCap=20, LightningResist=78)
        c = self._cmp(("fire_res", -25), ("lightning_res", 10))
        self.assertEqual(compare.res_after(c, a), {"fire_res": 70, "lightning_res": 78})

    def test_pool_target_matches_low_pool_issue(self):
        a = self._analysis()
        self.assertEqual((a.pool, a.pool_target), (650, 1124))
        self.assertIn("low_pool", [i.key for i in a.issues])
        self.assertEqual(analysis.expected_pool(42), 576)
        self.assertGreater(analysis.expected_pool(85), 2400)

    def test_runes_empty_sockets_and_rune_separated_compare(self):
        helm_with_rune = items.parse_game_item(
            "Item Class: Helmets\nRarity: Rare\nRuned Crown\nIron Greathelm\n"
            "--------\nSockets: S S\n--------\nItem Level: 70\n--------\n"
            "+30% to Fire Resistance (rune)\n--------\n"
            "+60 to maximum Life\n+20% to Cold Resistance\n"
        )
        self.assertEqual(items.socket_count(helm_with_rune), 2)
        self.assertEqual(len(helm_with_rune.runes), 1)
        self.assertEqual(items.empty_sockets(helm_with_rune), 1)

        pob_it = items.parse_pob_item(
            "Rarity: RARE\nStorm Plate\nSteel Plate\nSockets: S S\nImplicits: 1\n"
            "{rune}+12% to Cold Resistance\n+80 to maximum Life\n"
        )
        self.assertEqual(pob_it.sockets, "S S")
        self.assertEqual(len(pob_it.runes), 1)
        self.assertEqual(items.empty_sockets(pob_it), 1)

        ggg_it = oauth._parse_ggg_item({
            "frameType": 2,
            "name": "Gilded Helm",
            "baseType": "Greathelm",
            "inventoryId": "Helm",
            "sockets": [{}, {}],
            "runeMods": ["+12% to Lightning Resistance"],
            "explicitMods": ["+70 to maximum Life"],
        })
        self.assertEqual(items.socket_count(ggg_it), 2)
        self.assertEqual(len(ggg_it.runes), 1)
        self.assertEqual(items.empty_sockets(ggg_it), 1)

        b = pob.Build(level=70, items={"Helmet": helm_with_rune}, stats={"Life": 1600, "FireResist": 75, "ColdResist": 75, "LightningResist": 75})
        a = analysis.analyze(b)
        self.assertIn("empty_sockets", [i.key for i in a.issues])

        # Unsocketed candidate compared against runed helm compares rune-free base stats
        cand = items.parse_game_item(
            "Item Class: Helmets\nRarity: Rare\nPlain Crown\nIron Greathelm\n"
            "--------\nSockets: S\n--------\nItem Level: 70\n--------\n"
            "+60 to maximum Life\n+20% to Cold Resistance\n+25% to Fire Resistance\n"
        )
        c = compare.compare(cand, a, lang="en")
        self.assertEqual(c.verdict, "up")
        self.assertTrue(any("rune" in n.lower() or "socket" in n.lower() for n in c.notes))

    def test_weapon_swap_support_and_compare_fallback(self):
        xml = SAMPLE_XML.replace(
            '  <ItemSet id="1">',
            '  <Item id="5">Rarity: RARE\nMain Maul\nIron Greatmaul\n--------\nPhysical Damage: 80-120\nAttacks per Second: 1.10\n</Item>\n'
            '  <Item id="6">Rarity: RARE\nEagle Bow\nShortbow\n--------\nPhysical Damage: 50-90\nAttacks per Second: 1.50\nImplicits: 0\n+20% to Fire Resistance\n</Item>\n'
            '  <ItemSet id="1">',
        ).replace(
            '<Slot name="Ring 2" itemId="4"/>',
            '<Slot name="Ring 2" itemId="4"/>\n    <Slot name="Weapon 1" itemId="5"/>\n    <Slot name="Weapon 1 Swap" itemId="6"/>',
        )
        b = pob.parse(xml)
        self.assertIn("Weapon 1 Swap", b.items)
        a = analysis.analyze(b)
        self.assertTrue(any(ss.slot == "Weapon 1 Swap" for ss in a.weapon_swap))

        # OAuth maps Weapon2/Offhand2 and excludes swap resistances from fallback totals
        ggg_data = {
            "character": {
                "name": "Swapper",
                "class": "Warrior",
                "level": 60,
                "equipment": [
                    {"frameType": 2, "name": "Main Mace", "baseType": "Greatmaul", "inventoryId": "Weapon", "explicitMods": ["+20% to Fire Resistance"]},
                    {"frameType": 2, "name": "Swap Bow", "baseType": "Shortbow", "inventoryId": "Weapon2", "explicitMods": ["+40% to Cold Resistance"]},
                    {"frameType": 2, "name": "Swap Quiver", "baseType": "Broadhead Quiver", "inventoryId": "Offhand2", "explicitMods": ["+30% to Lightning Resistance"]},
                ],
                "skills": [],
                "passives": {},
            },
        }
        gb = oauth.parse_ggg_character(ggg_data)
        self.assertIn("Weapon 1 Swap", gb.items)
        self.assertIn("Weapon 2 Swap", gb.items)
        self.assertEqual(gb.stats["FireResist"], "20")
        self.assertEqual(gb.stats["ColdResist"], "0")
        self.assertEqual(gb.stats["LightningResist"], "0")

        # Comparing a Bow matches Weapon Set II instead of mismatching Set I Mace
        bow_cand = items.parse_game_item(
            "Item Class: Bows\nRarity: Rare\nStrong Bow\nShortbow\n"
            "--------\nPhysical Damage: 90-140\nAttacks per Second: 1.60\n--------\nItem Level: 60\n"
        )
        c = compare.compare(bow_cand, a, lang="en")
        self.assertEqual(c.slot, "Weapon 1 Swap")
        self.assertNotEqual(c.verdict, "mismatch")

    def test_dynamic_max_res_spirit_unreserved_and_few_supports(self):
        helm_max = items.parse_game_item(
            "Item Class: Helmets\nRarity: Rare\nRuby Helm\nIron Greathelm\n"
            "--------\n+5% to maximum Fire Resistance\n"
        )
        main_grp = pob.SkillGroup(
            gems=[
                pob.Gem("Rolling Slam", 18, 0, enabled=True, support=False),
                pob.Gem("Brutality", 1, 0, enabled=True, support=True),
                pob.Gem("Martial Tempo", 1, 0, enabled=True, support=True),
            ],
            enabled=True,
        )
        b = pob.Build(
            level=80,
            items={"Helmet": helm_max},
            skills=[main_grp],
            main_group_index=1,
            stats={"Life": 3000, "FireResist": 76, "ColdResist": 75, "LightningResist": 75, "ChaosResist": 40},
        )
        a = analysis.analyze(b)
        self.assertEqual(a.res_caps["fire_res"], 80.0)
        self.assertEqual(a.res_caps["cold_res"], 75.0)
        fire_issue = next((i for i in a.issues if i.key == "res_uncapped" and i.params.get("res") == "fire_res"), None)
        self.assertIsNotNone(fire_issue)
        self.assertEqual(fire_issue.params["cap"], 80.0)
        self.assertIn("few_supports", [i.key for i in a.issues])

        # With 4 supports, few_supports is gone
        main_grp.gems += [
            pob.Gem("Heavy Swing", 1, 0, enabled=True, support=True),
            pob.Gem("Close Combat", 1, 0, enabled=True, support=True),
        ]
        a2 = analysis.analyze(b)
        self.assertNotIn("few_supports", [i.key for i in a2.issues])

        # ManualCharacter persists SpiritUnreserved
        with tempfile.TemporaryDirectory() as td, \
             mock.patch.object(config, "_path", return_value=Path(td) / "c.json"), \
             mock.patch.object(config, "manual_profile_path", return_value=Path(td) / "m.json"):
            br = app_api.Bridge(config.Settings())
            res = br.update_manual_meta({"stats": {"Spirit": "100", "SpiritUnreserved": "35"}, "ascendancy": "Titan"})
            self.assertTrue(res["ok"])
            self.assertEqual(res["manual"]["stats"]["SpiritUnreserved"], 35)
            self.assertEqual(res["manual"]["ascendancy"], "Titan")

    def test_unmet_requirements_yields_up_unmet_verdict(self):
        b = pob.Build(
            level=40,
            items={"Helmet": items.parse_game_item(
                "Item Class: Helmets\nRarity: Rare\nWeak Helm\nIron Greathelm\n--------\n+10 to maximum Life\n"
            )},
            stats={"Life": 800, "Str": 60, "Dex": 20, "Int": 20, "FireResist": 50, "ColdResist": 50, "LightningResist": 50},
        )
        a = analysis.analyze(b)
        big_helm = items.parse_game_item(
            "Item Class: Helmets\nRarity: Rare\nGod Helm\nIron Greathelm\n"
            "--------\nRequires: Level 75, 180 Str\n--------\n"
            "+120 to maximum Life\n+40% to Fire Resistance\n+40% to Cold Resistance\n"
        )
        c = compare.compare(big_helm, a, lang="en")
        self.assertEqual(c.verdict, "up_unmet")
        self.assertTrue(c.unmet_requirements)
        self.assertIn("level", c.where_to_use.lower())

    def test_analysis_keeps_available_ascendancy_nodes(self):
        t = mock.MagicMock()
        t.describe.return_value = {"keystone": [], "ascendancy": [], "notable": [], "small": 0, "jewel": 0}
        t.summarize_stats.return_value = t.nearby_unallocated.return_value = []
        t.available_ascendancy_nodes.return_value = [(1, "node")]
        with mock.patch.object(analysis.tree_mod, "load", return_value=t):
            a = analysis.analyze(pob.Build(level=50, class_name="Warrior", nodes=[1]))
        self.assertEqual(a.asc_available, [(1, "node")])
