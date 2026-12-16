# COSMIC Glass Dock

A floating dock for **Pop!_OS 24.04 LTS on x86-64 with COSMIC Wayland**. It brings macOS-inspired hover magnification and auto-hide to the COSMIC desktop. This is an independent project based on [Docking](https://github.com/edumucelli/docking).

![Glass Dock with the Files icon highlighted on a dark background](docs/glass-dock.png)

The preview shows the actual dock renderer on a sample background. The dock can use a fully transparent shelf.

## Download and install

1. Download [the Pop!_OS x86-64 package](https://github.com/notharshagithub/mac-dock/raw/refs/heads/main/downloads/cosmic-glass-pop-os-amd64.tar.xz).
2. Open a terminal in the download folder and run:

   ```sh
   tar -xJf cosmic-glass-pop-os-amd64.tar.xz
   cd cosmic-glass
   ./glassctl deploy
   ```

3. Open **COSMIC Glass Dock** in the COSMIC App Library. Choose **Preview** to see it alongside the stock dock, or **Turn On** to use it in place of the stock dock.

Installation is per user and requires no administrator access. The app uses the system Python 3.12, GTK 3 and PyGObject. On a minimal Pop!_OS install, install the runtime packages first if they are missing:

```sh
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0
```

Use the COSMIC desktop session when launching the app. This package targets Pop!_OS 24.04 on Intel and AMD PCs. Other distributions, X11 sessions, and ARM were outside the test scope.

## Use and customize

- **Appearance** controls icon size, hover zoom, the theme, and dock position.
- **Behavior** controls auto-hide, animation timing, running apps, and click actions.
- **Pinned Apps** lets you add, remove, and reorder icons. Open unpinned apps can appear while they're running.
- **Apply Changes** saves your settings. Right-click the dock and choose **Preferences** to reopen them.

**Turn On** enables startup at future COSMIC logins. **Turn Off** restores the stock COSMIC dock and keeps Glass off the next time you sign in. **Uninstall** in the settings window restores the stock dock and removes the installed app, its settings, and its login and App Library registrations.

Glass shows one dock at a time. It can use its own applets and the COSMIC Launcher, Workspaces, and Applications shortcuts. Arbitrary stock COSMIC panel applets stay with the stock dock.

## How it works

- [`glassctl`](cosmic-glass/glassctl) installs and supervises the app in the graphical user session. It journals the COSMIC dock profile before changing it and restores the original profile when Glass turns off.
- [`settings.py`](cosmic-glass/settings.py) provides the GTK 3 settings window. [`preferences.py`](cosmic-glass/preferences.py) validates settings changes.
- [`session.py`](cosmic-glass/session.py) connects the [vendored Docking engine](cosmic-glass/upstream/docking) to Glass Dock's controller.
- The rendering and window stack uses **Python 3.12, GTK 3, PyGObject, Cairo, gtk-layer-shell and PyWayland**. COSMIC's Wayland protocols provide window tracking and actions.

Run the recovery and settings tests from a source checkout:

```sh
/usr/bin/python3 -B -m unittest discover -s cosmic-glass/tests -v
./build-package.sh
```

For troubleshooting, run `~/.local/share/cosmic-glass/glassctl status`. The most recent engine log lives in `~/.local/share/cosmic-glass/state/engine.log`.

## Credits and licensing

Glass Dock extends [Docking at commit 4b8d785](https://github.com/edumucelli/docking/tree/4b8d785bfb99c6ae5851a0f3c75a259a974ca316), licensed GPL-3.0-or-later. The Docking source and Glass changes are included here. See [LICENSE](LICENSE) and [runtime notices](cosmic-glass/runtime/gtk-layer-shell-COPYRIGHT). PyWayland, CFFI, and pycparser carry their own notices in the bundled runtime metadata. [gtk-layer-shell source package](https://launchpad.net/ubuntu/+source/gtk-layer-shell/0.8.2-1build2).
