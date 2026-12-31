"""Unit tests for MSIX runtime detection, Store compliance, PE version info, and MSIX assets."""
from __future__ import annotations

import ast
import ctypes
import importlib.util
import os
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

from PIL import Image

from poe2advisor import __version__, app_api, config, msix, updater
from poe2advisor import tray as tray_mod

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_script(name: str):
    path = REPO_ROOT / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"scripts_{name}", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _FakeKernel32:
    def __init__(self, calls):
        self._calls = calls

    def GetCurrentPackageFamilyName(self, length_ptr, buf):
        return self._calls(length_ptr, buf)


class TestMsixRuntime(unittest.TestCase):
    def tearDown(self):
        msix.clear_cache()

    def test_package_family_name_two_call_success(self):
        pfn = "LipkeTiesto.PoE2Advisor_abc123def456"

        def fake_call(length_ptr, buf):
            length_obj = ctypes.cast(length_ptr, ctypes.POINTER(ctypes.c_uint32)).contents
            if buf is None:
                length_obj.value = len(pfn) + 1
                return msix.ERROR_INSUFFICIENT_BUFFER
            buf.value = pfn
            length_obj.value = len(pfn) + 1
            return msix.ERROR_SUCCESS

        k32 = _FakeKernel32(fake_call)
        self.assertEqual(msix.package_family_name(kernel32=k32), pfn)

    def test_package_family_name_no_package_and_errors(self):
        no_pkg = _FakeKernel32(lambda _l, _b: msix.APPMODEL_ERROR_NO_PACKAGE)
        self.assertEqual(msix.package_family_name(kernel32=no_pkg), "")

        unexpected = _FakeKernel32(lambda _l, _b: 5)
        self.assertEqual(msix.package_family_name(kernel32=unexpected), "")

        def boom(_l, _b):
            raise OSError("boom")

        self.assertEqual(msix.package_family_name(kernel32=_FakeKernel32(boom)), "")

    def test_is_packaged_and_clear_cache(self):
        msix.clear_cache()
        with mock.patch.object(msix, "_detect_package_family_name", return_value="Pkg_123"):
            self.assertTrue(msix.is_packaged())
        with mock.patch.object(msix, "_detect_package_family_name", return_value=""):
            self.assertFalse(msix.is_packaged())

    def test_local_state_dir(self):
        res = msix.local_state_dir(pfn="LipkeTiesto.PoE2Advisor_abc", local_appdata="/tmp/local")
        self.assertEqual(res, Path("/tmp/local") / "Packages" / "LipkeTiesto.PoE2Advisor_abc" / "LocalState" / "PoE2Advisor")
        self.assertIsNone(msix.local_state_dir(pfn="", local_appdata="/tmp/local"))
        self.assertIsNone(msix.local_state_dir(pfn="Pkg_1", local_appdata=""))

    def test_config_app_dir_packaged_vs_unpackaged(self):
        with tempfile.TemporaryDirectory() as td:
            pkg_path = Path(td) / "LocalState" / "PoE2Advisor"
            with mock.patch.object(msix, "local_state_dir", return_value=pkg_path):
                got = config.app_dir()
                self.assertEqual(got, pkg_path)
                self.assertTrue(pkg_path.is_dir())

            appdata = Path(td) / "AppData"
            with mock.patch.object(msix, "local_state_dir", return_value=None), \
                 mock.patch.dict(os.environ, {"APPDATA": str(appdata)}):
                got = config.app_dir()
                self.assertEqual(got, appdata / config.APP_NAME)
                self.assertTrue(got.is_dir())


class TestStorePackagedBridge(unittest.TestCase):
    def test_bridge_store_compliance(self):
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            with mock.patch.object(config, "_path", return_value=tdp / "config.json"), \
                 mock.patch.object(config, "manual_profile_path", return_value=tdp / "manual.json"), \
                 mock.patch.object(config, "goals_path", return_value=tdp / "goals.json"), \
                 mock.patch.object(config, "chat_path", return_value=tdp / "chat.json"), \
                 mock.patch.object(msix, "is_packaged", return_value=True):
                s = config.Settings(language="en")
                br = app_api.Bridge(s)

                ser = br._serialize_settings()
                self.assertTrue(ser["is_store_package"])

                with mock.patch.object(updater, "check_latest_release") as m_chk:
                    br._check_updates_bg()
                    m_chk.assert_not_called()

                    res = br.check_updates()
                    m_chk.assert_not_called()
                    self.assertTrue(res["ok"])
                    self.assertTrue(res["managed_by_store"])
                    self.assertEqual(res["update_info"]["current"], __version__)
                    self.assertFalse(res["update_info"]["available"])

                with mock.patch.object(updater, "download_installer") as m_dl:
                    inst = br.install_update()
                    m_dl.assert_not_called()
                    self.assertFalse(inst["ok"])
                    self.assertTrue(inst["managed_by_store"])

                with mock.patch.object(tray_mod, "set_start_with_windows") as m_sw:
                    saved = br.save_settings({"start_with_windows": True})
                    self.assertTrue(saved["ok"])
                    m_sw.assert_not_called()

                with mock.patch.object(os, "name", "nt"), \
                     mock.patch.object(os, "startfile", create=True) as m_start:
                    out = br.open_startup_settings()
                    self.assertTrue(out["ok"])
                    m_start.assert_called_once_with("ms-settings:startupapps")

                with mock.patch.object(os, "name", "posix"):
                    out = br.open_startup_settings()
                    self.assertFalse(out["ok"])


class TestMsixBuildScriptsAndManifest(unittest.TestCase):
    def test_generate_version_info(self):
        mod = _load_script("generate_version_info")
        self.assertEqual(mod.parse_version_tuple("0.8.1"), (0, 8, 1, 0))
        self.assertEqual(mod.parse_version_tuple("v1.2.3"), (1, 2, 3, 0))
        self.assertEqual(mod.parse_version_tuple("2.3.4.5"), (2, 3, 4, 5))
        with self.assertRaises(ValueError):
            mod.parse_version_tuple("invalid")

        rendered = mod.render_version_info("0.8.1")
        ast.parse(rendered, mode="eval")
        for token in ("PoE2 Advisor", "0.8.1.0", "0.8.1", "LipkeTiesto"):
            self.assertIn(token, rendered)

    def test_generate_msix_assets(self):
        mod = _load_script("generate_msix_assets")
        icon = REPO_ROOT / "assets" / "icon.ico"
        with tempfile.TemporaryDirectory() as td:
            paths = mod.generate_assets(icon, Path(td))
            self.assertEqual(len(paths), len(mod.REQUIRED_ASSETS))
            self.assertEqual(len(paths), 18)
            for name, (w, h) in mod.REQUIRED_ASSETS.items():
                fp = Path(td) / name
                self.assertTrue(fp.is_file(), f"Missing asset: {name}")
                with Image.open(fp) as im:
                    self.assertEqual(im.size, (w, h), f"Wrong size for {name}: {im.size}")

    def test_appx_manifest_template(self):
        assets_mod = _load_script("generate_msix_assets")
        tpl_path = REPO_ROOT / "installer" / "msix" / "AppxManifest.template.xml"
        raw = tpl_path.read_text(encoding="utf-8")

        for comment in re.findall(r"<!--(.*?)-->", raw, flags=re.S):
            self.assertNotIn("--", comment)

        filled = (
            raw.replace("{{IDENTITY_NAME}}", "LipkeTiesto.PoE2Advisor")
            .replace("{{PUBLISHER}}", "CN=00000000-0000-0000-0000-000000000000")
            .replace("{{VERSION_4}}", "1.0.0.0")
            .replace("{{DISPLAY_NAME}}", "PoE2 Advisor")
            .replace("{{PUBLISHER_DISPLAY_NAME}}", "LipkeTiesto")
        )
        self.assertNotIn("{{", filled)

        root = ET.fromstring(filled)
        for token in ("runFullTrust", "internetClient", "windows.startupTask", "en-us", "uk-ua"):
            self.assertIn(token, filled)

        ns = {"uap5": "http://schemas.microsoft.com/appx/manifest/uap/windows10/5"}
        startup = root.find(".//uap5:StartupTask", ns)
        self.assertIsNotNone(startup)
        self.assertEqual(startup.attrib.get("Enabled"), "false")

        for rel in re.findall(r"Assets\\([A-Za-z0-9._-]+\.png)", filled):
            self.assertIn(rel, assets_mod.REQUIRED_ASSETS, f"Manifest references missing asset {rel}")

        build_ps1 = (REPO_ROOT / "build_msix.ps1").read_text(encoding="utf-8")
        self.assertIn("-lt 1", build_ps1)


if __name__ == "__main__":
    unittest.main()
