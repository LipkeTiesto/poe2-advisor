"""Tests for rotating logging, secret redaction, open_logs_folder, and secret-free profile backups."""
from __future__ import annotations

import json
import logging
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from poe2advisor import app_api, backup, config, goals, logging_setup, manual, pob
from poe2advisor.items import Item


class TestLoggingSetup(unittest.TestCase):
    def tearDown(self) -> None:
        logging_setup.close_logging()

    def test_rotating_log_creation_rollover_and_idempotency(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            log_dir = Path(td) / "logs"
            log_file = logging_setup.setup_logging(log_dir=log_dir, max_bytes=220, backup_count=2)
            self.assertEqual(log_file, log_dir / "app.log")

            # Calling setup_logging again must not duplicate managed handlers.
            logging_setup.setup_logging(log_dir=log_dir, max_bytes=220, backup_count=2)
            pkg_logger = logging.getLogger("poe2advisor")
            managed = [h for h in pkg_logger.handlers if getattr(h, "_poe2_managed", False)]
            self.assertEqual(len(managed), 1)

            test_log = logging.getLogger("poe2advisor.test_rot")
            for i in range(12):
                test_log.info("rotation payload line %02d %s", i, "x" * 40)
            logging_setup.flush_logging()

            self.assertTrue(log_file.is_file())
            self.assertTrue((log_dir / "app.log.1").is_file())
            logging_setup.close_logging()

    def test_secret_redaction_filter(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            log_dir = Path(td) / "logs"
            log_file = logging_setup.setup_logging(log_dir=log_dir)
            test_log = logging.getLogger("poe2advisor.test_redact")
            gemini_key = "AIzaSySecretKey1234567890abcdef"
            openai_key = "sk-proj1234567890abcdefGHIJ"
            dpapi_blob = "dpapi:QUFBQUFBQUFBQUFBQUFBQQ=="
            bearer_tok = "tok_super_secret_bearer_999"
            test_log.warning(
                "Leak check: %s | %s | %s | Authorization: Bearer %s | access_token=%s",
                gemini_key,
                openai_key,
                dpapi_blob,
                bearer_tok,
                "raw_oauth_secret_abc",
            )
            logging_setup.flush_logging()
            content = log_file.read_text(encoding="utf-8")
            for secret in (gemini_key, openai_key, dpapi_blob, bearer_tok, "raw_oauth_secret_abc"):
                self.assertNotIn(secret, content)
            self.assertIn("[REDACTED]", content)
            logging_setup.close_logging()

    def test_bridge_open_logs_folder(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            with (
                mock.patch.object(config, "_path", return_value=tdp / "config.json"),
                mock.patch.object(config, "manual_profile_path", return_value=tdp / "manual.json"),
                mock.patch.object(config, "goals_path", return_value=tdp / "goals.json"),
                mock.patch.object(config, "chat_path", return_value=tdp / "chat.json"),
            ):
                br = app_api.Bridge(config.Settings(language="en"))
                with (
                    mock.patch.object(app_api.os, "name", "posix"),
                    mock.patch("poe2advisor.services.desktop_service.subprocess.Popen") as mp_popen,
                ):
                    res = br.open_logs_folder()
                self.assertTrue(res["ok"])
                self.assertTrue(Path(res["path"]).is_dir())
                mp_popen.assert_called_once()


class TestProfileBackup(unittest.TestCase):
    def _setup_populated_env(self, tdp: Path) -> tuple[config.Settings, app_api.Bridge, str]:
        s = config.Settings(
            language="en",
            provider="gemini",
            api_keys={"gemini": "AIzaTopSecretGemini123456", "openai": "sk-TopSecretOpenAI123456"},
            oauth_client_id="client_secret_id_999",
            oauth_access_token="oauth_access_secret_888",
            oauth_refresh_token="oauth_refresh_secret_777",
            oauth_contact_email="player@example.com",
            oauth_last_character="SecretExile",
            league="Standard",
            budget_amount=25.0,
            budget_currency="divine",
        )
        config.save(s)
        br = app_api.Bridge(s)
        br._manual = manual.ManualCharacter(
            name="MainTitan",
            level=72,
            class_name="Warrior",
            ascendancy="Titan",
            stats={"Life": 2400, "FireResist": 75},
            items={"Helmet": Item(rarity="Rare", name="Doom Crown", base="Iron Helmet", item_class="Helmets", item_level=70)},
            skills=[{"active": "Rolling Slam", "level": 18, "supports": ["Brutality"]}],
            nodes=[10, 20, 30],
            node_variants={20: 1002},
        )
        br._save_manual()
        br._goals = [goals.new_goal("Upgrade boots", category="gear", priority=1, slot="Boots", source="user")]
        br._save_goals()
        with br._lock:
            br._chat_history = [{"role": "user", "content": "ctx"}, {"role": "assistant", "content": "Take Hulking Form"}]
            br._ai_passive_specs = [{"name": "Hulking Form", "priority": 1, "reason": "Big boost"}]
            br._save_chat_locked()
        br._sync_active_profile_meta()

        # Create a second profile with a PoB build snapshot
        created = br.create_profile("AltWitch")
        alt_id = created["active_profile_id"]
        b = pob.Build(name="AltWitch", level=85, class_name="Witch", ascendancy="Infernalist", stats={"Life": 1800, "EnergyShield": 3500})
        br._set_active_build(b, "pob", pob_code="FAKE_POB_CODE")
        br.switch_profile("default")
        return s, br, alt_id

    def test_json_export_import_roundtrip_and_no_secrets(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            with (
                mock.patch.object(config, "_path", return_value=tdp / "config.json"),
                mock.patch.object(config, "manual_profile_path", return_value=tdp / "manual.json"),
                mock.patch.object(config, "goals_path", return_value=tdp / "goals.json"),
                mock.patch.object(config, "chat_path", return_value=tdp / "chat.json"),
            ):
                _s, br, _alt_id = self._setup_populated_env(tdp)
                export_path = tdp / "main_titan.json"
                exp = br.export_profile_json(str(export_path))
                self.assertTrue(exp["ok"])
                raw = export_path.read_text(encoding="utf-8")
                for secret in (
                    "AIzaTopSecretGemini123456",
                    "sk-TopSecretOpenAI123456",
                    "client_secret_id_999",
                    "oauth_access_secret_888",
                    "oauth_refresh_secret_777",
                    "player@example.com",
                    "dpapi:",
                ):
                    self.assertNotIn(secret, raw)

                # Import creates a brand new profile without touching existing ones or secrets
                before_count = len(br.list_profiles()["profiles"])
                imp = br.import_profiles_file(str(export_path))
                self.assertTrue(imp["ok"])
                self.assertEqual(imp["count"], 1)
                self.assertEqual(len(imp["profiles"]), before_count + 1)
                self.assertNotIn(imp["active_profile_id"], ("default", _alt_id))
                self.assertEqual(imp["manual"]["name"], "MainTitan")
                self.assertEqual(imp["manual"]["level"], 72)
                self.assertEqual(imp["manual"]["nodes"], [10, 20, 30])
                self.assertEqual(imp["manual"]["node_variants"], {"20": 1002})
                self.assertEqual(imp["manual"]["items"]["Helmet"]["name"], "Doom Crown")
                self.assertEqual(len(imp["goals"]), 1)
                self.assertEqual(imp["goals"][0]["title"], "Upgrade boots")
                self.assertIn("Take Hulking Form", imp["chat"][0]["content"])
                self.assertEqual(br._s.api_keys["gemini"], "AIzaTopSecretGemini123456")

    def test_zip_export_import_roundtrip_and_no_secrets(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            with (
                mock.patch.object(config, "_path", return_value=tdp / "config.json"),
                mock.patch.object(config, "manual_profile_path", return_value=tdp / "manual.json"),
                mock.patch.object(config, "goals_path", return_value=tdp / "goals.json"),
                mock.patch.object(config, "chat_path", return_value=tdp / "chat.json"),
            ):
                _s, br, _alt_id = self._setup_populated_env(tdp)
                zip_path = tdp / "all_backup.zip"
                exp = br.export_profiles_zip(str(zip_path))
                self.assertTrue(exp["ok"])
                self.assertEqual(exp["count"], 2)

                with zipfile.ZipFile(zip_path, "r") as zf:
                    for name in zf.namelist():
                        text = zf.read(name).decode("utf-8")
                        for secret in (
                            "AIzaTopSecretGemini123456",
                            "sk-TopSecretOpenAI123456",
                            "client_secret_id_999",
                            "oauth_access_secret_888",
                            "oauth_refresh_secret_777",
                            "dpapi:",
                        ):
                            self.assertNotIn(secret, text, f"Secret leaked in {name}")

                imp = br.import_profiles_file(str(zip_path))
                self.assertTrue(imp["ok"])
                self.assertEqual(imp["count"], 2)
                self.assertEqual(len(imp["profiles"]), 4)
                # Active profile in backup was default (MainTitan)
                self.assertEqual(imp["manual"]["name"], "MainTitan")
                self.assertEqual(br._s.oauth_access_token, "oauth_access_secret_888")

    def test_backup_security_rejections_and_cancel_and_busy(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            # Defense-in-depth secret guard
            with self.assertRaises(ValueError):
                backup._assert_no_secrets({"nested": {"api_keys": {"gemini": "x"}}})
            with self.assertRaises(ValueError):
                backup._assert_no_secrets({"x": "dpapi:QUFBQUFB"})

            # Invalid JSON format
            bad_json = tdp / "bad.json"
            bad_json.write_text(json.dumps({"format": "other"}), encoding="utf-8")
            with self.assertRaises(ValueError):
                backup.import_backup_file(bad_json)

            # Zip-slip path traversal rejection
            slip_zip = tdp / "slip.zip"
            with zipfile.ZipFile(slip_zip, "w") as zf:
                zf.writestr("../../evil.json", "{}")
            with self.assertRaises(ValueError):
                backup.import_backup_file(slip_zip)

            # Symlink rejection
            sym_zip = tdp / "sym.zip"
            with zipfile.ZipFile(sym_zip, "w") as zf:
                zi = zipfile.ZipInfo("link.json")
                zi.external_attr = (0o120777 << 16)
                zf.writestr(zi, "target")
            with self.assertRaises(ValueError):
                backup.import_backup_file(sym_zip)

            # Bridge busy AI guard and dialog cancel
            with (
                mock.patch.object(config, "_path", return_value=tdp / "config.json"),
                mock.patch.object(config, "manual_profile_path", return_value=tdp / "manual.json"),
                mock.patch.object(config, "goals_path", return_value=tdp / "goals.json"),
                mock.patch.object(config, "chat_path", return_value=tdp / "chat.json"),
            ):
                br = app_api.Bridge(config.Settings(language="en"))
                fake_win = mock.MagicMock()
                fake_win.create_file_dialog.return_value = None
                br._win = fake_win
                self.assertEqual(br.export_profile_json(""), {"ok": True, "cancelled": True})
                self.assertEqual(br.export_profiles_zip(""), {"ok": True, "cancelled": True})
                self.assertEqual(br.import_profiles_file(""), {"ok": True, "cancelled": True})

                with br._lock:
                    br._busy_ai = True
                res_busy = br.import_profiles_file(str(bad_json))
                self.assertFalse(res_busy["ok"])
