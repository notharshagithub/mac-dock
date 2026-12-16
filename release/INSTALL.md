# COSMIC Glass Dock 1.0.0-rc.1

This candidate targets **Pop!_OS 24.04 LTS on x86-64 with COSMIC Wayland**. Use a disposable account or test environment for release-candidate testing.

In the directory containing the archive and its checksum, run:

```sh
sha256sum -c SHA256SUMS
tar -xJf cosmic-glass-dock-1.0.0-rc.1-pop-os-amd64.tar.xz
cd cosmic-glass
./glassctl deploy
```

For a checksum file covering both release archives, obtain both files before running the check. The package uses GTK 3, Python 3.12, and PyGObject with Cairo. If the GTK bindings are missing, install the `python3-gi`, `python3-gi-cairo`, and `gir1.2-gtk-3.0` APT packages first.

Open **COSMIC Glass Dock** from the App Library. Choose **Preview** to try it, **Turn On** to replace the stock dock, or **Turn Off** to restore the stock dock. **Uninstall** restores the stock dock and removes the app and its per-user settings.

## Upgrade or roll back

An upgrade uses the same `./glassctl deploy` command. Keep the older verified archive and save a copy of the app's `state/config/docking` folder if you want a separate preferences backup. For a rollback, choose **Turn Off**, extract the older verified archive in a separate directory, and run that copy's `./glassctl deploy`. Open the settings window afterward and turn Glass back on if desired.

If recovery is pending, keep the app installed and run `~/.local/share/cosmic-glass/glassctl recover` after the replacement is stopped. If COSMIC settings changed externally, recovery can retain the journal and stop for review. Follow the [desktop recovery guide](https://github.com/notharshagithub/mac-dock/blob/main/docs/DESKTOP-SAFETY.md).
