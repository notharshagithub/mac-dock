# COSMIC Glass Dock

A transparent, macOS-inspired dock for **Pop!_OS 24.04 LTS, COSMIC Wayland, and x86-64**. Hover to magnify icons, pin your apps, and set the dock to slide away when idle.

![Glass Dock on a COSMIC desktop with the magnified Chrome, Files, and Brave icons](docs/glass-dock-desktop.webp)

**[Download the installer](downloads/cosmic-glass-pop-os-amd64.tar.xz)** · **[Install from the terminal](#install-from-the-terminal)** · **[Full user guide](docs/GUIDE.md)**

## Install and start

Download and extract the archive, open a terminal in the extracted `cosmic-glass` folder, then run `./glassctl deploy`. Installation is per user and runs without `sudo`.

Open **COSMIC Glass Dock** from the App Library. Use **Preview** to try it alongside the stock dock or **Turn On** to switch to Glass Dock.

### Install from the terminal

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

This checks the download against the published [SHA256 checksum](downloads/SHA256SUMS) before installing. The [user guide](docs/GUIDE.md#download-and-install) lists required GTK packages for minimal installations.

## Switch back to the stock dock

Choose **Turn Off** to restore the stock COSMIC dock and keep Glass off at future logins. Choose **Uninstall** to restore the stock dock and remove Glass Dock. See the [recovery instructions](docs/GUIDE.md#verify-the-download-or-troubleshoot) if a session was interrupted.

## Help and development

[FAQ](FAQ.md) · [Support](SUPPORT.md) · [Desktop safety](docs/DESKTOP-SAFETY.md) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## Project details

Glass Dock is based on [Docking](https://github.com/edumucelli/docking) and uses Python 3.12, GTK 3, Cairo, and COSMIC's Wayland protocols. See the [architecture walkthrough](docs/GUIDE.md#architecture-walkthrough) and [license](LICENSE).
