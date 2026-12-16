"""Run the pinned Docking engine and report compositor and frame readiness."""
import argparse
import ctypes
from dataclasses import asdict, replace
import json
import math
import os
import signal
from pathlib import Path
import statistics
import subprocess

supervisor = os.environ.pop("COSMIC_GLASS_SUPERVISOR", None)
if supervisor:
    # Close the layer surface even when the supervisor is killed outright.
    # Checking the parent after prctl covers a death during process startup.
    pr_set_pdeathsig = 1
    if ctypes.CDLL(None, use_errno=True).prctl(pr_set_pdeathsig, signal.SIGTERM, 0, 0, 0):
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))
    if os.getppid() != int(supervisor):
        raise SystemExit("COSMIC Glass supervisor exited during startup")

from docking.launcher import prepare_display

prepare_display()

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import GLib, Gtk, GtkLayerShell
from docking import app

# GTK and the bundled native libraries have initialized. Restore the host
# environment before the launcher spawns apps such as Chrome or Files.
for key in ("PYTHONPATH", "LD_LIBRARY_PATH", "GI_TYPELIB_PATH", "GDK_BACKEND"):
    previous = os.environ.pop("COSMIC_GLASS_KEEP_" + key, None)
    if previous is None:
        os.environ.pop(key, None)
    else:
        os.environ[key] = previous

args_parser = argparse.ArgumentParser()
args_parser.add_argument("--ready", type=Path, required=True)
args_parser.add_argument("--benchmark", type=Path)
args_parser.add_argument("--preview", action="store_true")
args = args_parser.parse_args()

build_original = app.build_dock_window


def write_json(path, data):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2) + "\n")
    os.replace(temporary, path)


def start_benchmark(window, destination):
    """Drive the normal hover/layout path and sample GDK's frame history."""
    started = GLib.get_monotonic_time()
    frames = {}
    peak_width = 0
    resting_width = window.current_or_build_geometry_frame().static_dock_rect.w
    last_frame = None

    def tick(widget, clock):
        nonlocal peak_width, last_frame
        elapsed = (GLib.get_monotonic_time() - started) / 1_000_000
        counter = clock.get_frame_counter()
        oldest = clock.get_history_start()
        start = oldest if last_frame is None else max(oldest, last_frame + 1)
        for index in range(start, counter):
            timing = clock.get_timings(index)
            if not timing or not timing.get_complete():
                break
            frame_time = timing.get_frame_time()
            if frame_time >= started:
                frames[index] = (frame_time, timing.get_presentation_time())
            last_frame = index
        frame = window.current_or_build_geometry_frame()
        peak_width = max(peak_width, frame.background_rect.w)
        if elapsed >= 8:
            window.interaction.on_effective_leave(widget)
            def summarize(timestamps):
                gaps = [(b - a) / 1000 for a, b in zip(timestamps, timestamps[1:]) if b > a]
                if not gaps:
                    return {"samples": 0}
                return {
                    "samples": len(gaps),
                    "median_ms": round(statistics.median(gaps), 3),
                    "p95_ms": round(sorted(gaps)[math.ceil(len(gaps) * .95) - 1], 3),
                    "max_ms": round(max(gaps), 3),
                }
            write_json(destination, {
                "duration_seconds": elapsed,
                "method": "Synthetic pointer sweep in live DockWindow. GDK frame clock and presentation timestamps.",
                "clock_intervals": summarize([frame_time for frame_time, _ in frames.values()]),
                "presentation_intervals": summarize([presented for _, presented in frames.values() if presented]),
                "resting_width_logical_px": resting_width,
                "peak_shelf_width_logical_px": peak_width,
            })
            Gtk.main_quit()
            return GLib.SOURCE_REMOVE
        rect = frame.static_dock_rect
        window.cursor_x = rect.x + rect.w * (.5 + .42 * math.sin(elapsed * 3))
        window.cursor_y = rect.y + rect.h / 2
        window.interaction.on_effective_enter()
        window.hover.update(window.cursor_x, frame=frame)
        window.invalidate_current_geometry_frame()
        widget.queue_draw()
        return GLib.SOURCE_CONTINUE

    window.drawing_area.add_tick_callback(tick)


def build_window(**kwargs):
    kwargs["login_startup"] = None
    if args.preview:
        # Keep the preview above the stock dock while sharing the bottom edge.
        kwargs["theme"] = replace(kwargs["theme"], distance_from_edge=91)
    ui = build_original(**kwargs)
    window = ui.window
    advanced_preferences = ui.settings.show

    def open_controls():
        subprocess.Popen(
            [str(Path(__file__).with_name("glassctl")), "open-controls"],
            start_new_session=True,
        )

    ui.settings.show = open_controls

    def show_preferences():
        advanced_preferences()
        return GLib.SOURCE_CONTINUE

    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGUSR1, show_preferences)
    backend = kwargs["session_backend"]

    def ready(widget, clock):
        frame = window.current_interaction_frame()
        if not window.get_mapped() or frame is None or not frame.item_geometries:
            return GLib.SOURCE_CONTINUE
        if not GtkLayerShell.is_layer_window(window):
            raise RuntimeError("Dock window did not acquire layer-shell role")
        caps = backend.capabilities
        if backend.name != "cosmic" or not (caps.tracks_windows and caps.supports_activate):
            return GLib.SOURCE_CONTINUE
        health = {
            "backend": backend.name,
            "mapped": True,
            "layer_shell": True,
            "capabilities": asdict(caps),
        }
        def report_visible_items():
            items = [item.desktop_id for item in window.model.visible_items()]
            if items != health.get("items"):
                health["items"] = items
                write_json(args.ready, health)

        report_visible_items()
        window.model.add_change_listener(report_visible_items)
        window.connect("destroy", lambda _: window.model.remove_change_listener(report_visible_items))
        if args.benchmark:
            GLib.idle_add(lambda: start_benchmark(window, args.benchmark))
        return GLib.SOURCE_REMOVE

    window.drawing_area.add_tick_callback(ready)
    return ui


app.build_dock_window = build_window
app.main()
