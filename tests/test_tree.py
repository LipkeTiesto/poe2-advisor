"""Tests for Passive Skill Tree schema, arcs, variants, and AI route planner."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from poe2advisor import (
    analysis,
    app_api,
    client_log,
    config,
    llm,
    manual,
    oauth,
    pob,
    profiles,
    prompts,
    trade,
    tree,
)
from tests.helpers import (
    SAMPLE_XML,
)


class TestTree(unittest.TestCase):
    def test_tree_trade_oauth_refresh_and_unfenced_json_fallback(self):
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
        from poe2advisor import app_api, config, llm, manual, prompts, tree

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
