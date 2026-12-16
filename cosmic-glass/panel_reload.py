"""Refresh the current user's COSMIC panel when its Dock profile stays hidden."""
import os
from pathlib import Path
import re
import signal
import time


def _process_environment(process):
    return dict(
        entry.split(b"=", 1)
        for entry in (process / "environ").read_bytes().split(b"\0")
        if b"=" in entry
    )


def _parent(process):
    return int((process / "stat").read_text().rsplit(") ", 1)[1].split()[1])


def _panel(config):
    candidates = []
    for process in Path("/proc").iterdir():
        if not process.name.isdecimal():
            continue
        try:
            if process.stat().st_uid != os.getuid():
                continue
            if (process / "exe").resolve(strict=True) != Path("/usr/bin/cosmic-panel"):
                continue
            parent = Path("/proc") / str(_parent(process))
            if (parent / "exe").resolve(strict=True) != Path("/usr/bin/cosmic-session"):
                continue
            env = _process_environment(process)
            home = Path(os.fsdecode(env.get(b"HOME", os.fsencode(Path.home()))))
            config_home = env.get(b"XDG_CONFIG_HOME")
            panel_config = Path(os.fsdecode(config_home)) if config_home else home / ".config"
            if panel_config.resolve() != config.resolve():
                continue
            if os.fsdecode(env.get(b"WAYLAND_DISPLAY", b"")) != os.environ.get("WAYLAND_DISPLAY"):
                continue
            candidates.append(int(process.name))
        except (OSError, ValueError, IndexError):
            continue
    return candidates[0] if len(candidates) == 1 else None


def dock_applets(config):
    panel = _panel(config)
    return _dock_applets(panel) if panel else []


def _dock_applets(panel_pid):
    found = []
    for process in Path("/proc").iterdir():
        if not process.name.isdecimal():
            continue
        try:
            if _parent(process) != panel_pid:
                continue
            if _process_environment(process).get(b"COSMIC_PANEL_NAME") == b"Dock":
                args = (process / "cmdline").read_bytes().split(b"\0")
                name = os.path.basename(os.fsdecode(args[0]))
                if name == "cosmic-panel-button" and len(args) > 1:
                    name += "/" + os.fsdecode(args[1])
                found.append(name)
        except (OSError, ValueError, IndexError):
            continue
    return sorted(found)


def _dock_has_configured_applets(config):
    relative = "com.system76.CosmicPanel.Dock/v1"
    system = Path("/usr/share/cosmic") / relative
    user = config / "cosmic" / relative
    return any(
        re.search(rb'"[^"]+"', chosen.read_bytes())
        for name in ("plugins_center", "plugins_wings")
        if (chosen := user / name if (user / name).is_file() else system / name).is_file()
    )


def _wait_for(predicate, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(.15)
    return predicate()


def _restart_panel(config, panel, ready):
    with_pidfd = os.pidfd_open(panel)
    try:
        if _panel(config) == panel:
            signal.pidfd_send_signal(with_pidfd, signal.SIGTERM)
    finally:
        os.close(with_pidfd)

    def rebuilt():
        replacement = _panel(config)
        return replacement is not None and replacement != panel and ready(replacement)

    return _wait_for(rebuilt, 40)


def wait_until_dock_hidden(config, *, restart_if_needed=False):
    panel = _panel(config)
    if panel is None or not _dock_has_configured_applets(config):
        return

    def hidden(pid):
        return not _dock_applets(pid)

    if _wait_for(lambda: hidden(panel), 4):
        return
    # A new user profile may not have existed when the panel set up its watch.
    if restart_if_needed and _restart_panel(config, panel, hidden):
        return
    raise RuntimeError("COSMIC kept the stock dock active")


def restore_stock_dock_surface(config, expected=None):
    def complete(pid):
        actual = _dock_applets(pid)
        return actual == expected if expected else bool(actual)

    panel = _panel(config)
    if panel is None or not _dock_has_configured_applets(config):
        return
    if _wait_for(lambda: complete(panel), 1):
        return

    # Some versions remove the surface on a profile-list change but only
    # rebuild it when cosmic-session respawns the panel process.
    if not _restart_panel(config, panel, complete):
        raise RuntimeError("The stock dock settings are restored. COSMIC has not rebuilt its panel yet.")
