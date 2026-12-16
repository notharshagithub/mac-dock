"""Recovery and configuration format tests with an isolated COSMIC profile."""
import json
import os
from pathlib import Path
import runpy
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
STOCK = b'[\n    "Panel",\n    "Dock",\n]\n'


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        temporary = self.enterContext(tempfile.TemporaryDirectory())
        self.home = Path(temporary)
        config = self.home / "config"
        state = self.home / "state"
        self.enterContext(patch.dict(os.environ, {
            "XDG_CONFIG_HOME": str(config),
            "COSMIC_GLASS_STATE": str(state),
        }))
        state.mkdir()
        self.enterContext(patch.object(sys, "path", [str(ROOT), *sys.path]))
        self.controller = runpy.run_path(str(ROOT / "glassctl"))
        self.entries = self.controller["ENTRIES"]
        self.journal = self.controller["JOURNAL"]
        self.entries.parent.mkdir(parents=True)
        self.entries.write_bytes(STOCK)
        self.entries.chmod(0o664)
        (self.entries.parent.parent.with_name("com.system76.CosmicPanel.Dock") / "v1").mkdir(parents=True)

    def test_exact_bytes_and_mode_after_restart(self):
        self.controller["hide_stock"]()
        self.assertEqual(self.controller["parse_profiles"](self.entries.read_bytes()), ["Panel"])
        self.assertTrue(self.journal.exists())
        self.assertTrue(runpy.run_path(str(ROOT / "glassctl"))["restore"]())
        self.assertEqual(self.entries.read_bytes(), STOCK)
        self.assertEqual(stat.S_IMODE(self.entries.stat().st_mode), 0o664)
        self.assertFalse(self.journal.exists())

    def test_fresh_user_recovers_shipped_profile_without_override(self):
        self.entries.unlink()
        system_cosmic = self.home / "system-cosmic"
        system_entries = system_cosmic / "com.system76.CosmicPanel/v1/entries"
        system_entries.parent.mkdir(parents=True)
        system_entries.write_bytes(STOCK)
        context = self.controller["hide_stock"].__globals__
        with patch.dict(context, {"SYSTEM_COSMIC": system_cosmic}):
            self.controller["hide_stock"]()
            snapshot = json.loads(self.journal.read_text())
            self.assertIsNone(snapshot["before"])
            self.assertEqual(self.controller["parse_profiles"](self.entries.read_bytes()), ["Panel"])
            self.assertTrue(self.controller["restore"]())
        self.assertFalse(self.entries.exists())
        self.assertEqual(system_entries.read_bytes(), STOCK)

    def test_missing_setting_and_external_edit(self):
        folder = self.entries.parent.parent.with_name("com.system76.CosmicPanel.Dock") / "v1"
        size, opacity = folder / "size", folder / "opacity"
        size.write_bytes(b"XL")
        opacity.write_bytes(b"0.0")
        self.controller["hide_stock"]()
        size.unlink()
        opacity.write_bytes(b"0.5")
        self.controller["restore"]()
        self.assertEqual(size.read_bytes(), b"XL")
        self.assertEqual(opacity.read_bytes(), b"0.5")
        self.assertTrue((self.journal.parent / "stock-difference.json").exists())

    def test_already_restored_clears_journal(self):
        self.controller["hide_stock"]()
        self.entries.write_bytes(STOCK)
        self.assertTrue(self.controller["restore"]())
        self.assertFalse(self.journal.exists())

    def test_external_edit_preserved(self):
        self.controller["hide_stock"]()
        edited = b'["Panel", "Custom"]\n'
        self.entries.write_bytes(edited)
        with self.assertRaisesRegex(RuntimeError, "changed externally"):
            self.controller["restore"]()
        self.assertEqual(self.entries.read_bytes(), edited)
        self.assertTrue(self.journal.exists())

    def test_keeps_additional_profiles_in_order(self):
        self.entries.write_bytes(b'["Panel", "Dock", "Side", "Top"]')
        self.controller["hide_stock"]()
        self.assertEqual(self.controller["parse_profiles"](self.entries.read_bytes()),
                         ["Panel", "Side", "Top"])

    def test_refuses_unrecognized_profile(self):
        self.entries.write_bytes(b'["Dock"]')
        with self.assertRaisesRegex(ValueError, "at least one other"):
            self.controller["hide_stock"]()
        self.assertFalse(self.journal.exists())

    def test_edit_preferences_preserves_unrelated_values(self):
        update = self.controller["update_preferences"]
        path = self.controller["PREFERENCES"]
        update({"icon_size": 64, "pinned_only": False})
        update({"zoom_percent": 2.4})
        data = json.loads(path.read_text())
        self.assertEqual(data["icon_size"], 64)
        self.assertEqual(data["zoom_percent"], 2.4)
        self.assertFalse(data["pinned_only"])

    def test_invalid_preferences_leave_existing_file_unchanged(self):
        update = self.controller["update_preferences"]
        update({"icon_size": 64})
        path = self.controller["PREFERENCES"]
        original = path.read_bytes()
        with self.assertRaisesRegex(ValueError, "zoom_percent"):
            update({"zoom_percent": 20})
        self.assertEqual(path.read_bytes(), original)

    def test_in_memory_recovery_after_bundle_is_removed(self):
        snapshot = self.controller["hide_stock"]()
        self.journal.unlink()
        self.assertTrue(self.controller["restore"](snapshot))
        self.assertEqual(self.entries.read_bytes(), STOCK)

    def test_migration_only_copies_glass_files(self):
        self.controller["update_preferences"]({"icon_size": 64})
        state = self.controller["STATE"]
        external = state / "config/browser/example-profile"
        external.parent.mkdir(parents=True)
        external.write_text("browser data")
        new_state = self.home / "app/state"
        self.controller["copy_dock_state"](state, new_state)
        self.assertTrue((new_state / "config/docking/dock.json").is_file())
        self.assertFalse((new_state / "config/browser").exists())

    def test_cleanup_preserves_data_from_unrelated_apps(self):
        self.controller["update_preferences"]({"icon_size": 64})
        state = self.controller["STATE"]
        external = state / "config/browser/example-profile"
        external.parent.mkdir(parents=True)
        external.write_text("browser data")
        (state / "engine.log").write_text("dock logs")
        self.controller["purge_app_state"]()
        self.assertTrue(external.is_file())
        self.assertFalse(self.controller["PREFERENCES"].exists())
        self.assertFalse((state / "engine.log").exists())

    def test_no_recovery_needed(self):
        self.assertFalse(self.controller["restore"]())
        self.assertEqual(self.entries.read_bytes(), STOCK)


if __name__ == "__main__":
    unittest.main()
