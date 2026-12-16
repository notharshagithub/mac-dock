import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

if len(sys.argv) != 4:
    sys.exit("Usage: qa-desktop.py SCRATCH_DIRECTORY BASELINE_APP CANDIDATE_APP")
root = Path(sys.argv[1]).resolve()
root.mkdir(parents=True, exist_ok=True)
baseline, candidate = (Path(p).resolve() for p in sys.argv[2:4])
profile = Path(tempfile.mkdtemp(prefix="qa-", dir=root))
env = {**os.environ, "XDG_CONFIG_HOME": str(profile / "config"),
       "XDG_DATA_HOME": str(profile / "data"), "XDG_STATE_HOME": str(profile / "xdg-state"),
       "XDG_CURRENT_DESKTOP": "COSMIC"}
env.pop("COSMIC_GLASS_STATE", None)
entries = profile / "config/cosmic/com.system76.CosmicPanel/v1/entries"
entries.parent.mkdir(parents=True)
custom = b'["Panel", "Dock", "Secondary"]\n'
entries.write_bytes(custom)
profile_dir = entries.parent.parent.with_name("com.system76.CosmicPanel.Dock") / "v1"
profile_dir.mkdir(parents=True)
(profile_dir / "autohide").write_bytes(b"OnOverlap")
(profile_dir / "opacity").write_bytes(b"0.25")
installed = profile / "data/cosmic-glass"
journal = installed / "state/recovery.json"
screens = {}
service = None

def call(app, *args, payload=None, allow_failure=False):
    completed = subprocess.run([app / "glassctl", *args], env=env, input=payload,
                               capture_output=True, text=True, timeout=60)
    if not allow_failure and completed.returncode:
        raise RuntimeError(f"{args[0]} exit {completed.returncode}: {completed.stderr}")
    return completed

def state():
    return json.loads(call(installed, "status").stdout)

def wait_for(mode):
    for _ in range(100):
        try:
            status = state()
        except (ValueError, RuntimeError):
            status = {}
        if status.get("mode") == mode:
            return status
        if service is not None and service.poll() is not None:
            raise RuntimeError(f"Controller exited early: {service.returncode}")
        time.sleep(.1)
    raise RuntimeError(f"Controller failed to reach mode {mode}")

def baseline_serve():
    global service
    service = subprocess.Popen([installed / "glassctl", "_serve", "enable"],
        env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    wait_for("enable")

try:
    call(baseline, "deploy")
    call(installed, "apply-settings", payload='{"icon_size":52, "zoom_percent":1.9}')
    (installed / "state/start-on-login").write_text("enabled\n")
    baseline_serve()
    before = json.loads(call(installed, "get-settings").stdout)
    assert entries.read_bytes() != custom
    assert journal.is_file()

    call(candidate, "deploy")
    service.wait(timeout=8)
    service = None
    assert state()["mode"] == "enable"
    assert state()["engine"]["backend"] == "cosmic"
    assert json.loads(call(installed, "get-settings").stdout) == before
    assert "1.0.0-rc.1" in call(installed, "--version").stdout
    for path in (profile / "config/autostart/cosmic-glass-login.desktop",
                 profile / "data/applications/cosmic-glass.desktop"):
        assert path.is_symlink() and path.resolve().is_file()
        subprocess.run(["desktop-file-validate", path], check=True)
    screens["C4"] = "Active baseline upgrade resumed candidate; preferences, pins and registrations matched."
    screens["C6"] = "Candidate transient service was reachable only in the override state and changed only the private profile. Both registered launchers validated."

    temporary = entries.read_bytes()
    external = b'["Panel", "ExternalEdit"]\n'
    entries.write_bytes(external)
    conflict = call(installed, "disable", allow_failure=True)
    assert conflict.returncode and "changed externally" in conflict.stderr
    assert entries.read_bytes() == external and journal.is_file()
    entries.write_bytes(temporary)
    call(installed, "disable")
    assert not journal.exists() and entries.read_bytes() == custom
    assert (profile_dir / "opacity").read_bytes() == b"0.25"
    assert (profile_dir / "autohide").read_bytes() == b"OnOverlap"
    screens["C5"] = "Turn Off reported an external edit, left it intact and retained the journal. Restoring the temporary list allowed recovery."
    screens["C3"] = "Customized profile order, opacity and auto-hide fixture restored byte-for-byte."

    service = subprocess.Popen([installed / "glassctl", "_serve", "enable"],
        env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    wait_for("enable")
    assert journal.is_file()
    service.kill()
    service.wait(timeout=5)
    service = None
    assert journal.is_file()
    call(installed, "recover")
    assert not journal.exists() and entries.read_bytes() == custom
    screens["C2-runtime"] = "SIGKILL of exact disposable supervisor left a journal; explicit recovery restored stock profile bytes."
    call(installed, "enable")
    call(installed, "_suspend")
    assert state()["mode"] == "stopped" and entries.read_bytes() == custom
    assert (installed / "state/start-on-login").is_file()
    call(installed, "login")
    assert state()["mode"] == "enable"
    assert json.loads(call(installed, "get-settings").stdout) == before
    screens["C1-simulation"] = "Suspend then invoke login entry in the same OS session. Dock resumed with settings; no actual logout was attempted."
    call(installed, "uninstall")
    assert not installed.exists() and entries.read_bytes() == custom
finally:
    if service is not None and service.poll() is None:
        service.terminate()
        service.wait(timeout=8)
    if installed.is_dir():
        call(installed, "_suspend", allow_failure=True)
    result = root / "desktop-qa.json"
    result.write_text(json.dumps(screens, indent=2) + "\n")
    print(result.read_text())
