import json
from pathlib import Path
import tempfile
import os
import sys
import time

root = Path(sys.argv[1]).resolve()
result = Path(sys.argv[2]).resolve()
temporary = tempfile.TemporaryDirectory(prefix="cosmic-glass-smoke-")
sandbox = Path(temporary.name)
app_id = "org.example.CosmicGlassSmoke"
desktop = app_id + ".desktop"
(sandbox / "applications").mkdir()
window_program = sandbox / "window.py"
window_program.write_text("""
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GLib
GLib.set_prgname("org.example.CosmicGlassSmoke")
app = Gtk.Application(application_id='org.example.CosmicGlassSmoke')
def activate(app):
    window = Gtk.ApplicationWindow(application=app, title='COSMIC Glass test window')
    window.set_default_size(340, 130)
    window.show_all()
    GLib.timeout_add_seconds(20, app.quit)
app.connect('activate', activate)
app.run()
""")
(sandbox / "applications" / desktop).write_text(f"""[Desktop Entry]
Type=Application
Name=COSMIC Glass Smoke Test
Exec=/usr/bin/python3 {window_program}
Icon=utilities-terminal
""")
config = sandbox / "config/docking"
config.mkdir(parents=True)
defaults = json.loads((root / "defaults.json").read_text())
defaults["pinned"] = [
    "com.system76.CosmicAppLibrary.desktop",
    {"kind": "applet", "target": "applet://minimized_windows"},
    {"kind": "applet", "target": "applet://devices"},
]
defaults.update(pinned_only=False, show_recent_apps=False, extend_to_edges=True, hide_mode="always-on-top")
(config / "dock.json").write_text(json.dumps(defaults))
os.environ.update(XDG_DATA_HOME=str(sandbox), XDG_CONFIG_HOME=str(sandbox / "config"),
                  XDG_STATE_HOME=str(sandbox / "state"), GSETTINGS_BACKEND="memory",
                  GDK_BACKEND="wayland", DOCKING_BACKEND="cosmic", COSMIC_GLASS_STATE=str(sandbox))
sys.path[0:0] = [str(root / "upstream"), str(root / "runtime")]
from docking.launcher import prepare_display
prepare_display()
from docking import app
from gi.repository import GLib, Gtk

build = app.build_dock_window
evidence = {}
started = time.monotonic()
stage = "launch"


def wrap(**kwargs):
    kwargs["config"].additional_distance_from_edge = 86
    ui = build(**kwargs)
    windows = kwargs["session_backend"].windows
    launcher = kwargs["application_launcher"]
    registry = kwargs["application_registry"]

    def collect():
        global stage
        if time.monotonic() - started > 14:
            evidence["test_windows"] = [(win.app_id, win.desktop_id, win.can_minimize) for win in windows.list_all_windows() if win.title == "COSMIC Glass test window"]
            evidence["last_item"] = [x.item.desktop_id for x in (ui.window.current_interaction_frame().item_geometries if ui.window.current_interaction_frame() else [])]
            evidence["timed_out_at"] = stage
            result.write_text(json.dumps(evidence, indent=2))
            Gtk.main_quit()
            return False
        frame = ui.window.current_interaction_frame()
        items = [x.item for x in frame.item_geometries] if frame else []
        item = next((item for item in items if item.desktop_id == desktop), None)
        states = tuple(windows.list_windows(desktop))
        state = states[0] if states else None
        if stage == "launch" and frame and registry.get(desktop):
            assert item is None, "Unpinned app appeared before launch"
            assert frame.background_rect.w == frame.window_rect.w
            assert "applet://devices" in {pin.desktop_id for pin in items}
            evidence["full_width_shelf"] = True
            evidence["devices_applet_present"] = True
            evidence["launch_accepted"] = launcher.launch(desktop)
            stage = "running"
        elif stage == "running" and state and item and item.is_running and state.can_minimize:
            evidence["unpinned_running_item"] = item.icon is not None and not item.is_pinned
            evidence["minimize_request"] = windows.minimize_all(desktop).value
            stage = "minimized"
        elif stage == "minimized" and state and state.minimized:
            applet = ui.window.model.get_applet("applet://minimized_windows")
            rows = applet.get_menu_items()
            row = next((row for row in rows if row.get_label() == state.title), None)
            if row is not None and applet.item.badge_count > 0:
                evidence["compositor_confirmed_minimized"] = True
                evidence["minimized_applet_listed_window"] = True
                row.activate()
                stage = "active"
            for row in rows:
                row.destroy()
        elif stage == "active" and state and state.active and not state.minimized:
            evidence["compositor_confirmed_active"] = True
            evidence["close_request"] = windows.close(state.id).value
            stage = "closed"
        elif stage == "closed" and not state and item is None:
            evidence["compositor_confirmed_closed"] = True
            evidence["unpinned_item_removed_after_close"] = True
            result.write_text(json.dumps(evidence, indent=2) + "\n")
            Gtk.main_quit()
            return False
        return True

    GLib.timeout_add(100, collect)
    return ui


app.build_dock_window = wrap
app.main()
sys.exit(0 if evidence.get("unpinned_item_removed_after_close") and evidence.get("unpinned_running_item") else 1)
