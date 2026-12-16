# COSMIC Glass Dock user guide

A floating dock for **Pop!_OS 24.04 LTS on x86-64 with COSMIC Wayland**. It brings macOS-inspired hover magnification and auto-hide to the COSMIC desktop. This is an independent project based on [Docking](https://github.com/edumucelli/docking).

![Glass Dock with the Files icon highlighted on a dark background](glass-dock.png)

The preview shows the actual dock renderer on a sample background. The dock can use a fully transparent shelf.

## On a COSMIC desktop

![Glass Dock on Pop!_OS with a transparent shelf and magnified app icons](glass-dock-desktop.webp)

This desktop capture shows the wallpaper through the dock and the icons growing around the pointer. A small dot under an icon indicates an open app.

## Download and install

The package contains the installer and runtime files you need to use Glass Dock.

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

### Install from the terminal

On Pop!_OS 24.04 with COSMIC Wayland and an x86-64 processor, paste this block into a terminal. It downloads the package and its checksum, checks the download, then installs Glass Dock for your account.

```sh
(
    set -e
    download_dir=$(mktemp -d)
    trap 'rm -rf -- "$download_dir"' EXIT
    cd "$download_dir"
    base=https://github.com/notharshagithub/mac-dock/raw/refs/heads/main/downloads
    curl -fsSLO "$base/cosmic-glass-pop-os-amd64.tar.xz"
    curl -fsSLO "$base/SHA256SUMS"
    sha256sum -c SHA256SUMS
    tar -xJf cosmic-glass-pop-os-amd64.tar.xz
    cd cosmic-glass
    ./glassctl deploy
)
```

Open **COSMIC Glass Dock** from the App Library after installation. If `curl` or `xz` is missing, install `curl` and `xz-utils` through APT and run the block again.

## Use and customize

- **Appearance** controls icon size, hover zoom, the theme, and dock position.
- **Behavior** controls auto-hide, animation timing, running apps, and click actions.
- **Pinned Apps** lets you add, remove, and reorder icons. Open unpinned apps can appear while they're running.
- **Apply Changes** saves your settings. Right-click the dock and choose **Preferences** to reopen them.

**Turn On** enables startup at future COSMIC logins. **Turn Off** restores the stock COSMIC dock and keeps Glass off the next time you sign in. **Uninstall** in the settings window restores the stock dock and removes the installed app, its settings, and its login and App Library registrations.

Glass shows one dock at a time. It can use its own applets and the COSMIC Launcher, Workspaces, and Applications shortcuts. Arbitrary stock COSMIC panel applets stay with the stock dock.

## How it works

- `glassctl` installs and supervises the app in the graphical user session. It journals the COSMIC dock profile before changing it and restores the original profile when Glass turns off.
- `settings.py` provides the GTK 3 settings window. `preferences.py` validates settings changes.
- `session.py` connects the bundled Docking engine to Glass Dock's controller.
- The rendering and window stack uses **Python 3.12, GTK 3, PyGObject, Cairo, gtk-layer-shell and PyWayland**. COSMIC's Wayland protocols provide window tracking and actions.

These files are inside the downloadable package.

For troubleshooting, run `~/.local/share/cosmic-glass/glassctl status`. The most recent engine log lives in `~/.local/share/cosmic-glass/state/engine.log`.

## Credits and licensing

Glass Dock extends [Docking at commit 4b8d785](https://github.com/edumucelli/docking/tree/4b8d785bfb99c6ae5851a0f3c75a259a974ca316), licensed GPL-3.0-or-later. The package includes the Docking Python source and the Glass changes it runs. See [LICENSE](../LICENSE) and the `runtime/gtk-layer-shell-COPYRIGHT` notice inside the package. PyWayland, CFFI, and pycparser carry their own notices in the bundled runtime metadata. [gtk-layer-shell source package](https://launchpad.net/ubuntu/+source/gtk-layer-shell/0.8.2-1build2).

## Detailed user guide

### Try it before switching

After installing, open the settings app and choose **Preview**. Move your pointer across the dock to see how magnification feels, then try opening **Applications**, **Launcher**, and **Workspaces**. These shortcuts open COSMIC's own tools. Choose **Stop Preview** when you're finished. Select **Turn On** when you're ready to use Glass as your dock.

### Pick the appearance and behavior

| I want to… | Setting to use |
| --- | --- |
| See the wallpaper behind the icons | Choose **Clear** under **Appearance → Theme**. |
| Enlarge icons as the pointer passes over them | Enable **Magnify icons on hover** and adjust **Hover magnification (×)**. |
| Put the dock along a different edge or on a different screen | Use **Screen edge** and **Display** in **Appearance**. |
| Keep the dock visible all the time | Choose **Always visible** under **Behavior → Visibility**. |
| Have it slide away when idle | Choose **Slide away when idle**, then adjust the hide and reveal delays. |
| See apps only while they have an open window | Leave **Show open apps** on and **Show recently closed apps** off. Pinned launchers remain visible. |
| Keep the shelf limited to my pins | Turn **Show open apps** and **Show recently closed apps** off. |
| Pick a window when an app has several open | Set **Click a running app** to **Choose a window if several are open**. |

Select **Apply Changes** when you're done. For pin management, open **Pinned Apps**, choose **Add App…**, then use **Move Up** and **Move Down** to arrange the list. Select a pin and choose **Remove Pin** to unpin it. The application remains installed.

### Shut down, switch back, or uninstall

| Action | What happens |
| --- | --- |
| Close the settings window | The dock continues running in the current session. |
| Sign out or shut down after choosing **Turn On** | Glass starts again the next time you sign in to COSMIC. |
| Choose **Turn Off** | Glass closes and restores the original COSMIC dock. It stays off at subsequent logins. |
| Choose **Uninstall** | The control app restores the stock dock, then removes Glass Dock, its private settings, and its launcher registrations. |

## Architecture walkthrough

1. **The settings window submits changes.** `settings.py` collects staged edits and invokes the controller. `preferences.py` checks values before the controller saves them.
2. **The controller starts the engine and checks readiness.** `glassctl` launches the engine in the user's graphical session. `session.py` confirms the window is mapped through Wayland layer shell and that the COSMIC backend can track and activate windows.
3. **Glass temporarily replaces the stock dock.** The controller records the user's COSMIC profile and writes a temporary profile override that leaves the other panels available. For a new account using the system defaults, turning Glass off removes that override so COSMIC reads its defaults again.
4. **The renderer links pointer movement to icon geometry.** The Docking engine tracks the pointer, recalculates icon positions and scale, and draws the dock with Cairo. COSMIC's Wayland window protocols tell the engine which apps have open windows and allow actions such as focusing or minimizing them.
5. **Recovery restores the original dock.** The recovery journal stays inside the app's state directory until restoration is complete. `panel_reload.py` checks whether the native dock has returned and reloads the COSMIC panel if needed.

By default, the installed app lives at `~/.local/share/cosmic-glass/`. Its preferences are in `state/config/docking/dock.json`, the engine log is `state/engine.log`, and an in-progress replacement uses `state/recovery.json`. The App Library and COSMIC login entries link back into the app bundle.

## Verify the download or troubleshoot

**Check the archive.** Download [`SHA256SUMS`](../downloads/SHA256SUMS) next to the package and run the following command from that folder.

```sh
sha256sum -c SHA256SUMS
```

**Check your session.** Run `printf '%s\\n' "$XDG_CURRENT_DESKTOP" "$XDG_SESSION_TYPE"` from a terminal inside the desktop. The supported setup reports COSMIC and Wayland. If the settings app fails to open on a minimal install, check the GTK and Python dependencies in [Download and install](#download-and-install).

**Check whether the engine is running.** Open the settings window, or run:

```sh
~/.local/share/cosmic-glass/glassctl status
```

If startup fails, the installed app's `state/engine.log` can help identify missing dependencies or a compositor problem.

**Restore the stock dock after an interrupted session.** Start with **Turn Off** in the settings window. If Glass is already stopped and its status reports pending recovery, run:

```sh
~/.local/share/cosmic-glass/glassctl recover
```

## What was tested

The published package was downloaded and matched against the tested archive. The release was tested on Pop!_OS 24.04 LTS, x86-64, and COSMIC Wayland. The checks covered a fresh install into empty per-user directories, dock startup, restoration of the default COSMIC dock profile, and uninstall. The release also passed 13 automated tests for settings, recovery, and migration.
