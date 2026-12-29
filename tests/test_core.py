"""Automated tests for PoE2 Advisor core modules, combo import, OAuth, LLM vision/streaming, explainer, updater, and Bridge."""
from __future__ import annotations

import base64
import sys
import tempfile
import threading
import unittest
import zlib
from pathlib import Path
from unittest import mock

from poe2advisor import analysis, app_api, client_log, clipboard, compare, config, economy, explain, goals, i18n, items, llm, manual, oauth, pob, profiles, prompts, trade, tree, updater

SAMPLE_XML = """<PathOfBuilding2>
<Build level="42" className="Warrior" ascendClassName="Titan" mainSocketGroup="1">
  <PlayerStat stat="Life" value="420"/>
  <PlayerStat stat="EnergyShield" value="20"/>
  <PlayerStat stat="Mana" value="210"/>
  <PlayerStat stat="Spirit" value="60"/>
  <PlayerStat stat="SpiritUnreserved" value="60"/>
  <PlayerStat stat="CombinedDPS" value="3450"/>
  <PlayerStat stat="TotalEHP" value="2500"/>
  <PlayerStat stat="FireResist" value="45"/>
  <PlayerStat stat="ColdResist" value="75"/>
  <PlayerStat stat="LightningResist" value="30"/>
  <PlayerStat stat="ChaosResist" value="-10"/>
  <PlayerStat stat="Armour" value="1200"/>
  <PlayerStat stat="Str" value="80"/>
  <PlayerStat stat="ReqStr" value="100"/>
  <PlayerStat stat="Dex" value="40"/>
  <PlayerStat stat="Int" value="30"/>
</Build>
<Tree activeSpec="1"><Spec treeVersion="1_0" nodes="4,11578"/></Tree>
<Skills activeSkillSet="1"><SkillSet id="1">
  <Skill enabled="true" slot="">
    <Gem nameSpec="Rolling Slam" skillId="RollingSlamPlayer" gemId="Metadata/Items/Gems/SkillGemRollingSlam" level="11" quality="5" enabled="true"/>
    <Gem nameSpec="Brutality" skillId="SupportBrutalityPlayer" gemId="Metadata/Items/Gems/SupportGemBrutality" level="1" quality="0" enabled="true"/>
  </Skill>
  <Skill enabled="true" slot="">
    <Gem nameSpec="Leap Slam" skillId="LeapSlamPlayer" gemId="Metadata/Items/Gems/SkillGemLeapSlam" level="8" quality="0" enabled="true"/>
  </Skill>
</SkillSet></Skills>
<Items activeItemSet="1">
  <Item id="1">Rarity: RARE
Doom Visor
Iron Helmet
Armour: 120
Item Level: 40
Implicits: 0
+42 to maximum Life
+18% to Fire Resistance</Item>
  <Item id="2">Rarity: MAGIC
Stout Boots
Rawhide Boots
Item Level: 35
Implicits: 0
10% increased Movement Speed</Item>
  <Item id="3">Rarity: RARE
Strong Band
Ruby Ring
Item Level: 40
Implicits: 1
+25% to Fire Resistance
+65 to maximum Life
+30% to Cold Resistance</Item>
  <Item id="4">Rarity: RARE
Weak Band
Iron Ring
Item Level: 20
Implicits: 1
Adds 1 to 4 Physical Damage to Attacks
+15 to maximum Life</Item>
  <ItemSet id="1">
    <Slot name="Helmet" itemId="1"/>
    <Slot name="Boots" itemId="2"/>
    <Slot name="Ring 1" itemId="3"/>
    <Slot name="Ring 2" itemId="4"/>
  </ItemSet>
</Items>
<Notes>Test build notes</Notes>
</PathOfBuilding2>"""

HELM_TEXT = """Item Class: Helmets
Rarity: Rare
Brimstone Crown
Iron Helmet
--------
Armour: 185 (augmented)
--------
Requirements:
Level: 40
Str: 72
--------
Item Level: 42
--------
+12% to Cold Resistance (implicit)
--------
+10% to Fire Resistance (rune)
--------
{ Prefix Modifier "Vigorous" (Tier: 2) }
+68(60-69) to maximum Life
+28% to Fire Resistance
+24% to Lightning Resistance
+12 to Strength
"""

RING1_TEXT = """Item Class: Rings
Rarity: Rare
Ruby Band
Ruby Ring
--------
+20% to Fire Resistance (implicit)
--------
+50 to maximum Life
"""

RING2_TEXT = """Item Class: Rings
Rarity: Rare
Sapphire Band
Sapphire Ring
--------
+20% to Cold Resistance (implicit)
--------
+45 to maximum Life
"""

SKILL_GEM_TEXT = """Item Class: Skill Gems
Rarity: Gem
Rolling Slam
--------
Level: 11
"""

SUPPORT_GEM_TEXT = """Item Class: Support Gems
Rarity: Gem
Brutality
--------
Level: 1
"""


def _encode_pob(xml_text: str) -> str:
    return base64.urlsafe_b64encode(zlib.compress(xml_text.encode("utf-8"))).decode("ascii")


def _sample_analysis_no_tree() -> analysis.Analysis:
    b = pob.parse(SAMPLE_XML)
    b.nodes = []
    return analysis.analyze(b)


class TestPobAndItems(unittest.TestCase):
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


class TestAnalysisAndCompare(unittest.TestCase):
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


class TestManualImport(unittest.TestCase):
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


class TestOAuth(unittest.TestCase):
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


class TestMultimodalLLM(unittest.TestCase):
    def _mock_resp(self, body):
        r = mock.MagicMock()
        r.status_code = 200
        r.json.return_value = body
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


class TestPromptsTradeAndBridge(unittest.TestCase):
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


THIEFS_TORMENT_TEXT = """Item Class: Rings
Rarity: Unique
Thief's Torment
Emerald Ring
--------
+140 to Accuracy Rating (implicit)
--------
35% increased Rarity of Items found
+14% to all Elemental Resistances
Gain 25 Life per Enemy Hit with Attacks
Gain 15 Mana per Enemy Hit with Attacks
Can't use other Rings
50% reduced Duration of Curses on you
"""

BRINGER_OF_RAIN_TEXT = """Item Class: Helmets
Rarity: Unique
The Bringer of Rain
Iron Helmet
--------
Armour: 420
--------
Can't use Body Armour
You can wield Two-Handed Axes, Maces and Swords in one hand
"""

QUARTERSTAFF_TEXT = """Item Class: Quarterstaves
Rarity: Rare
Storm Stick
Quarterstaff
--------
Physical Damage: 50-90
"""

BOW_TEXT = """Item Class: Bows
Rarity: Rare
Wind Bow
Shortbow
--------
Physical Damage: 30-55
"""

TWO_HAND_MACE_TEXT = """Item Class: Two Hand Maces
Rarity: Rare
Crusher
Great Maul
--------
Physical Damage: 80-120
"""


class TestSlotBlockingAndKeystones(unittest.TestCase):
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


class TestGoalsClientLogAndRetry(unittest.TestCase):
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

    def test_client_log_parse_and_scan_recent(self):
        sample_log = "\n".join([
            "2026/12/24 18:56:02 7238812 3ef23181 [INFO Client 7080] : PartyRanger (Amazon) is now level 43",
            "2026/12/24 19:28:41 9198640 3ef23181 [INFO Client 7080] : IronVanguard (Master at Arms) is now level 48",
            "2026/12/24 20:09:19 11636015 3ef23181 [INFO Client 7080] : PartyRanger (Amazon) is now level 46",
            "2026/12/24 20:10:00 11640000 3ef23181 [INFO Client 7080] : Entered area Town",
        ])
        self.assertEqual(
            client_log.parse_level_up_line(sample_log.splitlines()[1]),
            ("IronVanguard", "Master at Arms", 48),
        )
        self.assertIsNone(client_log.parse_level_up_line(sample_log.splitlines()[3]))

        with tempfile.TemporaryDirectory() as td:
            lp = Path(td) / "Client.txt"
            lp.write_text(sample_log, encoding="utf-8")
            chars = client_log.scan_recent_characters(lp)
            self.assertEqual(chars[0]["name"], "PartyRanger")
            self.assertEqual(chars[0]["level"], 46)
            self.assertEqual(chars[1]["name"], "IronVanguard")
            self.assertEqual(chars[1]["level"], 48)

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


class TestAuditFixesAndNewCoverage(unittest.TestCase):
    def test_cross_platform_clipboard_and_popup_import(self):
        import importlib
        import poe2advisor.clipboard as clip_mod
        import poe2advisor.popup as popup_mod
        importlib.reload(clip_mod)
        importlib.reload(popup_mod)
        pos = clip_mod.get_cursor_pos()
        self.assertIsInstance(pos, tuple)
        self.assertEqual(len(pos), 2)
        with mock.patch.object(clip_mod, "user32", None), \
             mock.patch.object(clip_mod, "kernel32", None), \
             mock.patch.object(popup_mod, "_user32", None):
            self.assertEqual(clip_mod.get_cursor_pos(), (100, 100))
            self.assertEqual(clip_mod.get_clipboard_text(), "")
            self.assertFalse(clip_mod.set_clipboard_text("hi"))
            popup_mod._make_no_activate(0)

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
                self.assertEqual(ser["version"], "0.7.3")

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

    def test_tree_trade_oauth_refresh_and_unfenced_json_fallback(self):
        import json
        from poe2advisor import tree as tree_mod

        tree_data = {
            "nodes": {
                "1": {"name": "Start", "classStartIndex": 0, "connections": [{"id": 2}]},
                "2": {"name": "Small Str", "stats": ["+10 to Strength"], "connections": [{"id": 3}]},
                "3": {"name": "Big Notable", "isNotable": True, "stats": ["+20% Damage"], "connections": [{"id": 4}]},
                "4": {"name": "Far Keystone", "isKeystone": True, "stats": ["Special"], "connections": []},
            }
        }
        t = tree_mod.Tree(tree_data)
        desc = t.describe([2, 3])
        self.assertEqual(desc["small"], 1)
        self.assertEqual([n.name for n in desc["notable"]], ["Big Notable"])
        nearby = t.nearby_unallocated([2], max_dist=3)
        self.assertEqual([(d, n.name) for d, n in nearby], [(1, "Big Notable"), (2, "Far Keystone")])

        # Trade helpers, level scaling, corrupt cache recovery, and run_search
        self.assertEqual(trade._norm("+#% to Fire Resistance"), "#% to fire resistance")
        ts_empty = trade.TradeSearch("Boots", "armour.boots", [], total=0)
        self.assertEqual(ts_empty.price_text, "—")
        ts_priced = trade.TradeSearch("Boots", "armour.boots", [], total=3, prices=[(2, "exalted"), (6, "exalted"), (10, "exalted")])
        self.assertEqual(ts_priced.price_text, "2–6 exalted")

        b_hi = pob.Build(level=82, class_name="Ranger", stats={"Life": "2000", "FireResist": "75", "ColdResist": "75", "LightningResist": "75"})
        a_hi = analysis.analyze(b_hi)
        boots_q = trade.slot_search(a_hi, "Boots")
        self.assertIsNotNone(boots_q)
        self.assertTrue(any(lbl == "move_speed" and mn == 30 for _sid, lbl, mn in boots_q.stats))

        with tempfile.TemporaryDirectory() as td:
            cache_d = Path(td)
            (cache_d / "trade_stats.json").write_text("{corrupt", encoding="utf-8")
            fake_stats = {"result": [{"id": "pseudo", "entries": [{"id": "pseudo.life", "text": "+# total maximum Life"}]}]}
            resp = mock.MagicMock(status_code=200)
            resp.json.return_value = fake_stats
            with mock.patch.object(trade, "cache_dir", return_value=cache_d), \
                 mock.patch.object(trade, "_stats_cache", None), \
                 mock.patch("requests.get", return_value=resp):
                found = trade.find_stat_id("+# total maximum Life")
                self.assertEqual(found[0], "pseudo.life")

        ts_run = trade.TradeSearch("Helmet", "armour.helmet", [("pseudo.life", "life", 50)], prices=[(99, "divine")], error="old")
        r_search = mock.MagicMock(status_code=200)
        r_search.json.return_value = {"id": "abc123", "total": 1, "result": ["id1"]}
        r_fetch = mock.MagicMock(status_code=200)
        r_fetch.json.return_value = {"result": [{"listing": {"price": {"amount": 5, "currency": "exalted"}}}]}
        with mock.patch.object(trade, "_request", side_effect=[r_search, r_fetch]):
            trade.run_search(ts_run, "Standard", 50, 10, "exalted")
        self.assertEqual(ts_run.error, "")
        self.assertEqual(ts_run.prices, [(5.0, "exalted")])
        self.assertIn("abc123", ts_run.url)

        # OAuth ensure_token refresh
        with tempfile.TemporaryDirectory() as td:
            cfg_p = Path(td) / "config.json"
            s = config.Settings(
                oauth_client_id="cid",
                oauth_access_token="old",
                oauth_refresh_token="rtok",
                oauth_token_expiry=0.0,
            )
            r_tok = mock.MagicMock(status_code=200)
            r_tok.json.return_value = {"access_token": "newtok", "refresh_token": "newrtok", "expires_in": 3600}
            with mock.patch.object(config, "_path", return_value=cfg_p), \
                 mock.patch("requests.post", return_value=r_tok):
                self.assertEqual(oauth.ensure_token(s), "newtok")
                self.assertEqual(s.oauth_refresh_token, "newrtok")

        # Unfenced trailing JSON fallback
        raw_nf = 'Some advice.\n{"goals": [{"priority": 1, "title": "Upgrade"}], "trade": []}'
        md_nf, tr_nf, g_nf = prompts.extract_structured_json(raw_nf)
        self.assertEqual(md_nf, "Some advice.")
        self.assertEqual(tr_nf, [])
        self.assertEqual(len(g_nf), 1)
        self.assertEqual(g_nf[0]["title"], "Upgrade")


class TestV04Features(unittest.TestCase):
    def _mock_stream_resp(self, lines, status_code=200, headers=None, raise_after=None):
        r = mock.MagicMock()
        r.status_code = status_code
        r.headers = headers or {}
        r.__enter__ = mock.MagicMock(return_value=r)
        r.__exit__ = mock.MagicMock(return_value=False)

        def _gen():
            for ln in lines:
                yield ln
            if raise_after is not None:
                raise raise_after

        r.iter_lines.side_effect = lambda decode_unicode=True: _gen()
        return r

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

    def test_updater_version_parsing_and_check(self):
        self.assertEqual(updater.parse_version("v0.4.1-beta"), (0, 4, 1))
        self.assertEqual(updater.parse_version("bad"), (0,))
        self.assertTrue(updater.is_newer("v0.4.0", "0.3.9"))
        self.assertTrue(updater.is_newer("v1.0", "0.9.9"))
        self.assertFalse(updater.is_newer("v0.4.0", "0.4.0"))
        self.assertFalse(updater.is_newer("v0.3.9", "0.4.0"))

        r_new = mock.MagicMock(status_code=200)
        r_new.json.return_value = {
            "tag_name": "v0.5.0",
            "html_url": "https://github.com/LipkeTiesto/poe2-advisor/releases/tag/v0.5.0",
            "assets": [
                {"name": "PoE2Advisor-Portable-v0.5.0.exe", "browser_download_url": "https://example.com/PoE2Advisor-Portable-v0.5.0.exe"},
                {"name": "PoE2Advisor-Setup-v0.5.0.exe", "browser_download_url": "https://example.com/PoE2Advisor-Setup-v0.5.0.exe"},
            ],
        }
        with mock.patch("requests.get", return_value=r_new):
            info = updater.check_latest_release(current_version="0.4.0")
        self.assertTrue(info["available"])
        self.assertEqual(info["latest"], "v0.5.0")
        self.assertEqual(info["download_url"], "https://example.com/PoE2Advisor-Setup-v0.5.0.exe")

        r_same = mock.MagicMock(status_code=200)
        r_same.json.return_value = {"tag_name": "v0.4.0", "html_url": "https://example.com", "assets": []}
        with mock.patch("requests.get", return_value=r_same):
            self.assertFalse(updater.check_latest_release(current_version="0.4.0")["available"])

        with mock.patch("requests.get", side_effect=RuntimeError("offline")):
            self.assertIsNone(updater.check_latest_release(current_version="0.4.0"))

        r_404 = mock.MagicMock(status_code=404)
        with mock.patch("requests.get", return_value=r_404):
            self.assertIsNone(updater.check_latest_release(current_version="0.4.0"))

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


AGNAR_TEXT = """Item Class: Two Hand Swords
Rarity: Unique
Agnar
Vampiric Longsword
--------
Physical Damage: 15-25
Critical Hit Chance: 10.01%
Attacks per Second: 1.25
--------
Requirements:
Level: 9
Str: 14
Dex: 11
--------
Item Level: 60
--------
Grants Skill: Level 19 Fangs of Agnar
--------
Leeches 8.08% of Physical Damage as Life
Hits with this Weapon have 3 to 5 Added Cold Damage per Player Level
+5.01% to Critical Hit Chance
+10% to Critical Damage Bonus
Hits with this Weapon Penetrate 50% Cold Resistance against Frozen Enemies
62% increased Immobilisation Buildup
Life Leech recovers based on your Cold damage as well as Physical damage
--------
"By Agnar's runes, we will rend man's Corruption from the very earth!"
"""


class TestItemExplainAndSmartCompare(unittest.TestCase):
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


class TestInAppUpdater(unittest.TestCase):
    def test_url_allowlist_and_sha256_helpers(self):
        self.assertTrue(updater.is_allowed_download_url(
            "https://github.com/LipkeTiesto/poe2-advisor/releases/download/v0.5.0/PoE2Advisor-Setup-v0.5.0.exe"
        ))
        self.assertTrue(updater.is_allowed_download_url(
            "https://objects.githubusercontent.com/some/path/PoE2Advisor-Setup-v0.5.0.exe"
        ))
        self.assertFalse(updater.is_allowed_download_url("http://github.com/a/b/c.exe"))
        self.assertFalse(updater.is_allowed_download_url("https://evil.example.com/PoE2Advisor-Setup-v0.5.0.exe"))
        self.assertFalse(updater.is_allowed_download_url("https://github.com/a/b/archive.zip"))

        digest = "a" * 64
        sums = f"{digest}  PoE2Advisor-Setup-v0.5.0.exe\n{'b' * 64} *Other.exe\n"
        self.assertEqual(updater.parse_sha256sums(sums, "PoE2Advisor-Setup-v0.5.0.exe"), digest)
        self.assertEqual(updater.parse_sha256sums(sums, "Other.exe"), "b" * 64)
        self.assertEqual(updater.parse_sha256sums(sums, "Missing.exe"), "")

    def test_check_metadata_download_verify_cache_and_mismatch(self):
        import hashlib
        import os

        payload = b"MZfake-installer-bytes"
        good_sha = hashlib.sha256(payload).hexdigest()
        rel_resp = mock.MagicMock(status_code=200)
        rel_resp.json.return_value = {
            "tag_name": "v0.5.0",
            "html_url": "https://github.com/LipkeTiesto/poe2-advisor/releases/tag/v0.5.0",
            "body": "Bug fixes and updater",
            "assets": [
                {
                    "name": "PoE2Advisor-Setup-v0.5.0.exe",
                    "size": len(payload),
                    "browser_download_url": "https://github.com/LipkeTiesto/poe2-advisor/releases/download/v0.5.0/PoE2Advisor-Setup-v0.5.0.exe",
                },
                {
                    "name": "SHA256SUMS.txt",
                    "size": 100,
                    "browser_download_url": "https://github.com/LipkeTiesto/poe2-advisor/releases/download/v0.5.0/SHA256SUMS.txt",
                },
            ],
        }
        with mock.patch("requests.get", return_value=rel_resp):
            info = updater.check_latest_release(current_version="0.4.0")
        self.assertEqual(info["asset_name"], "PoE2Advisor-Setup-v0.5.0.exe")
        self.assertEqual(info["asset_size"], len(payload))
        self.assertTrue(info["sha256_url"].endswith("SHA256SUMS.txt"))
        self.assertEqual(info["notes"], "Bug fixes and updater")
        self.assertTrue(info["is_installer"])

        def _make_stream(data: bytes):
            r = mock.MagicMock(status_code=200, headers={"Content-Length": str(len(data))})
            r.__enter__ = mock.MagicMock(return_value=r)
            r.__exit__ = mock.MagicMock(return_value=False)
            r.iter_content.return_value = [data[:10], data[10:]]
            return r

        sums_resp = mock.MagicMock(status_code=200, text=f"{good_sha}  PoE2Advisor-Setup-v0.5.0.exe\n")
        progress = []
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            with mock.patch("requests.get", side_effect=[sums_resp, _make_stream(payload)]):
                out = updater.download_installer(info, dest_dir=tdp, on_progress=lambda d, t: progress.append((d, t)))
            self.assertTrue(out.is_file())
            self.assertEqual(out.read_bytes(), payload)
            self.assertEqual(progress[-1], (len(payload), len(payload)))

            # Cached verified file reused without hitting stream download again
            with mock.patch("requests.get", return_value=sums_resp) as mp:
                out2 = updater.download_installer(info, dest_dir=tdp)
            self.assertEqual(out2, out)
            self.assertEqual(mp.call_count, 1)

            # SHA256 mismatch raises UpdateError and deletes .part file
            bad_dir = tdp / "bad"
            with mock.patch("requests.get", side_effect=[sums_resp, _make_stream(b"corrupted")]):
                with self.assertRaises(updater.UpdateError):
                    updater.download_installer(info, dest_dir=bad_dir)
            self.assertFalse((bad_dir / "PoE2Advisor-Setup-v0.5.0.exe.part").exists())
            self.assertFalse((bad_dir / "PoE2Advisor-Setup-v0.5.0.exe").exists())

            # launch_installer: raises on non-Windows, uses detached flags on Windows
            with mock.patch.object(updater.os, "name", "posix"):
                with self.assertRaises(updater.UpdateError):
                    updater.launch_installer(out)
            with mock.patch.object(updater.os, "name", "nt"), \
                 mock.patch.object(updater.subprocess, "Popen") as mp_pop:
                updater.launch_installer(out)
            self.assertEqual(
                mp_pop.call_args.args[0],
                [str(out), "/VERYSILENT", "/CLOSEAPPLICATIONS", "/NORESTART", f"/UPDATEPID={updater.os.getpid()}"],
            )
            self.assertEqual(mp_pop.call_args.kwargs["env"]["PYINSTALLER_RESET_ENVIRONMENT"], "1")
            self.assertTrue(mp_pop.call_args.kwargs["close_fds"])

        # Disallowed URL rejected immediately
        with self.assertRaises(updater.UpdateError):
            updater.download_installer({"download_url": "https://evil.example.com/setup.exe"})

    def test_bridge_check_updates_and_install_update(self):
        import time

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            fake_exe = tdp / "PoE2Advisor-Setup-v0.5.0.exe"
            fake_exe.write_bytes(b"MZ")
            with mock.patch.object(config, "_path", return_value=tdp / "c.json"), \
                 mock.patch.object(config, "manual_profile_path", return_value=tdp / "m.json"), \
                 mock.patch.object(config, "goals_path", return_value=tdp / "g.json"):
                br = app_api.Bridge(config.Settings(language="uk"))
                events = []
                br._emit = lambda kind, data=None: events.append((kind, data))

                # Unreachable GitHub returns structured error
                with mock.patch.object(updater, "check_latest_release", return_value=None):
                    err = br.check_updates()
                self.assertFalse(err["ok"])
                self.assertIn("error", err)

                info = {
                    "available": True,
                    "latest": "v0.5.0",
                    "current": "0.4.0",
                    "url": "https://github.com/LipkeTiesto/poe2-advisor/releases/tag/v0.5.0",
                    "download_url": "https://github.com/LipkeTiesto/poe2-advisor/releases/download/v0.5.0/PoE2Advisor-Setup-v0.5.0.exe",
                    "asset_name": "PoE2Advisor-Setup-v0.5.0.exe",
                    "asset_size": 2,
                    "sha256_url": "",
                    "notes": "New features",
                    "is_installer": True,
                }
                with mock.patch.object(updater, "check_latest_release", return_value=info):
                    res = br.check_updates()
                self.assertTrue(res["ok"])
                self.assertTrue(any(k == "update_available" for k, _ in events))

                # Non-Windows fallback opens browser
                with mock.patch.object(app_api.os, "name", "posix"), \
                     mock.patch.object(app_api.webbrowser, "open") as mp_wb:
                    fb = br.install_update()
                self.assertTrue(fb["ok"])
                self.assertTrue(fb["opened_browser"])
                mp_wb.assert_called_once_with(info["url"])

                # Windows flow downloads, launches, emits progress & ready, and schedules exit
                events.clear()
                with mock.patch.object(app_api.os, "name", "nt"), \
                     mock.patch.object(updater, "download_installer", return_value=fake_exe), \
                     mock.patch.object(updater, "launch_installer") as mp_launch, \
                     mock.patch.object(br, "_exit_for_update") as mp_exit:
                    inst = br.install_update()
                    self.assertTrue(inst["ok"])
                    self.assertTrue(inst["started"])
                    for _ in range(40):
                        if any(k == "update_ready" for k, _ in events):
                            break
                        time.sleep(0.05)
                    self.assertTrue(any(k == "update_progress" for k, _ in events))
                    self.assertTrue(any(k == "update_ready" for k, _ in events))
                    mp_launch.assert_called_once_with(fake_exe)
                    time.sleep(2.2)
                    mp_exit.assert_called_once()


class TestV052ReliabilityAndUX(unittest.TestCase):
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

    def test_updater_fail_closed_sha256_and_cleanup(self):
        import hashlib

        payload = b"MZnew-installer"
        good_sha = hashlib.sha256(payload).hexdigest()
        base_info = {
            "download_url": "https://github.com/LipkeTiesto/poe2-advisor/releases/download/v0.5.2/PoE2Advisor-Setup-v0.5.2.exe",
            "asset_name": "PoE2Advisor-Setup-v0.5.2.exe",
            "asset_size": len(payload),
            "sha256_url": "https://github.com/LipkeTiesto/poe2-advisor/releases/download/v0.5.2/SHA256SUMS.txt",
        }
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            # Missing sha256_url fails closed by default
            no_sha_info = dict(base_info, sha256_url="")
            with self.assertRaises(updater.UpdateError):
                updater.download_installer(no_sha_info, dest_dir=tdp)

            # Unreachable SHA256SUMS.txt (404) fails closed
            r404 = mock.MagicMock(status_code=404, text="")
            with mock.patch("requests.get", return_value=r404):
                with self.assertRaises(updater.UpdateError):
                    updater.download_installer(base_info, dest_dir=tdp)

            # Verified download cleans older cached installers and stale .part files
            old_exe = tdp / "PoE2Advisor-Setup-v0.5.0.exe"
            old_part = tdp / "PoE2Advisor-Setup-v0.5.1.exe.part"
            keep_unrelated = tdp / "notes.txt"
            old_exe.write_bytes(b"old")
            old_part.write_bytes(b"part")
            keep_unrelated.write_text("keep", encoding="utf-8")

            sums_resp = mock.MagicMock(status_code=200, text=f"{good_sha}  PoE2Advisor-Setup-v0.5.2.exe\n")
            stream_resp = mock.MagicMock(status_code=200, headers={"Content-Length": str(len(payload))})
            stream_resp.__enter__ = mock.MagicMock(return_value=stream_resp)
            stream_resp.__exit__ = mock.MagicMock(return_value=False)
            stream_resp.iter_content.return_value = [payload]
            with mock.patch("requests.get", side_effect=[sums_resp, stream_resp]):
                out = updater.download_installer(base_info, dest_dir=tdp)
            self.assertTrue(out.exists())
            self.assertFalse(old_exe.exists())
            self.assertFalse(old_part.exists())
            self.assertTrue(keep_unrelated.exists())

    def test_popup_multimonitor_pos_and_update_price_queue(self):
        from poe2advisor import popup

        # Primary monitor (0, 0, 1920, 1040)
        self.assertEqual(popup.compute_toast_pos(100, 100, 300, 200, (0, 0, 1920, 1040)), (118, 118))
        # Clamp near right/bottom edge
        self.assertEqual(popup.compute_toast_pos(1900, 1000, 300, 200, (0, 0, 1920, 1040)), (1608, 828))
        # Secondary monitor to the LEFT of primary (negative X)
        self.assertEqual(popup.compute_toast_pos(-500, 200, 300, 200, (-1920, 0, 0, 1040)), (-482, 218))
        # Clamp on left monitor near its left/top edge
        self.assertEqual(popup.compute_toast_pos(-1950, -30, 300, 200, (-1920, 0, 0, 1040)), (-1912, 8))
        # Secondary monitor to the RIGHT of primary
        self.assertEqual(popup.compute_toast_pos(2500, 300, 300, 200, (1920, 0, 3840, 1040)), (2518, 318))

        toast = popup.CompareToast()
        toast._started = True
        toast.update_price(42, "💰 5–8 exalted (12)", "#d9b468")
        kind, payload = toast._q.get_nowait()
        self.assertEqual(kind, "price")
        self.assertEqual(payload["token"], 42)
        self.assertIn("5–8 exalted", payload["price_line"])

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

    def test_single_instance_mutex_guard(self):
        import importlib
        import main as main_mod

        importlib.reload(main_mod)
        fake_k32 = mock.MagicMock()
        fake_u32 = mock.MagicMock()
        fake_windll = mock.MagicMock(kernel32=fake_k32, user32=fake_u32)

        # First instance succeeds (GetLastError == 0)
        fake_k32.CreateMutexW.return_value = 1234
        fake_k32.GetLastError.return_value = 0
        with mock.patch.object(main_mod.ctypes, "windll", fake_windll, create=True):
            self.assertTrue(main_mod._acquire_single_instance("Local\\TestMutex"))
            self.assertEqual(main_mod._SINGLE_INSTANCE_HANDLE, 1234)
            main_mod._release_single_instance()
            self.assertIsNone(main_mod._SINGLE_INSTANCE_HANDLE)

        # Second instance detects ERROR_ALREADY_EXISTS (183) and focuses existing window
        fake_k32.CreateMutexW.return_value = 5678
        fake_k32.GetLastError.return_value = 183
        fake_u32.FindWindowW.return_value = 999
        with mock.patch.object(main_mod.ctypes, "windll", fake_windll, create=True):
            self.assertFalse(main_mod._acquire_single_instance("Local\\TestMutex"))
            fake_k32.CloseHandle.assert_called_with(5678)
            fake_u32.SetForegroundWindow.assert_called_once_with(999)


class TestResAfterAndPool(unittest.TestCase):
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

    def test_popup_shows_localized_slot(self):
        text = "Item Class: Helmets\nRarity: Rare\nGrim Crown\nIron Greathelm\n--------\nItem Level: 70\n--------\n+48 to maximum Life"
        with tempfile.TemporaryDirectory() as td, \
             mock.patch.object(config, "_path", return_value=Path(td) / "c.json"), \
             mock.patch.object(config, "manual_profile_path", return_value=Path(td) / "m.json"):
            for lang, slot in (("en", "Helmet"), ("uk", "Шолом")):
                br = app_api.Bridge(config.Settings(language=lang, watch_clipboard=True, show_popup=True, auto_price_check=False))
                br._analysis = self._analysis()
                br._toast = mock.Mock()
                br._on_clipboard_change(text)
                self.assertEqual(br._toast.show_comparison.call_args.args[1], slot)


class TestV06Features(unittest.TestCase):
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
        now_iso = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=15)).isoformat().replace("+00:00", "Z")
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

    def test_passive_tree_schema_coords_path_stats_and_bridge(self):
        raw_tree = {
            "constants": {
                "orbitRadii": [0, 80, 160],
                "orbitAnglesByOrbit": [[0.0], [0.0, 1.57079632679, 3.14159265359], [0.0]],
            },
            "classes": [
                {"name": "Warrior", "ascendancies": [{"name": "Titan"}]},
            ],
            # 1-indexed JSON array (groups[gid - 1])
            "groups": [
                {"x": 100.0, "y": 200.0, "nodes": ["1", "2", "3", "4"]},
            ],
            "nodes": {
                "1": {"name": "Warrior Start", "classesStart": ["Warrior"], "group": 1, "orbit": 0, "orbitIndex": 0, "out": ["2"]},
                "2": {"name": "Strength Node", "stats": ["+10 to Strength"], "group": 1, "orbit": 1, "orbitIndex": 0, "out": ["3"]},
                "3": {"name": "Strength Two", "stats": ["+10 to Strength"], "group": 1, "orbit": 1, "orbitIndex": 1, "out": ["4"]},
                "4": {"name": "Titan's Might", "isNotable": True, "stats": ["20% increased Melee Damage"], "group": 1, "orbit": 1, "orbitIndex": 2, "out": []},
            },
        }
        t = tree.Tree(raw_tree)
        t.version = "1_0"
        self.assertEqual(t.class_start_node("Warrior"), 1)
        self.assertAlmostEqual(t.nodes[1].x, 100.0, places=1)
        self.assertAlmostEqual(t.nodes[1].y, 200.0, places=1)
        # orbit 1, angle pi/2 -> x = 100 + 80 = 180, y = 200
        self.assertAlmostEqual(t.nodes[3].x, 180.0, places=1)
        self.assertAlmostEqual(t.nodes[3].y, 200.0, places=1)

        path = t.shortest_path([], 4, class_name="Warrior")
        self.assertEqual(path, [2, 3, 4])
        hits = t.search("titan")
        self.assertEqual([n.id for n in hits], [4])
        stat_sum = t.summarize_stats([2, 3, 4])
        texts = [s["text"] for s in stat_sum]
        self.assertIn("+20 to Strength", texts)
        self.assertIn("20% increased Melee Damage", texts)
        payload = t.to_canvas_payload()
        self.assertEqual(len(payload["nodes"]), 4)
        self.assertTrue(payload["edges"])

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            with mock.patch.object(config, "_path", return_value=tdp / "c.json"), \
                 mock.patch.object(config, "manual_profile_path", return_value=tdp / "m.json"), \
                 mock.patch.object(config, "goals_path", return_value=tdp / "g.json"), \
                 mock.patch.object(config, "chat_path", return_value=tdp / "ch.json"), \
                 mock.patch.object(tree, "load", return_value=t):
                br = app_api.Bridge(config.Settings())
                br.update_manual_meta({"class_name": "Warrior"})
                got = br.get_passive_tree()
                self.assertTrue(got["ok"])
                self.assertEqual(got["allocated"], [])
                toggled = br.toggle_passive_node(4, True)
                self.assertTrue(toggled["ok"])
                self.assertEqual(toggled["allocated"], [2, 3, 4])
                self.assertEqual(br._manual.nodes, [2, 3, 4])
                self.assertIn("Titan's Might", [n["name"] for n in toggled["analysis"]["tree"]["notables"]])
                p_txt = prompts.build_context(br._analysis, 10, "exalted", "Standard")
                self.assertIn("Titan's Might", p_txt)
                # Direct toggle off removes just node 4
                off = br.toggle_passive_node(4, False)
                self.assertEqual(off["allocated"], [2, 3])
                cleared = br.set_passive_nodes([], "Warrior", "Titan")
                self.assertEqual(cleared["allocated"], [])
                self.assertEqual(br._manual.ascendancy, "Titan")

    def test_passive_tree_real_poe2_arcs_filtering_and_switchable(self):
        raw_tree = {
            "constants": {
                "orbitRadii": [0, 100, 200],
                "orbitAnglesByOrbit": [[0.0], [0.0, 1.57079632679, 3.14159265359], [0.0]],
            },
            "classes": [
                {
                    "name": "Witch",
                    "ascendancies": [
                        {"name": "Lich", "replaceBy": "Abyssal Lich", "background": {"x": -1000, "y": -1000}},
                        {"name": "Abyssal Lich", "replace": "Lich", "background": {"x": -1000, "y": -1000}},
                    ],
                },
                {
                    "name": "Sorceress",
                    "ascendancies": [
                        {"name": "Stormweaver", "background": {"x": 1000, "y": -1000}},
                    ],
                },
            ],
            "groups": [
                {"x": 0.0, "y": 0.0, "nodes": ["1", "2", "3", "4", "5", "6"]},
                {"x": 300.0, "y": 0.0, "nodes": ["7", "8"]},
            ],
            "nodes": {
                "1": {"name": "Witch/Sorc Hub", "classesStart": ["Witch", "Sorceress"], "group": 1, "orbit": 0, "orbitIndex": 0, "connections": [{"id": 2}]},
                "2": {
                    "name": "Arcane Base",
                    "stats": ["10% increased Spell Damage"],
                    "isSwitchable": True,
                    "options": {
                        "Witch": {"name": "Dark Pact", "stats": ["+12 to Intelligence"]},
                        "Sorceress": {"name": "Elemental Surge", "stats": ["15% increased Elemental Damage"]},
                    },
                    "group": 1, "orbit": 1, "orbitIndex": 0,
                    "connections": [{"id": 3, "orbit": 1}, {"id": 4, "orbit": 0}, {"id": 10, "orbit": 0}],
                },
                "3": {
                    "name": "Opposite Arc Node",
                    "stats": ["+5 to Energy Shield"],
                    "group": 1, "orbit": 1, "orbitIndex": 1,
                    "connections": [{"id": 20, "orbit": 0}, {"id": 21, "orbit": 0}, {"id": 22, "orbit": 0}],
                },
                # Same group, same orbit, orbit=0 -> group-centered circular arc
                "4": {"name": "Group Arc Node", "isNotable": True, "stats": ["10% increased Cast Speed"], "group": 1, "orbit": 1, "orbitIndex": 2, "connections": []},
                # Opposite-sign directed orbit arcs sharing endpoints (separate pair 7 <-> 8 vs 7 <-> 9)
                "7": {"name": "Orb Pos A", "stats": [], "group": 2, "orbit": 1, "orbitIndex": 0, "connections": [{"id": 8, "orbit": 1}]},
                "8": {"name": "Orb Pos B", "stats": [], "group": 2, "orbit": 1, "orbitIndex": 1, "connections": []},
                "9": {"name": "Orb Neg A", "stats": [], "x": 300.0, "y": -100.0, "connections": [{"id": 11, "orbit": -1}]},
                "11": {"name": "Orb Neg B", "stats": [], "x": 400.0, "y": 0.0, "connections": []},
                # Decorative wheel-center icon — must be dropped completely
                "10": {"name": "Lightning Mastery", "isOnlyImage": True, "group": 1, "orbit": 0, "orbitIndex": 0, "connections": [{"id": 4}]},
                # Hidden permanent nodes (must remain in t.nodes, hidden from canvas/search/nearby/default BFS)
                "20": {"name": "Hidden Constraint", "isNotable": True, "unlockConstraint": {"nodes": [999]}, "stats": ["+50 to Life"], "x": 150.0, "y": 0.0, "connections": [{"id": 23}]},
                "21": {"name": "Hidden Quest", "isNotable": True, "isQuestReward": True, "stats": ["+10% to Fire Resistance"], "x": 160.0, "y": 10.0, "connections": []},
                "22": {"name": "Hidden Sinister", "isJewelSocket": True, "sinister": True, "x": 170.0, "y": 20.0, "connections": []},
                "23": {"name": "Blocked Target", "isNotable": True, "stats": ["+5% to Crit"], "x": 220.0, "y": 0.0, "connections": []},
                # Lineless DeliriumAnoint node (like Paragon 20686) — must be marked hidden
                "20686": {
                    "name": "Paragon",
                    "isNotable": True,
                    "stringId": "DeliriumAnoint_Paragon",
                    "nodeOverlay": {"unalloc": "anointpassiveskillscreenframelargenormal.dds"},
                    "stats": ["+5% to Quality of all Skills", "+5 to all Attributes"],
                    "x": 4.3, "y": 2597.5,
                    "connections": [],
                },
                # Abyssal Lich switchable node with omitted name/stats inheriting base values
                "30": {
                    "name": "Lich Core",
                    "isNotable": True,
                    "ascendancyName": "Lich",
                    "stats": ["+20 to Spirit"],
                    "isSwitchable": True,
                    "options": {"Abyssal Lich": {"ascendancyName": "Abyssal Lich"}},
                    "x": -1000.0, "y": -1000.0,
                    "connections": [],
                },
                # isMultipleChoiceVariant + variantRequirement nodes
                "40": {
                    "name": "War Style",
                    "isNotable": True,
                    "ascendancyName": "Lich",
                    "isMultipleChoiceVariant": True,
                    "stats": ["Select a style"],
                    "options": [
                        {"effectId": 101, "name": "Redblade", "stats": ["+15% to Fire Resistance"]},
                        {"effectId": 102, "name": "Brinerot", "stats": ["+15% to Lightning Resistance"]},
                    ],
                    "x": -900.0, "y": -900.0,
                    "connections": [],
                },
                "41": {
                    "name": "Warband Placeholder",
                    "isNotable": True,
                    "ascendancyName": "Lich",
                    "variantRequirement": {"nodeId": 40},
                    "stats": ["Select a style first"],
                    "x": -850.0, "y": -900.0,
                    "connections": [],
                },
                "42": {
                    "name": "Redblade Bonus",
                    "isNotable": True,
                    "ascendancyName": "Lich",
                    "variantRequirement": {"nodeId": 40, "effectId": 101},
                    "stats": ["+25% to Fire Damage"],
                    "x": -800.0, "y": -900.0,
                    "connections": [],
                },
            },
        }
        t = tree.Tree(raw_tree)
        # isOnlyImage completely removed
        self.assertNotIn(10, t.nodes)
        self.assertTrue(all(10 not in (e[0], e[1]) for e in t.connectors))
        # Permanent hidden nodes (quest, sinister, lineless anoint) kept in self.nodes but flagged hidden=True
        for hid in (21, 22, 20686):
            self.assertIn(hid, t.nodes)
            self.assertTrue(t.nodes[hid].hidden)
        # Dynamic unlockConstraint node stays non-hidden in self.nodes, gated by unlock_nodes
        self.assertIn(20, t.nodes)
        self.assertFalse(t.nodes[20].hidden)
        self.assertEqual(t.nodes[20].unlock_nodes, [999])
        # classesStart hub omitted from connectors, retained in adj & class_starts
        self.assertTrue(all(1 not in (e[0], e[1]) for e in t.connectors))
        self.assertIn(2, t.adj[1])
        self.assertEqual(len(t.class_starts), 1)
        self.assertEqual(t.class_starts[0]["id"], 1)
        self.assertEqual(t.class_starts[0]["linked"], [2])

        # Verify canvas payload hides permanent hidden nodes & exposes unlock_reqs/variant_reqs/variant_opts
        payload = t.to_canvas_payload()
        payload_ids = {n[0] for n in payload["nodes"]}
        for hid in (10, 21, 22, 20686):
            self.assertNotIn(hid, payload_ids)
        self.assertIn(20, payload_ids)
        self.assertEqual(payload["unlock_reqs"]["20"], [999])
        self.assertEqual(payload["variant_reqs"]["41"], [40, None])
        self.assertEqual(payload["variant_reqs"]["42"], [40, 101])
        self.assertEqual(len(payload["variant_opts"]["40"]), 2)
        self.assertIn("2", payload["switch_opts"])
        self.assertEqual(payload["switch_opts"]["2"]["Witch"], ["Dark Pact", ["+12 to Intelligence"]])
        self.assertEqual(len(payload["ascendancies"]), 3)

        # Verify curved connectors:
        edge_map = {(e[0], e[1]): e for e in payload["edges"]}
        self.assertIn((2, 4), edge_map)
        self.assertEqual(len(edge_map[(2, 4)]), 7)
        self.assertAlmostEqual(edge_map[(2, 4)][2], 0.0, places=1)
        self.assertAlmostEqual(edge_map[(2, 4)][3], 0.0, places=1)
        e_pos = edge_map[(7, 8)]
        e_neg = edge_map[(9, 11)]
        self.assertEqual(len(e_pos), 7)
        self.assertEqual(len(e_neg), 7)
        self.assertNotAlmostEqual(e_pos[2] - 300.0, e_neg[2] - 300.0, places=1)
        self.assertNotAlmostEqual(e_pos[3], e_neg[3], places=1)

        # Verify locked/hidden nodes excluded from search, nearby_unallocated, and shortest_path traversal
        self.assertEqual(t.search("Paragon"), [])
        self.assertEqual(t.search("Hidden"), [])
        near_ids = [n.id for _d, n in t.nearby_unallocated([3], max_dist=3)]
        for hid in (20, 21, 22, 23, 20686):
            self.assertNotIn(hid, near_ids)
        # Node 23 is only reachable via locked node 20 -> unreachable by BFS, falls back to [23]
        self.assertEqual(t.shortest_path([3], 23, class_name="Witch"), [23])

        # Verify variantRequirement visibility toggles cleanly when parent variant is selected
        self.assertTrue(t.is_variant_visible(t.nodes[41], {40}, {}))
        self.assertFalse(t.is_variant_visible(t.nodes[42], {40}, {}))
        self.assertFalse(t.is_variant_visible(t.nodes[41], {40}, {40: 101}))
        self.assertTrue(t.is_variant_visible(t.nodes[42], {40}, {40: 101}))
        self.assertEqual([n.id for n in t.search("redblade")], [40])
        self.assertEqual([n.id for n in t.search("Redblade Bonus", allocated=[40], node_variants={40: 101})], [42])

        # Verify isSwitchable overrides + Abyssal Lich fallback to base node
        self.assertEqual(t.resolve_node(t.nodes[2], class_name="Witch"), ("Dark Pact", ["+12 to Intelligence"]))
        self.assertEqual(t.resolve_node(t.nodes[2], class_name="Sorceress"), ("Elemental Surge", ["15% increased Elemental Damage"]))
        self.assertEqual(t.resolve_node(t.nodes[30], ascendancy="Abyssal Lich"), ("Lich Core", ["+20 to Spirit"]))
        self.assertEqual([n.id for n in t.search("dark pact", class_name="Witch")], [2])
        self.assertEqual(t.search("dark pact", class_name="Sorceress"), [])
        witch_stats = [s["text"] for s in t.summarize_stats([2], class_name="Witch")]
        sorc_stats = [s["text"] for s in t.summarize_stats([2], class_name="Sorceress")]
        self.assertIn("+12 to Intelligence", witch_stats)
        self.assertIn("15% increased Elemental Damage", sorc_stats)

    def test_passive_tree_variants_unlock_and_ai_context_visibility(self):
        import time

        xml = SAMPLE_XML.replace(
            '<Spec treeVersion="1_0" nodes="4,11578"/>',
            '<Spec treeVersion="1_0" nodes="2,51"><Overrides><VariantOverride nodeId="51" effectId="1002"/></Overrides></Spec>',
        )
        pb = pob.parse(xml)
        self.assertEqual(pb.node_variants, {51: 1002})

        raw_tree = {
            "constants": {"orbitRadii": [0, 80], "orbitAnglesByOrbit": [[0.0], [0.0, 1.57079632679]]},
            "classes": [{"name": "Warrior", "ascendancies": [{"name": "Titan"}]}],
            "groups": [
                {"x": 0.0, "y": 0.0, "nodes": ["1", "2"]},
                {"x": -1000.0, "y": 1000.0, "nodes": ["50", "51", "52"]},
            ],
            "nodes": {
                "1": {"name": "Warrior Start", "classesStart": ["Warrior"], "group": 1, "orbit": 0, "orbitIndex": 0, "connections": [{"id": 2}]},
                "2": {
                    "name": "Base Might",
                    "isNotable": True,
                    "isSwitchable": True,
                    "options": {"Warrior": {"name": "Brute Might", "stats": ["+15 to Strength"]}},
                    "stats": ["+5 to Strength"],
                    "group": 1, "orbit": 1, "orbitIndex": 0,
                    "connections": [],
                },
                "50": {"name": "Titan", "isAscendancyStart": True, "ascendancyName": "Titan", "group": 2, "orbit": 0, "orbitIndex": 0, "connections": [{"id": 51}]},
                "51": {
                    "name": "Titan Choice",
                    "isNotable": True,
                    "ascendancyName": "Titan",
                    "isMultipleChoiceVariant": True,
                    "stats": ["Select a blessing"],
                    "options": [
                        {"effectId": 1001, "name": "Choice Alpha", "stats": ["+20 to Armour"]},
                        {"effectId": 1002, "name": "Choice Beta", "stats": ["+30 to Life"]},
                    ],
                    "group": 2, "orbit": 1, "orbitIndex": 0,
                    "connections": [{"id": 52}],
                },
                "52": {
                    "name": "Alpha Child",
                    "isNotable": True,
                    "ascendancyName": "Titan",
                    "variantRequirement": {"nodeId": 51, "effectId": 1001},
                    "stats": ["+10% to Fire Resistance"],
                    "group": 2, "orbit": 1, "orbitIndex": 1,
                    "connections": [],
                },
            },
        }
        t = tree.Tree(raw_tree)
        t.version = "1_0"

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            with mock.patch.object(config, "_path", return_value=tdp / "c.json"), \
                 mock.patch.object(config, "manual_profile_path", return_value=tdp / "m.json"), \
                 mock.patch.object(config, "goals_path", return_value=tdp / "g.json"), \
                 mock.patch.object(config, "chat_path", return_value=tdp / "ch.json"), \
                 mock.patch.object(tree, "load", return_value=t):
                br = app_api.Bridge(config.Settings(language="en", provider="gemini", api_keys={"gemini": "k"}))
                br.set_passive_nodes([], "Warrior", "Titan")
                # Allocate 51 via toggle -> defaults to first variant (1001)
                tog = br.toggle_passive_node(51, True)
                self.assertTrue(tog["ok"])
                self.assertEqual(br._manual.node_variants, {51: 1001})
                # Allocate child 52 belonging to 1001
                br.toggle_passive_node(52, False)
                self.assertIn(52, br._manual.nodes)
                # Switching 51 to 1002 drops child 52 and persists on ManualCharacter
                sw = br.set_passive_variant(51, 1002)
                self.assertTrue(sw["ok"])
                self.assertEqual(br._manual.node_variants, {51: 1002})
                self.assertNotIn(52, br._manual.nodes)
                self.assertIn("Choice Beta", [n["name"] for n in sw["analysis"]["tree"]["ascendancy"]])

                # Verify full context emitted for AI Advice
                br.toggle_passive_node(2, False)
                ctx = prompts.build_context(br._analysis, 10, "exalted", "Standard")
                self.assertIn("Brute Might", ctx)
                self.assertIn("Choice Beta", ctx)
                self.assertIn("+30 to Life", ctx)
                self.assertIn("Total passive tree bonuses:", ctx)
                self.assertIn("+15 to Strength", ctx)

                # Verify legacy chat thread with _chat_char_snap=None receives full passive delta
                br._chat_history = [{"role": "assistant", "content": "Old reply."}]
                br._chat_char_snap = None
                seen = {}
                events = []
                br._emit = lambda kind, data=None: events.append((kind, data))

                def _ok_chat(_s, _sys, msgs, **_kw):
                    seen["msgs"] = msgs
                    return "Got your passives!"

                with mock.patch.object(llm, "chat", side_effect=_ok_chat):
                    br.send_chat("Check my tree?")
                    for _ in range(40):
                        if any(k == "chat_done" for k, _ in events):
                            break
                        time.sleep(0.03)
                sent = seen["msgs"][-1]["content"]
                self.assertIn("[Character updated since last message]", sent)
                self.assertIn("Brute Might", sent)
                self.assertIn("Choice Beta", sent)
                self.assertIn("+15 to Strength", sent)

    def test_class_ascendancy_auto_normalization_and_choice_groups(self):
        import json

        # 1. Canonical normalization across all PoE2 cases
        self.assertEqual(tree.normalize_class_ascendancy("Titan", ""), ("Warrior", "Titan"))
        self.assertEqual(tree.normalize_class_ascendancy("Master at Arms", ""), ("Duelist", "Master at Arms"))
        self.assertEqual(tree.normalize_class_ascendancy("stormweaver", ""), ("Sorceress", "Stormweaver"))
        self.assertEqual(tree.normalize_class_ascendancy("", "Infernalist"), ("Witch", "Infernalist"))
        self.assertEqual(tree.normalize_class_ascendancy("Witch", "Witch"), ("Witch", ""))
        self.assertEqual(tree.normalize_class_ascendancy("CustomClass", ""), ("CustomClass", ""))

        # 2. Duplicate-name variant disambiguation (Target: Cadigan's Forge pattern)
        dup_opts = [
            {"effect_id": 1, "name": "Target: Cadigan's Forge", "stats": ["Shared mod", "Grants Skill: Leylines"]},
            {"effect_id": 2, "name": "Target: Cadigan's Forge", "stats": ["Shared mod", "Grants Skill: Remnants of Kalguur"]},
        ]
        self.assertEqual(tree.format_variant_option_label(dup_opts[0], dup_opts), "Target: Cadigan's Forge — Leylines")
        self.assertEqual(tree.format_variant_option_label(dup_opts[1], dup_opts), "Target: Cadigan's Forge — Remnants of Kalguur")

        # 3. Client.txt scan, legacy manual.load() repair, screenshot merge normalization
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            lp = tdp / "Client.txt"
            lp.write_text(
                "2026/12/26 12:00:00 100 abc [INFO Client 1] : AscHero (Titan) is now level 62\n",
                encoding="utf-8",
            )
            recent = client_log.scan_recent_characters(lp)
            self.assertEqual(recent[0]["class_name"], "Warrior")
            self.assertEqual(recent[0]["ascendancy"], "Titan")
            self.assertEqual(recent[0]["raw_class"], "Titan")

            legacy_path = tdp / "manual.json"
            legacy_path.write_text(
                json.dumps({"name": "AscHero", "level": 40, "class_name": "Titan", "ascendancy": ""}),
                encoding="utf-8",
            )
            loaded = manual.load(legacy_path)
            self.assertEqual(loaded.class_name, "Warrior")
            self.assertEqual(loaded.ascendancy, "Titan")

            mc = manual.ManualCharacter()
            manual.merge_extracted(mc, {"class_name": "Stormweaver", "level": 55})
            self.assertEqual(mc.class_name, "Sorceress")
            self.assertEqual(mc.ascendancy, "Stormweaver")

            # 4. Bridge level-up upgrades Warrior -> Titan, and get_init_state auto-syncs from Client.txt
            raw_tree = {
                "constants": {"orbitRadii": [0, 80], "orbitAnglesByOrbit": [[0.0], [0.0, 1.5708, 3.1416]]},
                "classes": [{"name": "Warrior", "ascendancies": [{"name": "Titan", "background": {"x": -1000.0, "y": 1000.0}}]}],
                "groups": [
                    {"x": 0.0, "y": 0.0, "nodes": ["1"]},
                    {"x": -1000.0, "y": 1000.0, "nodes": ["50", "60", "61", "62"]},
                ],
                "nodes": {
                    "1": {"name": "Warrior Start", "classesStart": ["Warrior"], "group": 1, "orbit": 0, "orbitIndex": 0, "connections": []},
                    "50": {"name": "Titan", "isAscendancyStart": True, "ascendancyName": "Titan", "group": 2, "orbit": 0, "orbitIndex": 0, "connections": [{"id": 60}]},
                    "60": {"name": "Combat Choice Hub", "isNotable": True, "isMultipleChoice": True, "ascendancyName": "Titan", "group": 2, "orbit": 1, "orbitIndex": 0, "connections": [{"id": 61}, {"id": 62}]},
                    "61": {"name": "Option One", "isNotable": True, "isMultipleChoiceOption": True, "ascendancyName": "Titan", "stats": ["+10 to Strength"], "group": 2, "orbit": 1, "orbitIndex": 1, "connections": []},
                    "62": {"name": "Option Two", "isNotable": True, "isMultipleChoiceOption": True, "ascendancyName": "Titan", "stats": ["+10 to Dexterity"], "group": 2, "orbit": 1, "orbitIndex": 2, "connections": []},
                },
            }
            t = tree.Tree(raw_tree)
            t.version = "1_0"
            self.assertEqual(tree.normalize_class_ascendancy("", "", tree=t, nodes=[61]), ("Warrior", "Titan"))
            payload = t.to_canvas_payload()
            self.assertEqual(payload["choice_groups"]["60"], [61, 62])

            m_path = tdp / "m.json"
            m_path.write_text(
                json.dumps({"name": "AscHero", "level": 50, "class_name": "Warrior", "ascendancy": ""}),
                encoding="utf-8",
            )
            with mock.patch.object(config, "_path", return_value=tdp / "c.json"), \
                 mock.patch.object(config, "manual_profile_path", return_value=m_path), \
                 mock.patch.object(config, "goals_path", return_value=tdp / "g.json"), \
                 mock.patch.object(config, "chat_path", return_value=tdp / "ch.json"), \
                 mock.patch.object(tree, "load", return_value=t):
                br = app_api.Bridge(config.Settings(language="en", watch_client_log=True, client_log_path=str(lp)))
                # get_init_state auto-syncs Titan & Lv 62 from Client.txt
                br.get_init_state()
                self.assertEqual(br._manual.class_name, "Warrior")
                self.assertEqual(br._manual.ascendancy, "Titan")
                self.assertEqual(br._manual.level, 62)

                # _on_client_level_up upgrades class-only character to ascendancy
                br.apply_client_character("NewWarrior", "Warrior", 62)
                self.assertEqual(br._manual.ascendancy, "")
                br._on_client_level_up("NewWarrior", "Titan", 63)
                self.assertEqual(br._manual.class_name, "Warrior")
                self.assertEqual(br._manual.ascendancy, "Titan")
                self.assertEqual(br._manual.level, 63)

                # isMultipleChoice mutual exclusion & parent-removal cascade
                br.toggle_passive_node(61, True)
                self.assertIn(60, br._manual.nodes)
                self.assertIn(61, br._manual.nodes)
                br.toggle_passive_node(62, True)
                self.assertIn(60, br._manual.nodes)
                self.assertIn(62, br._manual.nodes)
                self.assertNotIn(61, br._manual.nodes)
                br.toggle_passive_node(60, False)
                self.assertNotIn(60, br._manual.nodes)
                self.assertNotIn(62, br._manual.nodes)

    def test_ai_passive_route_planner_and_persistence(self):
        from poe2advisor import app_api, config, llm, manual, profiles, prompts, tree

        raw_tree = {
            "constants": {"orbitRadii": [0, 80, 160], "orbitAnglesByOrbit": [[0.0], [0.0, 1.5708, 3.1416], [0.0, 1.5708]]},
            "classes": [{"name": "Warrior", "ascendancies": [{"name": "Titan", "background": {"x": -1000.0, "y": 1000.0}}]}],
            "groups": [
                {"x": 1600.0, "y": 0.0, "nodes": ["1", "2", "3", "4"]},
                {"x": -1000.0, "y": 1000.0, "nodes": ["50", "51", "52", "53", "54"]},
            ],
            "nodes": {
                "1": {"name": "Warrior Start", "classesStart": ["Warrior"], "group": 1, "orbit": 0, "orbitIndex": 0, "connections": [{"id": 2}]},
                "2": {"name": "Might Path", "stats": ["+10 to Strength"], "group": 1, "orbit": 1, "orbitIndex": 0, "connections": [{"id": 3}]},
                "3": {"name": "Heavy Strikes", "isNotable": True, "stats": ["+20% Melee Damage"], "group": 1, "orbit": 1, "orbitIndex": 1, "connections": [{"id": 4}]},
                "4": {"name": "Giant's Blood", "isKeystone": True, "stats": ["Wield Two-Handed Weapons in one hand"], "group": 1, "orbit": 2, "orbitIndex": 0, "connections": []},
                "50": {"name": "Titan", "isAscendancyStart": True, "ascendancyName": "Titan", "group": 2, "orbit": 0, "orbitIndex": 0, "connections": [{"id": 51}, {"id": 53}]},
                "51": {"name": "Titan Travel", "ascendancyName": "Titan", "stats": ["+15 to Armour"], "group": 2, "orbit": 1, "orbitIndex": 0, "connections": [{"id": 52}]},
                "52": {
                    "name": "Lessons in War",
                    "isNotable": True,
                    "ascendancyName": "Titan",
                    "isMultipleChoiceVariant": True,
                    "stats": ["Select a lesson"],
                    "options": [
                        {"effectId": 901, "name": "Hulking Form", "stats": ["50% increased effect of Small Passives"]},
                        {"effectId": 902, "name": "Crushing Impacts", "stats": ["Your Hits are Crushing Blows"]},
                    ],
                    "group": 2, "orbit": 2, "orbitIndex": 0, "connections": [],
                },
                "53": {"name": "Slam Travel", "ascendancyName": "Titan", "stats": ["+10% Slam Damage"], "group": 2, "orbit": 1, "orbitIndex": 2, "connections": [{"id": 54}]},
                "54": {"name": "Earthbreaker", "isNotable": True, "ascendancyName": "Titan", "stats": ["Aftershocks deal 30% more Damage"], "group": 2, "orbit": 2, "orbitIndex": 1, "connections": []},
            },
        }
        t = tree.Tree(raw_tree)
        t.version = "1_0"

        # shortest_path_with_seed from class start hub & ascendancy start
        seed_main, path_main = t.shortest_path_with_seed([], 4, class_name="Warrior", ascendancy="Titan")
        self.assertEqual(seed_main, 1)
        self.assertEqual(path_main, [2, 3, 4])
        seed_asc, path_asc = t.shortest_path_with_seed([], 52, class_name="Warrior", ascendancy="Titan")
        self.assertEqual(seed_asc, 50)
        self.assertEqual(path_asc, [51, 52])
        # Multi-arm ascendancy branching: with Branch A (51, 52) allocated, Branch B routes from start node 50
        seed_b2, path_b2 = t.shortest_path_with_seed([51, 52], 54, class_name="Warrior", ascendancy="Titan")
        self.assertEqual(seed_b2, 50)
        self.assertEqual(path_b2, [53, 54])

        # Starter-seeded nearby_unallocated & available_ascendancy_nodes on empty tree
        near = t.nearby_unallocated([], class_name="Warrior", ascendancy="Titan")
        self.assertTrue(any(n.name == "Heavy Strikes" for _d, n in near))
        asc_avail = t.available_ascendancy_nodes([], ascendancy="Titan", class_name="Warrior")
        self.assertEqual([n.name for _d, n in asc_avail], ["Earthbreaker", "Lessons in War"])

        # extract_structured_all & backwards-compatible extract_structured_json
        reply = (
            "## 3. Passive tree\nTake Heavy Strikes and Giant's Blood.\n"
            '```json\n{"goals":[{"priority":1,"category":"passives","title":"Take GB"}],'
            '"trade":[{"slot":"Helmet","stats":[{"text":"+# total maximum Life","min":50}]}],'
            '"passives":[{"name":"Heavy Strikes","priority":1,"reason":"DPS"},'
            '{"name":"Giant\'s Blood","priority":2,"reason":"2H+Shield"},'
            '{"name":"Crushing Impacts","priority":3,"reason":"Stun"}]}\n```'
        )
        md, tr_sp, g_sp, p_sp = prompts.extract_structured_all(reply)
        self.assertNotIn("```json", md)
        self.assertEqual(len(tr_sp), 1)
        self.assertEqual(len(g_sp), 1)
        self.assertEqual([x["name"] for x in p_sp], ["Heavy Strikes", "Giant's Blood", "Crushing Impacts"])
        md2, tr2, g2 = prompts.extract_structured_json(reply)
        self.assertEqual(md2, md)
        self.assertEqual(len(tr2), 1)
        self.assertEqual(len(g2), 1)

        # Sequential plan_recommendations avoids repeating travel nodes & matches variant option name
        plan = t.plan_recommendations(p_sp, [], class_name="Warrior", ascendancy="Titan")
        self.assertEqual(len(plan), 3)
        self.assertEqual(plan[0]["path"], [2, 3])
        self.assertEqual(plan[0]["edges"], [[1, 2], [2, 3]])
        self.assertEqual(plan[1]["path"], [4])
        self.assertEqual(plan[1]["edges"], [[3, 4]])
        self.assertEqual(plan[2]["id"], 52)
        self.assertEqual(plan[2]["variant_effect_id"], 902)
        self.assertEqual(plan[2]["variant_name"], "Crushing Impacts")
        self.assertEqual(plan[2]["path"], [51, 52])
        self.assertEqual(plan[2]["edges"], [[50, 51], [51, 52]])
        # Sequential multi-arm Ascendancy route from Branch A -> Branch B
        plan_multi = t.plan_recommendations(
            [
                {"name": "Crushing Impacts", "priority": 1},
                {"name": "Earthbreaker", "priority": 2},
            ],
            [],
            class_name="Warrior",
            ascendancy="Titan",
        )
        self.assertEqual(plan_multi[1]["seed_id"], 50)
        self.assertEqual(plan_multi[1]["points"], 2)
        self.assertEqual(plan_multi[1]["edges"], [[50, 53], [53, 54]])
        self.assertEqual(len(plan_multi[1]["edges"]), plan_multi[1]["points"])

        # Markdown fallback ignores already-allocated nodes
        fb = t.extract_passives_from_markdown(
            "## 3. Passive tree\nGrab Heavy Strikes first, then Giant's Blood.",
            allocated=[3],
            class_name="Warrior",
            ascendancy="Titan",
        )
        self.assertEqual([x["name"] for x in fb], ["Giant's Blood"])

        # Bridge persistence, live re-resolution on allocate, and clear_ai_passives
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            c_p = tdp / "config.json"
            m_p = tdp / "manual.json"
            g_p = tdp / "goals.json"
            ch_p = tdp / "chat.json"
            with mock.patch.object(config, "_path", return_value=c_p), \
                 mock.patch.object(config, "manual_profile_path", return_value=m_p), \
                 mock.patch.object(config, "goals_path", return_value=g_p), \
                 mock.patch.object(config, "chat_path", return_value=ch_p), \
                 mock.patch.object(tree, "load", return_value=t):
                manual.save(manual.ManualCharacter(name="RouteHero", class_name="Warrior", ascendancy="Titan", level=60), m_p)
                profiles.save_chat(ch_p, [{"role": "user", "content": "hi"}], True, "hi", ai_passives=p_sp)
                br = app_api.Bridge(config.Settings(language="en", provider="ollama"))
                init_state = br.get_init_state()
                self.assertEqual(len(init_state["ai_passives"]), 3)
                self.assertFalse(init_state["ai_passives"][0]["allocated"])

                tog = br.toggle_passive_node(3, True)
                self.assertTrue(tog["ok"])
                self.assertTrue(tog["ai_passives"][0]["allocated"])
                self.assertFalse(tog["ai_passives"][1]["allocated"])
                self.assertEqual(tog["ai_passives"][1]["edges"], [[3, 4]])

                # send_chat updates ai_passives from markdown fallback when no JSON block
                events = []
                br._emit = lambda ev, data=None: events.append((ev, data))
                with mock.patch.object(llm, "chat", return_value="## 3. Passive tree\nConsider taking Hulking Form next."):
                    res_chat = br.send_chat("What ascendancy node?")
                    self.assertTrue(res_chat["ok"])
                    import time as _t
                    for _ in range(50):
                        if any(ev == "chat_done" for ev, _ in events):
                            break
                        _t.sleep(0.02)
                done_ev = next((d for ev, d in events if ev == "chat_done"), None)
                self.assertIsNotNone(done_ev)
                self.assertEqual(done_ev["ai_passives"][0]["variant_effect_id"], 901)

                # Persisted across reload & cleared cleanly
                reloaded = profiles.load_chat(ch_p)
                self.assertEqual(len(reloaded["ai_passives"]), 1)
                clr = br.clear_ai_passives()
                self.assertEqual(clr["ai_passives"], [])
                self.assertEqual(profiles.load_chat(ch_p)["ai_passives"], [])


class TestCoreReliability(unittest.TestCase):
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

    def test_analysis_keeps_available_ascendancy_nodes(self):
        t = mock.MagicMock()
        t.describe.return_value = {"keystone": [], "ascendancy": [], "notable": [], "small": 0, "jewel": 0}
        t.summarize_stats.return_value = t.nearby_unallocated.return_value = []
        t.available_ascendancy_nodes.return_value = [(1, "node")]
        with mock.patch.object(analysis.tree_mod, "load", return_value=t):
            a = analysis.analyze(pob.Build(level=50, class_name="Warrior", nodes=[1]))
        self.assertEqual(a.asc_available, [(1, "node")])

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

    def test_client_log_waits_for_the_whole_line(self):
        import time

        with tempfile.TemporaryDirectory() as td:
            log, seen = Path(td) / "Client.txt", []
            log.write_bytes(b"old\n")
            w = client_log.ClientLogWatcher(log, lambda *a: seen.append(a), interval=0.02)
            w.start()
            try:
                with log.open("ab", buffering=0) as f:
                    f.write(b"2026/12/26 [INFO Client 1] : Hero (Titan) is now le")
                    time.sleep(0.1)
                    f.write(b"vel 42\r\n")
                for _ in range(100):
                    if seen:
                        break
                    time.sleep(0.02)
            finally:
                w.stop()
                w._thread.join(2)
        self.assertEqual(seen, [("Hero", "Titan", 42)])

    def test_clipboard_repeat_copy_is_reported_again(self):
        seen = []
        w = clipboard.ClipboardWatcher(seen.append)
        w._last_seq = 0
        seqs, clock = iter([1, 2, 3]), iter([10.0, 10.2, 15.0])

        def _seq():
            n = next(seqs)
            if n == 3:
                w.stop()
            return n

        with mock.patch.object(clipboard, "user32") as u32, \
             mock.patch.object(clipboard, "get_clipboard_text", return_value="item"), \
             mock.patch.object(clipboard, "time") as tm:
            u32.GetClipboardSequenceNumber.side_effect = _seq
            tm.monotonic.side_effect = lambda: next(clock)
            w._run()
        self.assertEqual(seen, ["item", "item"])  # the double write at 10.2 is one Ctrl+C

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

    @unittest.skipUnless(sys.platform == "win32", "needs a Windows desktop")
    def test_toast_survives_bad_payload_and_stops_its_thread(self):
        import time

        from poe2advisor.popup import CompareToast

        toast = CompareToast()
        toast.start()
        toast._q.put(("toast", {}))
        toast._q.put(("price", {}))
        for _ in range(100):
            if toast._q.empty():
                break
            time.sleep(0.05)
        time.sleep(0.2)
        toast._q.put(("price", {}))
        time.sleep(0.4)
        self.assertTrue(toast._q.empty())
        toast.stop()
        self.assertFalse(toast._thread.is_alive())


class TestV073CompanionUX(unittest.TestCase):
    def test_settings_v073_roundtrip_and_overlay_clamping(self):
        import json

        with tempfile.TemporaryDirectory() as td:
            cfg_p = Path(td) / "config.json"
            with mock.patch.object(config, "_path", return_value=cfg_p):
                s = config.Settings(
                    minimize_to_tray=False,
                    start_with_windows=True,
                    hotkey_toggle_window="Ctrl+Alt+W",
                    hotkey_toggle_overlay="F9",
                    hotkey_dismiss_esc=False,
                    toast_duration_sec=15.5,
                    toast_placement="top-right",
                    toast_font_scale=1.25,
                    toast_opacity=0.8,
                )
                config.save(s)
                loaded = config.load()
                self.assertFalse(loaded.minimize_to_tray)
                self.assertTrue(loaded.start_with_windows)
                self.assertEqual(loaded.hotkey_toggle_window, "Ctrl+Alt+W")
                self.assertEqual(loaded.hotkey_toggle_overlay, "F9")
                self.assertFalse(loaded.hotkey_dismiss_esc)
                self.assertEqual(loaded.toast_duration_sec, 15.5)
                self.assertEqual(loaded.toast_placement, "top-right")
                self.assertEqual(loaded.toast_font_scale, 1.25)
                self.assertEqual(loaded.toast_opacity, 0.8)

                # Out-of-range values and bool-as-float must be clamped/rejected safely
                cfg_p.write_text(
                    json.dumps({
                        "toast_duration_sec": 999,
                        "toast_placement": "middle-nowhere",
                        "toast_font_scale": 0.1,
                        "toast_opacity": True,
                    }),
                    encoding="utf-8",
                )
                clamped = config.load()
                self.assertEqual(clamped.toast_duration_sec, 30.0)
                self.assertEqual(clamped.toast_placement, "cursor")
                self.assertEqual(clamped.toast_font_scale, 0.8)
                self.assertEqual(clamped.toast_opacity, 0.95)

    def test_hotkeys_parse_normalize_validation_and_manager(self):
        import queue
        import threading
        from poe2advisor import hotkeys

        self.assertIsNone(hotkeys.parse_hotkey(""))
        self.assertIsNone(hotkeys.parse_hotkey("   "))
        self.assertEqual(hotkeys.normalize_hotkey("shift+alt+p"), "Alt+Shift+P")
        self.assertEqual(hotkeys.normalize_hotkey("control+win+space"), "Ctrl+Win+Space")
        self.assertEqual(hotkeys.normalize_hotkey("f8"), "F8")
        mods, vk, canon = hotkeys.parse_hotkey("Alt+Shift+P")
        self.assertEqual(canon, "Alt+Shift+P")
        self.assertEqual(mods, hotkeys.MOD_ALT | hotkeys.MOD_SHIFT | hotkeys.MOD_NOREPEAT)
        self.assertEqual(vk, ord("P"))

        with self.assertRaises(ValueError) as ctx_mod:
            hotkeys.parse_hotkey("P")
        self.assertEqual(str(ctx_mod.exception), "modifier_required")
        for bad_esc in ("Esc", "Escape", "Ctrl+Esc"):
            with self.assertRaises(ValueError) as ctx_esc:
                hotkeys.parse_hotkey(bad_esc)
            self.assertEqual(str(ctx_esc.exception), "esc_reserved")
        with self.assertRaises(ValueError):
            hotkeys.parse_hotkey("Alt+NoSuchKey")

        # Fake Win32 message queue to exercise HotkeyManager registration, conflict, dispatch, and stop
        msg_q: queue.Queue = queue.Queue()
        fired = threading.Event()
        registered: list[tuple[int, int, int]] = []
        unregistered: list[int] = []

        class _FakeUser32:
            def PeekMessageW(self, *_args):
                return 0

            def PostThreadMessageW(self, _tid, msg, wparam=0, lparam=0):
                msg_q.put((msg, wparam, lparam))
                return 1

            def GetMessageW(self, msg_ptr, *_args):
                msg_id, wp, lp = msg_q.get(timeout=3.0)
                if msg_id == hotkeys.WM_QUIT:
                    return 0
                m = ctypes.cast(msg_ptr, ctypes.POINTER(hotkeys._MSG)).contents
                m.message = msg_id
                m.wParam = wp
                m.lParam = lp
                return 1

            def RegisterHotKey(self, _hwnd, hk_id, mods_val, vk_val):
                # Force conflict on Alt+Shift+O
                if vk_val == ord("O"):
                    return 0
                registered.append((hk_id, mods_val, vk_val))
                return 1

            def UnregisterHotKey(self, _hwnd, hk_id):
                unregistered.append(hk_id)
                return 1

        class _FakeKernel32:
            def GetCurrentThreadId(self):
                return 42

        import ctypes

        mgr = hotkeys.HotkeyManager(user32=_FakeUser32(), kernel32=_FakeKernel32())
        mgr.start()
        try:
            st = mgr.update({
                "toggle_window": ("Alt+Shift+P", fired.set),
                "toggle_overlay": ("Alt+Shift+O", lambda: None),
                "unused": ("", lambda: None),
            })
            self.assertEqual(st, {
                "toggle_window": "registered",
                "toggle_overlay": "conflict",
                "unused": "disabled",
            })
            self.assertEqual(len(registered), 1)
            msg_q.put((hotkeys.WM_HOTKEY, registered[0][0], 0))
            self.assertTrue(fired.wait(timeout=2.0))
        finally:
            mgr.stop()
        self.assertIn(registered[0][0], unregistered)

    def test_tray_startup_registry_and_labels(self):
        from poe2advisor import tray

        frozen_cmd = tray.startup_command(executable="/opt/PoE2Advisor.exe", frozen=True)
        self.assertTrue(frozen_cmd.endswith(' --minimized'))
        self.assertIn("PoE2Advisor.exe", frozen_cmd)

        src_cmd = tray.startup_command(executable="/usr/bin/python3", frozen=False, main_script=Path("main.py"))
        self.assertTrue(src_cmd.endswith(' --minimized'))
        self.assertIn("main.py", src_cmd)

        store: dict[str, str] = {}

        class _FakeKey:
            def __enter__(self):
                return self

            def __exit__(self, *_a):
                return False

        class _FakeWinReg:
            HKEY_CURRENT_USER = 1
            KEY_READ = 2
            KEY_SET_VALUE = 4
            REG_SZ = 1

            def OpenKey(self, _hive, _path, _res, _access):
                return _FakeKey()

            def CreateKey(self, _hive, _path):
                return _FakeKey()

            def QueryValueEx(self, _key, name):
                if name not in store:
                    raise FileNotFoundError(name)
                return store[name], self.REG_SZ

            def SetValueEx(self, _key, name, _res, _typ, val):
                store[name] = val

            def DeleteValue(self, _key, name):
                if name not in store:
                    raise FileNotFoundError(name)
                del store[name]

        reg = _FakeWinReg()
        self.assertFalse(tray.get_start_with_windows(winreg_mod=reg))
        self.assertTrue(tray.set_start_with_windows(True, command='"C:\\App.exe" --minimized', winreg_mod=reg))
        self.assertTrue(tray.get_start_with_windows(winreg_mod=reg))
        self.assertEqual(store[tray.RUN_VALUE_NAME], '"C:\\App.exe" --minimized')
        self.assertTrue(tray.set_start_with_windows(False, winreg_mod=reg))
        self.assertFalse(tray.get_start_with_windows(winreg_mod=reg))
        # Deleting an already-missing value must succeed cleanly
        self.assertTrue(tray.set_start_with_windows(False, winreg_mod=reg))

        uk_vis = tray.tray_labels("uk", window_visible=True)
        uk_hid = tray.tray_labels("uk", window_visible=False)
        en_vis = tray.tray_labels("en", window_visible=True)
        en_hid = tray.tray_labels("en", window_visible=False)
        self.assertNotEqual(uk_vis["toggle_window"], uk_hid["toggle_window"])
        self.assertNotEqual(en_vis["toggle_window"], en_hid["toggle_window"])
        self.assertEqual(en_vis["exit"], "Exit")
        self.assertEqual(uk_vis["exit"], "Вихід")

    def test_popup_corners_scale_opacity_config_hide_and_esc(self):
        from poe2advisor import popup

        primary = (0, 0, 1920, 1040)
        left_mon = (-1920, 0, 0, 1040)
        self.assertEqual(popup.compute_toast_pos(500, 500, 300, 200, primary, placement="top-left"), (16, 16))
        self.assertEqual(popup.compute_toast_pos(500, 500, 300, 200, primary, placement="top-right"), (1604, 16))
        self.assertEqual(popup.compute_toast_pos(500, 500, 300, 200, primary, placement="bottom-left"), (16, 824))
        self.assertEqual(popup.compute_toast_pos(500, 500, 300, 200, primary, placement="bottom-right"), (1604, 824))
        self.assertEqual(popup.compute_toast_pos(-500, 500, 300, 200, left_mon, placement="top-left"), (-1904, 16))
        self.assertEqual(popup.compute_toast_pos(-500, 500, 300, 200, left_mon, placement="bottom-right"), (-316, 824))

        self.assertEqual(popup.scaled_font_size(10, 0.5), 8)
        self.assertEqual(popup.scaled_font_size(10, 1.0), 10)
        self.assertEqual(popup.scaled_font_size(10, 2.0), 16)

        toast = popup.CompareToast()
        toast._started = True
        toast.configure(duration_sec=12.0, placement="top-right", font_scale=1.3, opacity=0.75, dismiss_esc=False)
        kind, cfg = toast._q.get_nowait()
        self.assertEqual(kind, "config")
        self.assertEqual(cfg["duration_ms"], 12000)
        self.assertEqual(cfg["placement"], "top-right")
        self.assertEqual(cfg["font_scale"], 1.3)
        self.assertEqual(cfg["opacity"], 0.75)
        self.assertFalse(cfg["dismiss_esc"])

        toast.show_comparison(
            "Helm", "Helmet", "Upgrade", "#5b9a62", [],
            style_override={"placement": "bottom-left", "font_scale": 1.1, "opacity": 0.6},
        )
        kind, payload = toast._q.get_nowait()
        self.assertEqual(kind, "toast")
        self.assertEqual(payload["duration_ms"], 12000)
        self.assertEqual(payload["style_override"]["placement"], "bottom-left")

        toast.hide()
        self.assertEqual(toast._q.get_nowait()[0], "hide")

        # Edge-triggered Escape polling ignores keys already held when toast opens
        seq = iter([0x8000, 0x8000, 0x0000, 0x8001, 0x8000])
        fake_u32 = mock.MagicMock()
        fake_u32.GetAsyncKeyState.side_effect = lambda _vk: next(seq)
        st = {"esc_down": False}
        popup._prime_escape_state(st, user32_mod=fake_u32)
        self.assertFalse(popup._poll_escape_pressed(st, user32_mod=fake_u32))  # still held
        self.assertFalse(popup._poll_escape_pressed(st, user32_mod=fake_u32))  # released
        self.assertTrue(popup._poll_escape_pressed(st, user32_mod=fake_u32))   # fresh press
        self.assertFalse(popup._poll_escape_pressed(st, user32_mod=fake_u32))  # held again

    def test_bridge_tray_minimize_hotkeys_and_preview_toast(self):
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            with mock.patch.object(config, "_path", return_value=tdp / "c.json"), \
                 mock.patch.object(config, "manual_profile_path", return_value=tdp / "m.json"), \
                 mock.patch.object(config, "goals_path", return_value=tdp / "g.json"), \
                 mock.patch.object(config, "chat_path", return_value=tdp / "ch.json"), \
                 mock.patch.object(app_api.tray_mod, "set_start_with_windows", return_value=True) as mp_reg:
                br = app_api.Bridge(config.Settings(language="en", minimize_to_tray=True, show_popup=True))
                events = []
                br._emit = lambda kind, data=None: events.append((kind, data))
                fake_win = mock.MagicMock()
                fake_win.native = None
                fake_tray = mock.MagicMock(is_running=True)
                fake_toast = mock.MagicMock()
                br._win = fake_win
                br._toast = fake_toast
                br._attach_tray(fake_tray)

                # With active tray + minimize_to_tray=True, close/minimize hide to tray
                self.assertFalse(br._handle_window_closing())
                fake_win.hide.assert_called_once()
                self.assertTrue(br.win_close()["minimized_to_tray"])
                self.assertTrue(br.win_minimize()["minimized_to_tray"])
                fake_tray.notify_minimized.assert_called_once()
                fake_win.destroy.assert_not_called()

                # Toggle overlay hotkey disables overlay, hides toast, syncs tray, emits events
                br._toggle_overlay_shortcut()
                self.assertFalse(br._s.show_popup)
                fake_toast.hide.assert_called_once()
                self.assertTrue(any(k == "settings_updated" and d["show_popup"] is False for k, d in events))
                self.assertTrue(any(k == "tray_notice" for k, _ in events))

                # Invalid or duplicate hotkeys rejected without mutating saved state
                bad_res = br.save_settings({"hotkey_toggle_window": "P"})
                self.assertFalse(bad_res["ok"])
                self.assertEqual(br._s.hotkey_toggle_window, "Alt+Shift+P")
                dup_res = br.save_settings({"hotkey_toggle_window": "Alt+Shift+O"})
                self.assertFalse(dup_res["ok"])
                self.assertEqual(br._s.hotkey_toggle_window, "Alt+Shift+P")

                # Valid save updates startup registry and configures toast
                ok_res = br.save_settings({
                    "start_with_windows": True,
                    "hotkey_toggle_window": "shift+ctrl+k",
                    "toast_placement": "bottom-left",
                    "toast_duration_sec": 14,
                    "toast_font_scale": 1.25,
                    "toast_opacity": 0.85,
                })
                self.assertTrue(ok_res["ok"])
                self.assertEqual(br._s.hotkey_toggle_window, "Ctrl+Shift+K")
                mp_reg.assert_called_once_with(True)
                fake_toast.configure.assert_called()

                # preview_toast sends style_override without mutating saved config
                prev = br.preview_toast({"placement": "top-left", "duration_sec": 5, "font_scale": 1.4, "opacity": 0.7})
                self.assertTrue(prev["ok"])
                self.assertEqual(br._s.toast_placement, "bottom-left")
                ov = fake_toast.show_comparison.call_args.kwargs["style_override"]
                self.assertEqual(ov["placement"], "top-left")
                self.assertEqual(ov["font_scale"], 1.4)
                self.assertEqual(ov["opacity"], 0.7)

                # _exit_for_update and _quit_app always bypass minimize-to-tray
                br._exit_for_update()
                self.assertTrue(br._allow_close)
                fake_win.destroy.assert_called_once()

                fake_win.destroy.reset_mock()
                br._allow_close = False
                br._s.minimize_to_tray = False
                self.assertTrue(br._handle_window_closing())
                self.assertFalse(br.win_close()["minimized_to_tray"])
                fake_win.destroy.assert_called_once()


if __name__ == "__main__":
    unittest.main()
