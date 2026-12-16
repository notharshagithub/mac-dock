# Frequently asked questions

**What setup is supported?** Pop!_OS 24.04 LTS on x86-64 with COSMIC Wayland. ARM, X11, and other desktops and distributions are outside the tested setup.

**Why Wayland?** Glass uses Wayland layer shell for its dock surface and COSMIC protocols to track, focus, minimize, and close windows. These are part of how the app works on COSMIC.

**What dependencies do I need?** The package uses the system Python 3.12, GTK 3, and PyGObject with Cairo. The [installation guide](docs/GUIDE.md#download-and-install) lists the APT packages if they are missing.

**How do I try or update the app?** Use **Preview** in the App Library settings app to try Glass alongside the stock dock. To update, extract a new verified package and run its `./glassctl deploy`. The installer stops the previous running instance before replacing the bundle and copies recognized app state. Reopen the control app to check whether Glass is active and turn it on if needed.

**How do I get transparency or magnification?** Choose **Clear** under **Appearance → Theme** for a transparent shelf. Enable **Magnify icons on hover** and adjust the factor in the same tab.

**Why are other app icons appearing?** When **Show open apps** is enabled, apps with open windows can appear alongside pins. Turn off both **Show open apps** and **Show recently closed apps** to limit the shelf to pins.

**How do I get my stock dock back?** Use **Turn Off**. **Uninstall** restores the stock dock and removes Glass Dock. If an interruption leaves recovery pending, see the [recovery guide](docs/DESKTOP-SAFETY.md#recovery-and-uninstall).

**What can differ from the stock dock?** Glass displays one dock at a time and uses its own applets. The stock COSMIC Launcher, Applications, and Workspaces can be opened from shortcuts. Arbitrary native COSMIC dock applets need the stock dock.
