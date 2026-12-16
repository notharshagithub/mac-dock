"""Candidate regressions around session routing and interrupted deploys."""

import json
import os
from pathlib import Path
import runpy
import signal
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


class CandidateTests(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.config = self.base / "alternate-config"
        self.data = self.base / "alternate-data"
        self.enterContext(patch.dict(os.environ, {
            "XDG_CONFIG_HOME": str(self.config),
            "XDG_DATA_HOME": str(self.data),
            "WAYLAND_DISPLAY": "test-wayland",
        }))
        self.enterContext(patch.object(sys, "path", [str(ROOT), *sys.path]))
        self.globals = runpy.run_path(str(ROOT / "glassctl"))["deploy"].__globals__
        self.installed = self.globals["INSTALL_DIR"]

    def test_transient_unit_receives_callers_xdg_paths(self):
        assignments = dict(line.split("=", 1) for line in self.globals["session_environment"]())
        self.assertEqual(assignments["XDG_CONFIG_HOME"], str(self.config))
        self.assertEqual(assignments["XDG_DATA_HOME"], str(self.data))
        self.assertEqual(assignments["WAYLAND_DISPLAY"], "test-wayland")
        self.assertEqual(assignments["COSMIC_GLASS_STATE"], str(self.globals["STATE"]))

    def test_copy_failure_leaves_running_installation_untouched(self):
        self.installed.mkdir(parents=True)
        (self.installed / "package-id").write_text("cosmic-glass")
        (self.installed / "active-marker").write_text("previous install")
        from subprocess import CompletedProcess
        with patch("subprocess.run", return_value=CompletedProcess(
            [], 0, stdout=json.dumps({"mode": "enable"})
        )) as commands, patch("shutil.copytree", side_effect=OSError("interrupted staging")):
            with self.assertRaisesRegex(OSError, "interrupted staging"):
                self.globals["deploy"]()
        self.assertEqual(commands.call_count, 1)
        self.assertEqual(commands.call_args.args[0][-1], "status")
        self.assertEqual((self.installed / "active-marker").read_text(), "previous install")

    def test_sigkill_during_staging_leaves_previous_install_available(self):
        self.installed.mkdir(parents=True)
        (self.installed / "package-id").write_text("cosmic-glass")
        previous_ctl = self.installed / "glassctl"
        previous_ctl.write_text("#!/usr/bin/python3\nprint(" + repr('{"mode":"stopped"}') + ")\n")
        previous_ctl.chmod(0o700)
        preferences = self.installed / "state/config/docking/dock.json"
        preferences.parent.mkdir(parents=True)
        preferences.write_text('{"icon_size":52}')
        worker = """
import os, pathlib, runpy, shutil, signal, sys
source = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(source.parent))
def interrupted_copy(original, destination, **options):
    pathlib.Path(destination).mkdir()
    (pathlib.Path(destination) / "partial").write_text("incomplete staging")
    os.kill(os.getpid(), signal.SIGKILL)
shutil.copytree = interrupted_copy
runpy.run_path(str(source))["deploy"]()
"""
        completed = subprocess.run([sys.executable, "-B", "-c", worker, ROOT / "glassctl"])
        self.assertEqual(completed.returncode, -signal.SIGKILL)
        self.assertEqual(preferences.read_text(), '{"icon_size":52}')
        subprocess.run([ROOT / "glassctl", "deploy"], check=True, capture_output=True)
        self.assertEqual(preferences.read_text(), '{"icon_size":52}')
        self.assertTrue((self.installed / "VERSION").is_file())
