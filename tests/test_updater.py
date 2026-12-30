"""Tests for GitHub Release updater, SHA-256 verification, and bridge update flow."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from poe2advisor import (
    app_api,
    config,
    updater,
)


class TestUpdater(unittest.TestCase):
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
