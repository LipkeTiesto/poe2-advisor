"""Tests for clipboard, Client.txt, tray, hotkeys, popup overlay, and single-instance mutex."""
from __future__ import annotations

import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from poe2advisor import (
    analysis,
    app_api,
    client_log,
    clipboard,
    config,
    pob,
)


class TestDesktopUx(unittest.TestCase):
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

    def _analysis(self, **stats):
        b = pob.Build(level=68, stats={"Life": 560, "EnergyShield": 90, "FireResist": 75, "ColdResist": 54,
                                       "LightningResist": 75, "ChaosResist": -15, **stats})
        return analysis.analyze(b)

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
