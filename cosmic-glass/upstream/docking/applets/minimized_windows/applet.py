"""Restore individual minimized windows using the native window service."""
from gi.repository import Gtk

from docking.applets.base import Applet, load_theme_icon
from docking.applets.popup import prepare_menu_popup
from docking.i18n import _


class MinimizedWindowsApplet(Applet):
    id = "minimized_windows"
    name = _("Minimized Windows")
    icon_name = "window-minimize-symbolic"

    def __init__(self, icon_size, config):
        super().__init__(icon_size, config)
        self._windows = None
        self._watch = None
        self._menu = None
        self.present()

    def create_icon(self, size):
        return load_theme_icon(name=self.icon_name, size=size) or load_theme_icon(
            name="preferences-desktop-workspaces", size=size,
        )

    def set_services(self, services):
        if services.windows is self._windows:
            return
        self._unwatch()
        self._windows = services.windows
        self._update()

    def start(self, notify):
        super().start(notify)
        if self._windows is not None and self._watch is None:
            self._watch = self._windows.watch(self._update)
        self._update()

    def stop(self):
        if self._menu is not None:
            self._menu.popdown()
        self._unwatch()
        super().stop()

    def _unwatch(self):
        if self._watch is not None:
            self._windows.unwatch(self._watch)
            self._watch = None

    def _minimized(self):
        if self._windows is None:
            return ()
        return tuple(
            row for row in self._windows.list_all_windows()
            if row.minimized and row.can_activate and not row.skip_taskbar
        )

    def _update(self):
        count = len(self._minimized())
        if count != self.item.badge_count:
            self.item.badge_count = count
            self.item.badge_visible = bool(count)
            if self._notify:
                self._notify()

    def get_menu_items(self):
        rows = []
        for snapshot in self._minimized():
            row = Gtk.MenuItem(label=snapshot.title or _("Untitled window"))
            row.connect("activate", lambda _, key=snapshot.id: self._windows.activate(key))
            rows.append(row)
        if not rows:
            empty = Gtk.MenuItem(label=_("No minimized windows"))
            empty.set_sensitive(False)
            rows.append(empty)
        return rows

    def on_clicked(self):
        if self._menu is not None:
            self._menu.popdown()
            return
        menu = Gtk.Menu()
        self._menu = menu
        for row in self.get_menu_items():
            menu.append(row)
        menu.connect("hide", self._menu_hidden)
        menu.show_all()
        prepare_menu_popup(menu, self.popup_anchor)
        menu.popup_at_pointer(None)

    def _menu_hidden(self, menu):
        self._menu = None
