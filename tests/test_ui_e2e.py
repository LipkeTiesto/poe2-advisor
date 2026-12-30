"""Headless Playwright E2E tests for the PoE2 Advisor WebView UI."""
from __future__ import annotations

import functools
import http.server
import json
import os
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from poe2advisor import analysis as analysis_mod
from poe2advisor import app_api, config, msix, pob
from poe2advisor import tree as tree_mod

try:
    from playwright.sync_api import sync_playwright
    _HAS_PLAYWRIGHT = True
except ImportError:
    sync_playwright = None
    _HAS_PLAYWRIGHT = False

_REQUIRE_PW = os.environ.get("CI_REQUIRE_PLAYWRIGHT") == "1"


# Lowest card edge of every column of the visible two-column layout
_COLUMN_BOTTOMS = """() => [...document.querySelector('.view.active .dashboard').children].map((col) =>
  Math.max(...[col, ...col.querySelectorAll('.card, .item-card')].filter((e) => e.matches('.card, .item-card') && e.offsetHeight)
    .map((e) => e.getBoundingClientRect().bottom)))"""


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


class _FakeWindow:
    def __init__(self):
        self.events: list[str] = []
        self._lock = threading.Lock()
        self.next_dialog_result = None

    def evaluate_js(self, script: str):
        with self._lock:
            self.events.append(script)

    def create_file_dialog(self, dialog_type=10, directory="", allow_multiple=False, save_filename="", file_types=()):
        res = self.next_dialog_result
        self.next_dialog_result = None
        return res

    def minimize(self):
        pass

    def maximize(self):
        pass

    def restore(self):
        pass

    def destroy(self):
        pass


@unittest.skipUnless(_HAS_PLAYWRIGHT or _REQUIRE_PW, "Playwright not installed")
class TestWebUIE2E(unittest.TestCase):
    def test_v04_ui_end_to_end(self):
        if not _HAS_PLAYWRIGHT:
            self.fail("CI_REQUIRE_PLAYWRIGHT=1 but playwright is not installed")

        web_dir = Path(__file__).resolve().parent.parent / "poe2advisor" / "web"
        handler = functools.partial(_QuietHandler, directory=str(web_dir))
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        port = server.server_address[1]
        srv_thread = threading.Thread(target=server.serve_forever, daemon=True)
        srv_thread.start()

        console_errors: list[str] = []
        page_errors: list[str] = []

        try:
            with tempfile.TemporaryDirectory() as td:
                tdp = Path(td)
                cfg_p = tdp / "config.json"
                man_p = tdp / "manual.json"
                goals_p = tdp / "goals.json"
                chat_p = tdp / "chat.json"
                with mock.patch.object(config, "_path", return_value=cfg_p), \
                     mock.patch.object(config, "manual_profile_path", return_value=man_p), \
                     mock.patch.object(config, "goals_path", return_value=goals_p), \
                     mock.patch.object(config, "chat_path", return_value=chat_p):
                    s = config.Settings(
                        language="uk",
                        provider="gemini",
                        api_keys={"gemini": "AIzaE2ESecret123456"},
                    )
                    config.save(s)
                    br = app_api.Bridge(s)
                    br._win = _FakeWindow()

                    # Pre-populate a goal with Boots slot for Trade highlight test
                    br.add_goal("Upgrade boots", "gear", 1)
                    with br._lock:
                        br._goals[0].slot = "Boots"
                        br._save_goals()

                    with sync_playwright() as p:
                        browser = p.chromium.launch(headless=True)
                        page = browser.new_page(viewport={"width": 1280, "height": 800})
                        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                        page.on("pageerror", lambda err: page_errors.append(str(err)))

                        def _py_call(method: str, args: list):
                            if method.startswith("_") or not hasattr(br, method):
                                return {"ok": False, "error": f"Unknown API: {method}"}
                            fn = getattr(br, method)
                            return fn(*(args or []))

                        page.expose_function("__pyCall", _py_call)
                        page.add_init_script("""
                            window.pywebview = {
                                api: new Proxy({}, {
                                    get: (_, prop) => (...args) => window.__pyCall(String(prop), args)
                                })
                            };
                        """)

                        page.goto(f"http://127.0.0.1:{port}/index.html", wait_until="domcontentloaded")
                        page.evaluate("window.dispatchEvent(new Event('pywebviewready'));")
                        page.wait_for_function("document.documentElement.dataset.appReady === '1'")
                        page.wait_for_selector("#app-ver")

                        def emit(ev_type: str, data):
                            payload = json.dumps({"type": ev_type, "data": data}, ensure_ascii=True)
                            page.evaluate(f"window.onAppEvent && window.onAppEvent({payload});")

                        # 1. Version badge + update pill opens Settings update box + check/progress UI
                        self.assertEqual(page.locator("#app-ver").inner_text().strip(), "v0.8.1")
                        self.assertTrue(page.locator("#btn-update-pill").is_hidden())
                        emit("update_available", {
                            "available": True,
                            "latest": "v9.9.9",
                            "current": "0.8.1",
                            "url": "https://github.com/LipkeTiesto/poe2-advisor/releases/tag/v9.9.9",
                            "notes": "Updater release notes",
                            "is_installer": True,
                        })
                        self.assertTrue(page.locator("#btn-update-pill").is_visible())
                        self.assertIn("v9.9.9", page.locator("#btn-update-pill").inner_text())
                        page.click("#btn-update-pill")
                        page.wait_for_selector("#settings-modal:not([hidden])")
                        self.assertTrue(page.locator("#update-box").is_visible())
                        self.assertTrue(page.locator("#btn-install-update").is_visible())
                        self.assertIn("Updater release notes", page.locator("#s-update-notes").inner_text())
                        with mock.patch.object(br, "check_updates", return_value={
                            "ok": True,
                            "update_info": {
                                "available": True,
                                "latest": "v9.9.9",
                                "current": "0.8.1",
                                "url": "https://github.com/LipkeTiesto/poe2-advisor/releases/tag/v9.9.9",
                                "is_installer": True,
                            },
                        }):
                            page.click("#btn-check-updates")
                            page.wait_for_function("document.querySelector('#s-update-status').textContent.includes('v9.9.9')")
                        emit("update_progress", {"stage": "downloading", "downloaded": 50, "total": 100, "percent": 50})
                        self.assertTrue(page.locator("#s-update-progress").is_visible())
                        self.assertIn("50%", page.locator("#s-update-status").inner_text())
                        self.assertEqual(page.locator("#s-update-progress-fill").evaluate("el => el.style.width"), "50%")
                        emit("update_error", {"error": "Cancelled"})
                        page.keyboard.press("Escape")
                        self.assertTrue(page.locator("#settings-modal").is_hidden())

                        # 2. Settings modal: masked key, Esc, backdrop, uk<->en preserving key, Clear, auto_price_check
                        page.click("#btn-open-settings")
                        page.wait_for_selector("#settings-modal:not([hidden])")
                        self.assertTrue(page.locator("#settings-modal .ggg-notice").is_visible())
                        self.assertNotIn("AIzaE2ESecret123456", page.locator("#s-key").get_attribute("placeholder") or "")
                        page.keyboard.press("Escape")
                        self.assertTrue(page.locator("#settings-modal").is_hidden())

                        page.click("#btn-open-settings")
                        page.wait_for_selector("#settings-modal:not([hidden])")
                        page.mouse.click(5, 5)
                        self.assertTrue(page.locator("#settings-modal").is_hidden())

                        page.click("#btn-open-settings")
                        page.wait_for_selector("#settings-modal:not([hidden])")
                        page.select_option("#s-lang", "en")
                        page.check("#s-auto-price")
                        page.click("#btn-save-settings")
                        page.wait_for_selector("#settings-modal", state="hidden")
                        self.assertEqual(br._s.language, "en")
                        self.assertTrue(br._s.auto_price_check)
                        self.assertEqual(br._s.api_keys.get("gemini"), "AIzaE2ESecret123456")

                        page.click("#btn-open-settings")
                        page.wait_for_selector("#settings-modal:not([hidden])")
                        self.assertTrue(page.locator("#s-auto-price").is_checked())
                        page.click("#btn-clear-key")
                        page.select_option("#s-lang", "uk")
                        page.click("#btn-save-settings")
                        page.wait_for_selector("#settings-modal", state="hidden")
                        self.assertNotIn("gemini", br._s.api_keys)
                        self.assertEqual(br._s.language, "uk")

                        # 2b. v0.7.3 System Tray, Global Hotkeys & Overlay Customization
                        page.click("#btn-open-settings")
                        page.wait_for_selector("#settings-modal:not([hidden])")
                        for sel in (
                            "#s-minimize-tray", "#s-start-windows", "#s-hk-window", "#s-hk-overlay",
                            "#s-hk-esc", "#s-toast-placement", "#s-toast-duration", "#s-toast-scale",
                            "#s-toast-opacity", "#btn-preview-overlay",
                        ):
                            self.assertEqual(page.locator(sel).count(), 1)
                        self.assertTrue(page.locator("#s-minimize-tray").is_checked())
                        self.assertFalse(page.locator("#s-start-windows").is_checked())
                        self.assertEqual(page.locator("#s-hk-window").input_value(), "Alt+Shift+P")
                        self.assertEqual(page.locator("#s-hk-overlay").input_value(), "Alt+Shift+O")
                        self.assertTrue(page.locator("#s-hk-esc").is_checked())

                        # Record hotkey via Alt+Shift+KeyK; Escape blurs recorder without closing Settings modal
                        page.locator("#s-hk-window").focus()
                        page.keyboard.press("Alt+Shift+KeyK")
                        self.assertEqual(page.locator("#s-hk-window").input_value(), "Alt+Shift+K")
                        page.keyboard.press("Escape")
                        self.assertTrue(page.locator("#settings-modal").is_visible())

                        # Clear overlay hotkey
                        page.click("#btn-hk-overlay-clear")
                        self.assertEqual(page.locator("#s-hk-overlay").input_value(), "")

                        # Adjust overlay settings and verify Preview button passes unsaved values
                        page.select_option("#s-toast-placement", "bottom-right")
                        page.locator("#s-toast-duration").fill("12")
                        page.locator("#s-toast-duration").dispatch_event("input")
                        page.locator("#s-toast-scale").fill("120")
                        page.locator("#s-toast-scale").dispatch_event("input")
                        page.locator("#s-toast-opacity").fill("80")
                        page.locator("#s-toast-opacity").dispatch_event("input")
                        self.assertEqual(page.locator("#s-toast-duration-val").inner_text().strip(), "12s")
                        self.assertEqual(page.locator("#s-toast-scale-val").inner_text().strip(), "120%")
                        self.assertEqual(page.locator("#s-toast-opacity-val").inner_text().strip(), "80%")
                        with mock.patch.object(br, "preview_toast", return_value={"ok": True}) as mp_prev:
                            page.click("#btn-preview-overlay")
                            page.wait_for_timeout(120)
                        mp_prev.assert_called_once_with({
                            "duration_sec": 12,
                            "placement": "bottom-right",
                            "font_scale": 1.2,
                            "opacity": 0.8,
                        })

                        page.click("#btn-save-settings")
                        page.wait_for_selector("#settings-modal", state="hidden")
                        self.assertEqual(br._s.hotkey_toggle_window, "Alt+Shift+K")
                        self.assertEqual(br._s.hotkey_toggle_overlay, "")
                        self.assertEqual(br._s.toast_placement, "bottom-right")
                        self.assertEqual(br._s.toast_duration_sec, 12.0)
                        self.assertEqual(br._s.toast_font_scale, 1.2)
                        self.assertEqual(br._s.toast_opacity, 0.8)

                        # settings_updated event syncs checkboxes while Settings modal is open
                        page.click("#btn-open-settings")
                        page.wait_for_selector("#settings-modal:not([hidden])")
                        synced = br._serialize_settings()
                        synced["show_popup"] = False
                        emit("settings_updated", synced)
                        self.assertFalse(page.locator("#s-popup").is_checked())

                        # 2c. v0.8.0 Backup & Diagnostics (secret-free export/import + open logs)
                        self.assertTrue(page.locator("#s-diagnostics-section").is_visible())
                        for sel in ("#btn-export-profile", "#btn-export-backup", "#btn-import-backup", "#btn-open-logs"):
                            self.assertEqual(page.locator(sel).count(), 1)
                        with mock.patch.object(br, "open_logs_folder", return_value={"ok": True, "path": str(tdp / "logs")}) as mp_logs:
                            page.click("#btn-open-logs")
                            page.wait_for_timeout(120)
                        mp_logs.assert_called_once()

                        exp_json = tdp / "e2e_profile.json"
                        br._s.api_keys["gemini"] = "AIzaE2ESecret123456"
                        br._win.next_dialog_result = str(exp_json)
                        page.click("#btn-export-profile")
                        page.wait_for_timeout(200)
                        self.assertTrue(exp_json.is_file())
                        self.assertNotIn("AIzaE2ESecret123456", exp_json.read_text(encoding="utf-8"))

                        exp_zip = tdp / "e2e_backup.zip"
                        br._win.next_dialog_result = str(exp_zip)
                        page.click("#btn-export-backup")
                        page.wait_for_timeout(200)
                        self.assertTrue(exp_zip.is_file())
                        with zipfile.ZipFile(exp_zip, "r") as zf:
                            for arc in zf.namelist():
                                self.assertNotIn("AIzaE2ESecret123456", zf.read(arc).decode("utf-8"))

                        br._win.next_dialog_result = [str(exp_json)]
                        page.click("#btn-import-backup")
                        page.wait_for_function("document.querySelectorAll('#profile-select option').length === 2")
                        self.assertEqual(br._s.api_keys.get("gemini"), "AIzaE2ESecret123456")
                        imp_id = page.locator("#profile-select").input_value()
                        page.keyboard.press("Escape")
                        self.assertTrue(page.locator("#settings-modal").is_hidden())

                        # Clean up imported profile so the remaining profile isolation tests start with 1 profile
                        page.evaluate("window.confirm = () => true;")
                        page.click("#btn-profile-del")
                        page.wait_for_function("document.querySelectorAll('#profile-select option').length === 1")
                        self.assertNotEqual(imp_id, "default")

                        # 3. Multi-character profiles create / switch / delete
                        page.evaluate("window.prompt = () => 'AltRanger'; window.confirm = () => true;")
                        page.click("#btn-profile-add")
                        page.wait_for_function("document.querySelectorAll('#profile-select option').length === 2")
                        alt_id = page.locator("#profile-select").input_value()
                        self.assertNotEqual(alt_id, "default")
                        self.assertEqual(len(page.locator("#goals-list .goal-item").all()), 0)

                        # 4. All 15 Core Stats inputs + ascendancy + saving name updates #badge-title
                        page.click(".nav-item[data-view='import']")
                        self.assertEqual(page.locator("#btn-copy-email").count(), 0)
                        self.assertEqual(page.locator("#oauth-email-tpl").count(), 0)
                        self.assertEqual(page.locator("#m-ascendancy").count(), 1)
                        for sid in (
                            "Life", "EnergyShield", "Mana", "Spirit", "SpiritUnreserved", "CombinedDPS",
                            "Armour", "Evasion", "FireResist", "ColdResist",
                            "LightningResist", "ChaosResist", "Str", "Dex", "Int",
                        ):
                            self.assertEqual(page.locator(f"#m-{sid}").count(), 1)
                        page.fill("#m-name", "AltHero")
                        page.fill("#m-level", "33")
                        page.fill("#m-SpiritUnreserved", "45")
                        page.fill("#m-Evasion", "450")
                        page.fill("#m-Mana", "300")
                        page.fill("#m-Str", "40")
                        page.fill("#m-Dex", "90")
                        page.fill("#m-Int", "25")
                        page.click("#btn-save-meta")
                        page.wait_for_function("document.querySelector('#badge-title').textContent.includes('AltHero')")

                        # Overview shows the main finding, resistances and gear
                        page.click(".nav-item[data-view='overview']")
                        self.assertTrue(page.locator("#view-overview .headline").inner_text().strip())
                        self.assertEqual(page.locator("#view-overview .res-track").count(), 4)
                        self.assertEqual(page.locator("#badge-avatar").inner_text(), "AH")

                        # Switch back to default profile -> stats/goals isolated
                        page.select_option("#profile-select", "default")
                        page.wait_for_function("!document.querySelector('#badge-title').textContent.includes('AltHero')")
                        page.click(".nav-item[data-view='goals']")
                        self.assertGreaterEqual(page.locator("#goals-list .goal-item").count(), 1)

                        # Switch back to alt and delete it
                        page.select_option("#profile-select", alt_id)
                        page.wait_for_function("document.querySelector('#badge-title').textContent.includes('AltHero')")
                        page.click("#btn-profile-del")
                        page.wait_for_function("document.querySelectorAll('#profile-select option').length === 1")
                        page.wait_for_function("!document.querySelector('#badge-title').textContent.includes('AltHero')")

                        # 5. Live AI streaming hides unclosed ```json and shows cursor -> ai_done clears it + Clear chat
                        emit("ai_chunk", {
                            "text": "Keep **life** high\n```json\n{\"goals\":[",
                            "kind": "analysis",
                        })
                        page.click(".nav-item[data-view='ai']")
                        self.assertGreaterEqual(page.locator("#ai-stream .streaming-cursor").count(), 1)
                        self.assertNotIn("```json", page.locator("#ai-stream").inner_text())

                        # 6. Markdown renderer: fenced code, table, safe data-ext-url, inline backticks with asterisks
                        md_sample = (
                            "Check `a*b*c` and [PoE2](https://www.pathofexile.com/trade2).\n\n"
                            "```txt\nline1\n```\n\n"
                            "| Col | Val |\n| --- | --- |\n| Fire | 75% |\n"
                        )
                        emit("ai_done", {
                            "markdown": md_sample,
                            "full_chat": [{"role": "assistant", "content": md_sample}],
                        })
                        self.assertEqual(page.locator("#ai-stream .streaming-cursor").count(), 0)
                        self.assertEqual(page.locator("#ai-stream pre code").count(), 1)
                        self.assertEqual(page.locator("#ai-stream table.md-table").count(), 1)
                        self.assertEqual(page.locator("#ai-stream a[data-ext-url]").count(), 1)
                        inline_code_html = page.locator("#ai-stream code").first.inner_html()
                        self.assertEqual(inline_code_html, "a*b*c")

                        page.click("#btn-chat-clear")
                        page.wait_for_function("document.querySelector('#ai-stream .muted') !== null")

                        # 7. Goals -> [data-trade-slot] switches to Trade tab and highlights row
                        page.click(".nav-item[data-view='goals']")
                        with mock.patch.object(br, "open_goal_trade", return_value={
                            "ok": True,
                            "slot": "Boots",
                            "trade": [{
                                "slot": "Boots",
                                "url": "https://www.pathofexile.com/trade2/search/poe2/Standard",
                                "total": 12,
                                "price_text": "3–5 exalted",
                                "stats": ["move_speed ≥20"],
                                "source": "rule",
                                "error": "",
                            }],
                        }):
                            page.locator("#goals-list [data-trade-slot]").first.click()
                            page.wait_for_selector("#view-trade.active .trade-row.highlight")
                        self.assertIn("Черевики", page.locator("#view-trade .trade-row.highlight").inner_text())

                        # 8. Compare Price Check & Ask AI enabled on noslot Jewel/Gem + .explain-card rendering
                        page.click(".nav-item[data-view='compare']")
                        emit("clipboard_compare", {
                            "verdict": "noslot",
                            "verdict_text": "💠 Самоцвіт (Jewel)",
                            "verdict_color": "#a78bfa",
                            "slot": "",
                            "category": "jewel",
                            "what_it_is": "Самоцвіт для сокету в пасивному дереві (P).",
                            "where_to_use": "Встав у вільний jewel-сокет у дереві або продай.",
                            "notes": ["Потрібно перевірити синергію"],
                            "new": {"title": "Ruby Jewel", "rarity": "Rare", "text": "Rare Ruby Jewel"},
                            "diff": [],
                            "current": None,
                        })
                        self.assertFalse(page.locator("#btn-cmp-price").is_disabled())
                        self.assertFalse(page.locator("#btn-cmp-ai").is_disabled())
                        self.assertTrue(page.locator("#btn-cmp-ai-stop").is_hidden())
                        explain_txt = page.locator("#compare-body .explain-card").inner_text()
                        self.assertIn("Самоцвіт для сокету", explain_txt)
                        self.assertIn("jewel-сокет", explain_txt)
                        self.assertIn("синергію", explain_txt)

                        emit("price_check_done", {
                            "item_title": "Ruby Jewel",
                            "rarity": "Rare",
                            "league": "Standard",
                            "total": 9,
                            "price_text": "5–8 exalted",
                            "url": "https://www.pathofexile.com/trade2/search/poe2/Standard/abc",
                            "filters_used": ["jewel", "Life ≥50"],
                            "error": "",
                        })
                        self.assertIn("5–8 exalted", page.locator(".price-card").inner_text())
                        self.assertIn("Life ≥50", page.locator(".price-card .price-chips").inner_text())

                        emit("clipboard_compare", {
                            "verdict": "blocked",
                            "verdict_text": "Blocked",
                            "verdict_color": "#8b93a5",
                            "slot": "Body Armour",
                            "new": {"title": "Plate", "rarity": "Rare", "text": "Rare Plate"},
                            "diff": [],
                            "current": None,
                        })
                        self.assertFalse(page.locator("#btn-cmp-ai").is_disabled())

                        emit("clipboard_compare", {
                            "verdict": "check_unique",
                            "verdict_text": "⚠ Унік з особливими механіками",
                            "verdict_color": "#e08b47",
                            "slot": "Weapon 1",
                            "what_it_is": "Унікальний дворучний меч Agnar.",
                            "where_to_use": "Перевір через AI перед заміною!",
                            "notes": ["Grants Skill: Level 19 Fangs of Agnar"],
                            "new": {"title": "Huge Sword", "rarity": "Rare", "text": "Huge Sword"},
                            "current": {"title": "Agnar (Vampiric Longsword)", "rarity": "Unique", "text": "Agnar"},
                            "diff": [{"key": "weapon_dps", "label": "Weapon DPS", "new": 500, "cur": 275, "delta": 225}],
                            "compare_seq": 7,
                            "auto_price_check": True,
                        })
                        self.assertFalse(page.locator("#btn-cmp-ai").is_disabled())
                        self.assertIn("Agnar", page.locator("#compare-body .explain-card").inner_text())
                        # Stage 1 checks: auto_price_check loading, Equip button visibility, streaming compare AI, AI stop, topbar persistence
                        self.assertTrue(page.locator(".price-card").is_visible())
                        self.assertFalse(page.locator("#btn-cmp-equip").is_hidden())
                        self.assertIn("Зброя 1", page.locator("#btn-cmp-equip").inner_text())

                        # Stale price_check_done with mismatched compare_seq must be ignored
                        emit("price_check_done", {
                            "compare_seq": 6,
                            "item_title": "Stale Item",
                            "rarity": "Rare",
                            "league": "Standard",
                            "total": 1,
                            "price_text": "999 divine",
                            "url": "https://www.pathofexile.com/trade2/search/poe2/Standard/stale",
                            "filters_used": [],
                            "error": "",
                        })
                        self.assertNotIn("999 divine", page.locator(".price-card").inner_text())

                        # Matching compare_seq updates price card + interactive Price Check controls
                        emit("price_check_done", {
                            "compare_seq": 7,
                            "item_title": "Huge Sword",
                            "rarity": "Rare",
                            "league": "Standard",
                            "total": 4,
                            "price_text": "10–15 exalted",
                            "url": "https://www.pathofexile.com/trade2/search/poe2/Standard/fresh",
                            "filters_used": ["Physical DPS ≥200"],
                            "filter_options": [
                                {"id": "eq.pdps", "label": "Physical DPS ≥200", "enabled": True},
                                {"id": "stat.explicit.stat_3981240776", "label": "Spirit ≥30", "enabled": False},
                            ],
                            "floor": 0.8,
                            "source": "trade",
                            "trimmed_count": 2,
                            "listing_age": "5m",
                            "error": "",
                        })
                        self.assertIn("10–15 exalted", page.locator(".price-card").inner_text())
                        self.assertIn("5m", page.locator(".price-card .pc-meta").inner_text())
                        self.assertTrue(page.locator("#btn-pc-rerun").is_visible())
                        page.locator(".pc-floor-btn[data-pc-floor='0.9']").click()
                        page.locator("input[data-pc-fid='stat.explicit.stat_3981240776']").check()
                        with mock.patch.object(br, "price_check_custom", return_value={"ok": True, "started": True}) as mp_pc:
                            page.click("#btn-pc-rerun")
                            page.wait_for_timeout(120)
                        mp_pc.assert_called_once()
                        self.assertEqual(mp_pc.call_args.args[0], 0.9)
                        self.assertIn("stat.explicit.stat_3981240776", mp_pc.call_args.args[1])

                        # Compare AI streaming cursor + Stop button
                        emit("compare_ai_chunk", {"text": "Comparing **Agnar** vs rare…"})
                        self.assertTrue(page.locator("#btn-cmp-ai-stop").is_visible())
                        self.assertGreaterEqual(page.locator("#compare-ai .streaming-cursor").count(), 1)
                        emit("compare_ai_done", {"markdown": "Keep Agnar."})
                        self.assertTrue(page.locator("#btn-cmp-ai-stop").is_hidden())
                        self.assertIn("Keep Agnar.", page.locator("#compare-ai").inner_text())

                        # Equip button hidden for noslot/blocked
                        emit("clipboard_compare", {
                            "verdict": "noslot",
                            "verdict_text": "Gem",
                            "verdict_color": "#4fd1c5",
                            "slot": "",
                            "new": {"title": "Rolling Slam", "rarity": "Gem", "text": "Gem"},
                            "diff": [],
                            "current": None,
                        })
                        self.assertTrue(page.locator("#btn-cmp-equip").is_hidden())

                        # Recent items: rendered from the event, a click opens the item again
                        row = {"id": 3, "name": "Doom Crown", "rarity": "Rare", "slot": "Helmet", "verdict": "up",
                               "verdict_text": "", "category": "", "price": "", "active": False}
                        emit("compare_history", [row, {**row, "id": 2, "name": "Divine Orb", "slot": "", "verdict": "noslot",
                                                       "verdict_text": "Currency", "price": "~24 exalted"}])
                        self.assertEqual(page.locator(".history-row").count(), 2)
                        self.assertIn("~24 exalted", page.locator("#compare-history").inner_text())
                        opened = {"verdict": "up", "verdict_text": "", "slot": "Helmet", "diff": [], "current": None,
                                  "new": {"title": "Doom Crown", "name": "Doom Crown", "rarity": "Rare", "text": "Doom Crown"},
                                  "history": [{**row, "active": True}]}
                        with mock.patch.object(br, "open_history_item", return_value={"ok": True, "comparison": opened}) as mp_open:
                            page.click(".history-row[data-history-id='3']")
                            page.wait_for_timeout(150)
                        mp_open.assert_called_once_with(3)
                        self.assertIn("Doom Crown", page.locator("#compare-title").inner_text())
                        self.assertEqual(page.locator(".history-row.active").count(), 1)
                        left, right = page.evaluate(_COLUMN_BOTTOMS)
                        self.assertAlmostEqual(left, right, delta=1)

                        # Topbar instant persistence on league/budget/currency change
                        page.fill("#budget-input", "25")
                        page.dispatch_event("#budget-input", "change")
                        page.wait_for_timeout(150)
                        self.assertEqual(br._s.budget_amount, 25.0)
                        page.select_option("#currency-select", "divine")
                        page.wait_for_timeout(150)
                        self.assertEqual(br._s.budget_currency, "divine")

                        # AI Stop button hidden initially, visible during main streaming, and invokes cancel_ai
                        page.click(".nav-item[data-view='ai']")
                        self.assertTrue(page.locator("#btn-ai-stop").is_hidden())
                        emit("ai_chunk", {"text": "Streaming reply…", "kind": "chat"})
                        self.assertTrue(page.locator("#btn-ai-stop").is_visible())
                        with mock.patch.object(br, "cancel_ai", return_value={"ok": True}) as mp_cancel:
                            page.click("#btn-ai-stop")
                            page.wait_for_timeout(100)
                        mp_cancel.assert_called_once_with("main")
                        emit("ai_cancelled", {"full_chat": []})
                        self.assertTrue(page.locator("#btn-ai-stop").is_hidden())

                        # Importing another character clears the previous one's chat
                        emit("chat_done", {"full_chat": [{"role": "assistant", "content": "Old character advice"}]})
                        self.assertIn("Old character advice", page.locator("#view-ai").inner_text())
                        char = analysis_mod.analyze(pob.Build(level=60, stats={"Life": 1184, "Mana": 577, "FireResist": 75}))
                        imported = {"ok": True, "analysis": br._serialize_analysis(char),
                                    "chat": [], "ai_passives": [], "trade": []}
                        with mock.patch.object(br, "import_pob", return_value=imported):
                            page.evaluate("document.getElementById('btn-pob-import').click()")
                            page.wait_for_timeout(200)
                        self.assertTrue(page.locator("#view-overview").is_visible())
                        boxes = [c.bounding_box() for c in page.locator("#view-overview .grid-2.even > .card").all()]
                        self.assertEqual(len(boxes), 2)
                        self.assertAlmostEqual(boxes[0]["height"], boxes[1]["height"], delta=0.5)
                        left, right = page.evaluate(_COLUMN_BOTTOMS)
                        self.assertAlmostEqual(left, right, delta=1)
                        self.assertNotIn("Old character advice", page.locator("#view-ai").text_content())

                        # 9. Passive Skill Tree tab: auto class/ascendancy sync, hidden Paragon, 3-option canvas variant popover & AI route
                        synth_tree = tree_mod.Tree({
                            "constants": {"orbitRadii": [0, 80], "orbitAnglesByOrbit": [[0.0], [0.0, 1.57079632679]]},
                            "classes": [{"name": "Warrior", "ascendancies": [{"name": "Titan", "background": {"x": -1000.0, "y": 1000.0}}]}],
                            "groups": [
                                {"x": 1600.0, "y": 0.0, "nodes": ["1", "2", "3", "99", "20686"]},
                                {"x": -1000.0, "y": 1000.0, "nodes": ["50", "51"]},
                            ],
                            "nodes": {
                                "1": {"name": "Warrior Start", "classesStart": ["Warrior"], "group": 1, "orbit": 0, "orbitIndex": 0, "connections": [{"id": 2}]},
                                "2": {
                                    "name": "Generic Might",
                                    "stats": ["+5 to Strength"],
                                    "isSwitchable": True,
                                    "options": {"Warrior": {"name": "Warrior Brute Strength", "stats": ["+10 to Strength"]}},
                                    "group": 1, "orbit": 1, "orbitIndex": 0,
                                    "connections": [{"id": 3, "orbit": 1}, {"id": 99}],
                                },
                                "3": {"name": "Giant's Blood", "isKeystone": True, "stats": ["Wield Two-Handed Weapons in one hand"], "group": 1, "orbit": 1, "orbitIndex": 1, "connections": []},
                                "99": {"name": "Hidden Mastery Icon", "isOnlyImage": True, "group": 1, "orbit": 0, "orbitIndex": 0, "connections": []},
                                "20686": {
                                    "name": "Paragon",
                                    "isNotable": True,
                                    "stringId": "DeliriumAnoint_Paragon",
                                    "nodeOverlay": {"unalloc": "anointpassiveskillscreenframelargenormal.dds"},
                                    "stats": ["+5 to all Attributes"],
                                    "group": 1, "orbit": 0, "orbitIndex": 0, "connections": [],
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
                                        {"effectId": 1003, "name": "Choice Gamma", "stats": ["+40 to Mana"]},
                                    ],
                                    "group": 2, "orbit": 1, "orbitIndex": 0, "connections": [],
                                },
                            },
                        })
                        synth_tree.version = "1_0"
                        applied = br.apply_client_character("IronHero", "Titan", 60)
                        emit("level_up", {
                            "name": "IronHero",
                            "level": 60,
                            "manual": applied["manual"],
                            "analysis": applied["analysis"],
                            "profiles": applied["profiles"],
                        })
                        with mock.patch.object(tree_mod, "load", return_value=synth_tree):
                            page.click(".nav-item[data-view='passives']")
                            page.wait_for_selector("#view-passives.active #tree-canvas")
                            page.wait_for_function("document.querySelector('#tree-search-results').textContent.includes(\"Giant's Blood\")")
                            # Auto-detected Warrior / Titan without manually touching dropdowns
                            self.assertEqual(page.locator("#tree-class").input_value(), "Warrior")
                            self.assertEqual(page.locator("#tree-ascendancy").input_value(), "Titan")
                            res_txt = page.locator("#tree-search-results").inner_text()
                            self.assertNotIn("Hidden Mastery Icon", res_txt)
                            self.assertNotIn("Paragon", res_txt)
                            page.wait_for_function("document.querySelector('#tree-hud-stats').textContent.includes('Titan (Warrior)')")
                            page.wait_for_function("document.querySelector('#tree-search-results').textContent.includes('Warrior Brute Strength')")

                            # Click node 51 directly on canvas to open 3-option #tree-variant-popover
                            cbox = page.locator("#tree-canvas").bounding_box()
                            c_scale = max(0.010, min(0.45, (min(cbox["width"], cbox["height"]) * 0.78) / 3300.0))
                            page.mouse.click(cbox["x"] + cbox["width"] / 2.0, cbox["y"] + cbox["height"] / 2.0 - 80.0 * c_scale)
                            page.wait_for_selector("#tree-variant-popover:not([hidden])")
                            self.assertEqual(page.locator("#tree-variant-popover .tree-vp-opt").count(), 3)
                            page.locator("#tree-variant-popover .tree-vp-opt[data-vp-eid='1003']").click()
                            page.wait_for_selector("#tree-variant-popover", state="hidden")
                            page.wait_for_function("document.querySelector('#nav-tree-pill').textContent.includes('(1)')")
                            self.assertIn("Choice Gamma", page.locator("#tree-allocated-body").inner_text())
                            self.assertIn("+40 to Mana", page.locator("#tree-stats-body").inner_text())

                            # Re-open popover on canvas -> Choice Gamma marked active + Unallocate button visible -> switch to Choice Beta
                            page.mouse.click(cbox["x"] + cbox["width"] / 2.0, cbox["y"] + cbox["height"] / 2.0 - 80.0 * c_scale)
                            page.wait_for_selector("#tree-variant-popover:not([hidden])")
                            self.assertIn("Choice Gamma", page.locator("#tree-variant-popover .tree-vp-opt.active").inner_text())
                            self.assertTrue(page.locator("#btn-vp-unalloc").is_visible())
                            page.locator("#tree-variant-popover .tree-vp-opt[data-vp-eid='1002']").click()
                            page.wait_for_function("document.querySelector('#tree-allocated-body').textContent.includes('Choice Beta')")
                            self.assertIn("+30 to Life", page.locator("#tree-stats-body").inner_text())

                            # Unallocate node 51 via popover button
                            page.mouse.click(cbox["x"] + cbox["width"] / 2.0, cbox["y"] + cbox["height"] / 2.0 - 80.0 * c_scale)
                            page.wait_for_selector("#btn-vp-unalloc")
                            page.click("#btn-vp-unalloc")
                            page.wait_for_selector("#nav-tree-pill", state="hidden")

                            # AI Passive Route Visualization: emit ai_done -> one-line link in AI Advice -> Passives card -> Allocate (+2)
                            ai_plan = synth_tree.plan_recommendations(
                                [{"name": "Giant's Blood", "priority": 1, "reason": "Core keystone"}],
                                [],
                                class_name="Warrior",
                                ascendancy="Titan",
                            )
                            br._ai_passive_specs = [{"name": "Giant's Blood", "priority": 1, "reason": "Core keystone"}]
                            emit("ai_done", {
                                "markdown": "## 3. Passive tree\nTake Giant's Blood.",
                                "full_chat": [{"role": "assistant", "content": "## 3. Passive tree\nTake Giant's Blood."}],
                                "ai_passives": ai_plan,
                            })
                            page.wait_for_selector("#view-ai.active #ai-passive-plan:not([hidden])")
                            # The route itself is shown only on Passives; the chat keeps a one-line link
                            self.assertEqual(page.locator("#view-ai .ai-route-step").count(), 0)
                            self.assertLess(page.locator("#ai-passive-plan").bounding_box()["height"], 40)

                            page.click("#ai-passive-plan")
                            page.wait_for_selector("#view-passives.active #tree-ai-route-card:not([hidden])")
                            plan_txt = page.locator("#tree-ai-route-card").inner_text()
                            self.assertIn("Warrior Brute Strength", plan_txt)
                            self.assertIn("Giant's Blood", plan_txt)
                            page.locator("#tree-ai-route-card [data-route-alloc='3']").click()
                            page.wait_for_function("document.querySelector('#nav-tree-pill').textContent.includes('(2)')")
                            self.assertIn("Giant's Blood", page.locator("#tree-allocated-body").inner_text())
                            self.assertIn("+10 to Strength", page.locator("#tree-stats-body").inner_text())

                            # Verify AI Advice tab shows active passive context indicator
                            page.click(".nav-item[data-view='ai']")
                            page.wait_for_selector("#view-ai.active #ai-ctx-pill:not([hidden])")
                            self.assertIn("2", page.locator("#ai-ctx-pill").inner_text())

                        # 10. Layout at 960x640 has zero horizontal overflow across all tabs including passives
                        emit("leagues", {"leagues": ["Conquerors of Wraeclast"], "selected": "Conquerors of Wraeclast"})
                        for width, height in ((1240, 840), (960, 640)):
                            page.set_viewport_size({"width": width, "height": height})
                            box = page.locator("#btn-analyze").bounding_box()
                            self.assertLessEqual(box["x"] + box["width"], width, "Analyze button is cut off")
                        with mock.patch.object(tree_mod, "load", return_value=synth_tree):
                            for view in ("overview", "goals", "import", "passives", "ai", "trade", "compare"):
                                page.click(f".nav-item[data-view='{view}']")
                                overflow = page.evaluate(
                                    "document.documentElement.scrollWidth - document.documentElement.clientWidth"
                                )
                                self.assertLessEqual(overflow, 1, f"Horizontal overflow on {view}: {overflow}px")

                        # 11. Store-packaged (MSIX) mode hides self-updater and HKCU Run toggle
                        with mock.patch.object(msix, "is_packaged", return_value=True):
                            page.set_viewport_size({"width": 1280, "height": 800})
                            page.reload(wait_until="domcontentloaded")
                            page.evaluate("window.dispatchEvent(new Event('pywebviewready'));")
                            page.wait_for_function("document.documentElement.dataset.appReady === '1'")
                            self.assertTrue(page.locator("#btn-update-pill").is_hidden())
                            page.click("#btn-open-settings")
                            page.wait_for_selector("#settings-modal:not([hidden])")
                            self.assertTrue(page.locator("#btn-check-updates").is_hidden())
                            self.assertTrue(page.locator("#s-start-windows-row").is_hidden())
                            self.assertTrue(page.locator("#s-store-startup-row").is_visible())
                            self.assertTrue(page.locator("#btn-open-startup-settings").is_visible())
                            self.assertIn("Microsoft Store", page.locator("#s-update-status").inner_text())

                        browser.close()
        finally:
            server.shutdown()
            server.server_close()

        self.assertEqual(console_errors, [], f"Console errors: {console_errors}")
        self.assertEqual(page_errors, [], f"Page errors: {page_errors}")


if __name__ == "__main__":
    unittest.main()
