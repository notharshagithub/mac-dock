"""Native control app for COSMIC Glass."""
import json
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk

from preferences import CHOICES, NUMBERS, SWITCHES

GLib.set_prgname("cosmic-glass")
CONTROLLER = Path(__file__).with_name("glassctl")
COSMIC_SHORTCUTS = (
    "com.system76.CosmicAppLibrary.desktop",
    "com.system76.CosmicLauncher.desktop",
    "com.system76.CosmicWorkspaces.desktop",
)
DOCK_APPLETS = {
    "applet://minimized_windows": "Minimized Windows",
    "applet://devices": "Mounted Drives",
}


def desktop_app(desktop_id):
    if desktop_id.endswith(".desktop"):
        try:
            return Gio.DesktopAppInfo.new(desktop_id)
        except TypeError:
            return None
    return None


def pinned_target(entry):
    return entry if isinstance(entry, str) else entry["target"]


class GlassWindow(Gtk.ApplicationWindow):
    def __init__(self, application):
        super().__init__(application=application, title="COSMIC Glass Dock")
        self.set_default_size(650, 650)
        self.fields = {}
        self.values = {}
        self.pending = {}
        self.loading = True
        self.busy = False
        self.pins = []

        self.layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=16)
        self.add(self.layout)
        self.header = Gtk.Box(spacing=10)
        self.layout.pack_start(self.header, False, False, 0)
        self.status = Gtk.Label(label="Checking dock status…", xalign=0, hexpand=True)
        self.status.set_line_wrap(True)
        self.header.pack_start(self.status, True, True, 0)
        self.preview = self.button("Preview", lambda: self.run("disable" if self.mode == "preview" else "preview"))
        self.toggle = self.button("Turn On", self.toggle_dock)
        self.toggle.get_style_context().add_class("suggested-action")
        self.append_buttons(self.header, self.preview, self.toggle)
        self.mode = "stopped"

        pages = Gtk.Notebook()
        self.layout.pack_start(pages, True, True, 0)

        appearance = self.page(pages, "Appearance")
        self.add_theme(appearance)
        self.add_number(appearance, "icon_size", "Icon size (px)")
        self.add_switch(appearance, "zoom_enabled", "Magnify icons on hover")
        self.add_number(appearance, "zoom_percent", "Hover magnification (×)")
        self.add_number(appearance, "transparency", "Theme opacity")
        self.add_choice(appearance, "position", "Screen edge")
        self.add_display(appearance)
        self.add_switch(appearance, "extend_to_edges", "Extend the shelf to the screen edges")
        self.add_number(appearance, "dock_alignment", "Alignment")
        self.add_number(appearance, "additional_distance_from_edge", "Extra edge gap (px)")
        self.add_switch(appearance, "show_window_count_numbers", "Window counts on icons")

        behavior = self.page(pages, "Behavior")
        self.add_choice(behavior, "hide_mode", "Visibility")
        self.add_number(behavior, "hide_delay_ms", "Hide delay (ms)")
        self.add_number(behavior, "unhide_delay_ms", "Reveal delay (ms)")
        self.add_number(behavior, "hide_time_ms", "Slide duration (ms)")
        running = Gtk.Switch()
        self.field(behavior, "pinned_only", "Show open apps",
                   running, "notify::active", lambda: not running.get_active(),
                   lambda value: running.set_active(not value), SWITCHES["pinned_only"])
        self.add_switch(behavior, "show_recent_apps", "Show recently closed apps")
        self.add_switch(behavior, "tooltips_enabled", "Show app names on hover")
        self.add_switch(behavior, "lock_icons", "Lock icons against dragging")
        self.add_switch(behavior, "current_workspace_only", "Limit running apps to this workspace")
        self.add_switch(behavior, "active_display", "Follow the pointer between displays")
        self.add_switch(behavior, "window_preview_thumbnails_enabled", "Show window previews")
        self.add_choice(behavior, "left_click_action", "Click a running app")
        self.add_choice(behavior, "middle_click_action", "Middle-click a running app")

        pins = self.page(pages, "Pinned Apps")
        self.pin_list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        self.pin_list.get_style_context().add_class("frame")
        pins.pack_start(self.pin_list, False, False, 0)
        pin_buttons = Gtk.Box(spacing=6)
        pins.pack_start(pin_buttons, False, False, 0)
        self.append_buttons(pin_buttons, self.button("Add App…", self.add_pin),
                            self.button("Move Up", lambda: self.move_pin(-1)),
                            self.button("Move Down", lambda: self.move_pin(1)),
                            self.button("Remove Pin", self.remove_pin))

        footer = Gtk.Box(spacing=6)
        self.layout.pack_start(footer, False, False, 0)
        self.remove_button = self.button("Uninstall…", self.uninstall)
        footer.pack_start(self.remove_button, False, False, 0)
        self.advanced_button = self.button("Advanced Preferences", self.show_advanced)
        footer.pack_start(self.advanced_button, False, False, 0)
        self.apply_button = self.button("Apply Changes", lambda: self.run("apply-settings", self.pending.copy()))
        self.apply_button.get_style_context().add_class("suggested-action")
        footer.pack_end(self.apply_button, False, False, 0)
        self.apply_button.set_sensitive(False)
        self.show_all()
        self.run("get-settings")
        self.connect("notify::is-active", self.refresh_on_focus)

    def refresh_on_focus(self, *_):
        if self.is_active() and not self.pending and not self.busy:
            self.run("get-settings")

    def page(self, notebook, name):
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=9, margin=14)
        scroll.add(box)
        notebook.append_page(scroll, Gtk.Label(label=name))
        return box

    def button(self, label, callback):
        button = Gtk.Button(label=label)
        button.connect("clicked", lambda *_: callback())
        return button

    @staticmethod
    def append_buttons(box, *buttons):
        for button in buttons:
            box.pack_start(button, False, False, 0)

    def field(self, box, key, label, widget, signal, read, write, default):
        row = Gtk.Box(spacing=12)
        name = Gtk.Label.new_with_mnemonic(label)
        name.set_xalign(0)
        name.set_mnemonic_widget(widget)
        row.pack_start(name, True, True, 0)
        row.pack_end(widget, False, False, 0)
        box.pack_start(row, False, False, 0)
        widget.connect(signal, lambda *_: self.change(key, read()))
        self.fields[key] = (write, default)

    def add_number(self, box, key, label):
        low, high, step, default = NUMBERS[key]
        spin = Gtk.SpinButton.new_with_range(low, high, step)
        integer = isinstance(step, int)
        spin.set_digits(0 if integer else 2)
        read = spin.get_value_as_int if integer else spin.get_value
        self.field(box, key, label, spin, "value-changed", read, spin.set_value, default)

    def add_switch(self, box, key, label):
        switch = Gtk.Switch()
        self.field(box, key, label, switch, "notify::active",
                   switch.get_active, switch.set_active, SWITCHES[key])

    def add_choice(self, box, key, label):
        combo = Gtk.ComboBoxText()
        for value, caption in CHOICES[key].items():
            combo.append(value, caption)

        def select(value):
            if not combo.set_active_id(value):
                combo.append(value, value.replace("-", " ").capitalize())
                combo.set_active_id(value)

        self.field(box, key, label, combo, "changed", combo.get_active_id, select,
                   next(iter(CHOICES[key])))

    def add_display(self, box):
        combo = Gtk.ComboBoxText()
        combo.append("-1", "Primary display")
        display = Gdk.Display.get_default()
        for index in range(display.get_n_monitors()):
            monitor = display.get_monitor(index)
            name = monitor.get_model()
            label = f"Display {index + 1} ({name})" if name else f"Display {index + 1}"
            combo.append(str(index), label)

        def select(index):
            if not combo.set_active_id(str(index)):
                combo.append(str(index), f"Display {index + 1} (disconnected)")
                combo.set_active_id(str(index))

        self.field(box, "monitor_index", "Display", combo, "changed",
                   lambda: int(combo.get_active_id()), select, -1)
        combo.connect("changed", lambda *_: self.change(
            "monitor_connector", None if "monitor_index" in self.pending
            else self.values.get("monitor_connector")
        ))

    def add_theme(self, box):
        combo = Gtk.ComboBoxText()
        labels = {"clear-glass": "Clear", "glass": "Glass"}
        root = Path(__file__).parent
        state = Path(GLib.getenv("COSMIC_GLASS_STATE") or root / "state")
        themes = state / "config/docking/themes"
        names = {p.stem for p in (root / "upstream/docking/assets/themes").glob("*.json")}
        names.update(p.stem for p in themes.glob("*.json") if p.stem != "template")
        for value in ["clear-glass", "glass", *sorted(names - labels.keys())]:
            combo.append(value, labels.get(value, value.title()))

        def select(value):
            if not combo.set_active_id(value):
                combo.append(value, value)
                combo.set_active_id(value)

        self.field(box, "theme", "Theme", combo, "changed", combo.get_active_id, select, "clear-glass")

    def change(self, key, value):
        if self.loading:
            return
        _, default = self.fields.get(key, (None, []))
        if value == self.values.get(key, default):
            self.pending.pop(key, None)
        else:
            self.pending[key] = value
        self.apply_button.set_sensitive(bool(self.pending) and not self.busy)

    def load(self, values):
        self.loading = True
        self.values = values
        for key, (write, default) in self.fields.items():
            write(values.get(key, default))
        self.pins = list(values.get("pinned", []))
        self.refresh_pins()
        self.loading = False

    def refresh_pins(self, selected=None):
        for row in self.pin_list.get_children():
            self.pin_list.remove(row)
        for pin in self.pins:
            target = pinned_target(pin)
            app = desktop_app(target)
            label = app.get_display_name() if app else DOCK_APPLETS.get(target.split("#", 1)[0], target.rsplit("/", 1)[-1])
            content = Gtk.Box(spacing=10, margin=7)
            icon = Gtk.Image.new_from_gicon(app.get_icon(), Gtk.IconSize.MENU) if app and app.get_icon() else (
                Gtk.Image.new_from_icon_name("application-x-executable", Gtk.IconSize.MENU)
            )
            content.pack_start(icon, False, False, 0)
            content.pack_start(Gtk.Label(label=label, xalign=0), True, True, 0)
            self.pin_list.add(content)
        self.pin_list.show_all()
        if selected is not None:
            self.pin_list.select_row(self.pin_list.get_row_at_index(selected))
        self.change("pinned", self.pins.copy())

    def move_pin(self, shift):
        row = self.pin_list.get_selected_row()
        if row:
            current = row.get_index()
            new = current + shift
            if 0 <= new < len(self.pins):
                self.pins.insert(new, self.pins.pop(current))
                self.refresh_pins(new)

    def remove_pin(self):
        row = self.pin_list.get_selected_row()
        if row and len(self.pins) > 1:
            index = row.get_index()
            self.pins.pop(index)
            self.refresh_pins(min(index, len(self.pins) - 1))
        elif row:
            self.status.set_text("Keep at least one pinned item on the dock.")

    def add_pin(self):
        dialog = Gtk.Dialog(title="Add a pinned app", transient_for=self, modal=True)
        dialog.set_default_size(460, 420)
        dialog.add_button("Cancel", Gtk.ResponseType.CANCEL)
        add_button = dialog.add_button("Add Pin", Gtk.ResponseType.OK)
        add_button.set_sensitive(False)
        content = dialog.get_content_area()
        content.set_spacing(8)
        content.set_border_width(12)
        search = Gtk.SearchEntry(placeholder_text="Search installed apps")
        content.pack_start(search, False, False, 0)
        listing = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        scroll.add(listing)
        content.pack_start(scroll, True, True, 0)
        already_pinned = {pinned_target(item) for item in self.pins}
        apps = {
            info.get_id(): info for info in Gio.AppInfo.get_all()
            if info.get_id() and info.should_show()
        }
        for desktop_id in COSMIC_SHORTCUTS:
            info = desktop_app(desktop_id)
            if info:
                apps[desktop_id] = info
        names = {desktop_id: info.get_display_name() for desktop_id, info in apps.items()}
        names.update(DOCK_APPLETS)
        for desktop_id, name in sorted(names.items(), key=lambda pair: pair[1].casefold()):
            if desktop_id in already_pinned:
                continue
            row = Gtk.ListBoxRow()
            row.desktop_id = desktop_id
            row.app_name = name
            row.add(Gtk.Label(label=row.app_name, xalign=0, margin=7))
            listing.add(row)
        listing.set_filter_func(lambda row: search.get_text().casefold() in row.app_name.casefold())
        search.connect("search-changed", lambda _: listing.invalidate_filter())
        listing.connect("row-selected", lambda _, row: add_button.set_sensitive(row is not None))
        listing.connect("row-activated", lambda *_: dialog.response(Gtk.ResponseType.OK))
        dialog.show_all()
        response = dialog.run()
        selected = listing.get_selected_row()
        if response == Gtk.ResponseType.OK and selected:
            kind = "applet" if selected.desktop_id in DOCK_APPLETS else "app"
            self.pins.append({"kind": kind, "target": selected.desktop_id})
            self.refresh_pins(len(self.pins) - 1)
        dialog.destroy()

    def confirm(self, question, detail, accept):
        dialog = Gtk.MessageDialog(
            transient_for=self, modal=True, message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.CANCEL, text=question, secondary_text=detail,
        )
        dialog.add_button(accept, Gtk.ResponseType.OK)
        response = dialog.run()
        dialog.destroy()
        return response == Gtk.ResponseType.OK

    def toggle_dock(self):
        if self.mode == "enable":
            self.run("disable")
        elif self.confirm("Replace the stock COSMIC dock?",
                          "Turning COSMIC Glass off restores your stock dock.", "Turn On"):
            self.run("enable")

    def show_advanced(self):
        if self.pending:
            self.status.set_text("Apply your changes before opening Advanced Preferences.")
            return
        self.run("preferences")

    def uninstall(self):
        if self.confirm("Uninstall COSMIC Glass Dock?",
                        "Restores your stock dock, then removes the Glass app and its data.", "Uninstall"):
            self.run("uninstall")

    def run(self, action, payload=None):
        if self.busy:
            return
        self.busy = True
        self.layout.set_sensitive(False)
        self.status.set_text("Working…")
        flags = Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE
        if payload is not None:
            flags |= Gio.SubprocessFlags.STDIN_PIPE
        try:
            process = Gio.Subprocess.new([str(CONTROLLER), action], flags)
            process.communicate_utf8_async(json.dumps(payload) if payload is not None else None,
                                           None, self.finished, action)
        except GLib.Error as error:
            self.busy = False
            self.layout.set_sensitive(True)
            self.status.set_text(error.message)

    def finished(self, process, result, action):
        self.busy = False
        self.layout.set_sensitive(True)
        try:
            _, output, errors = process.communicate_utf8_finish(result)
            if not process.get_successful():
                self.status.set_text(errors.strip() or "The dock command failed.")
            elif action == "get-settings":
                self.load(json.loads(output))
                self.run("status")
            elif action in ("status", "enable", "preview"):
                self.mode = json.loads(output)["mode"]
                self.status.set_text({
                    "enable": "COSMIC Glass is on",
                    "preview": "Preview is on. The stock dock is available.",
                    "stopped": "COSMIC Glass is off",
                    "stopping": "COSMIC Glass is stopping…",
                }[self.mode])
                self.toggle.set_label("Turn Off" if self.mode == "enable" else "Turn On")
                self.preview.set_label("Stop Preview" if self.mode == "preview" else "Preview")
                self.preview.set_sensitive(self.mode != "enable")
            elif action == "uninstall":
                self.destroy()
            elif action == "apply-settings":
                self.values.update(self.pending)
                self.pending.clear()
                self.status.set_text("Dock settings saved.")
            else:
                self.run("status")
        except (ValueError, GLib.Error) as error:
            self.status.set_text(str(error))
        self.apply_button.set_sensitive(bool(self.pending) and not self.busy)


class GlassApplication(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="io.github.cosmic_glass.Dock")

    def do_activate(self):
        window = self.get_active_window() or GlassWindow(self)
        window.present()


if __name__ == "__main__":
    GlassApplication().run()
