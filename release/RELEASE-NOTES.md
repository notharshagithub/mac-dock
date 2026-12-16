# COSMIC Glass Dock 1.0.0-rc.1

The first proposed numbered release candidate brings a transparent, macOS-inspired dock to Pop!_OS. It supports hover magnification, auto-hide, pins and running-app indicators, COSMIC shortcuts, and a settings window with Preview and stock dock restoration.

## Candidate changes

- Active upgrades resume the previous dock mode after a successful install.
- The transient service uses the invoking application's XDG paths for settings and recovery.
- The package identifies its version and includes a native dependency inventory and additional license notices.

## Compatibility

The test target is **Pop!_OS 24.04 LTS, COSMIC Wayland, x86-64**. The dock displays on one selected monitor at a time. It offers its own applets and shortcuts into COSMIC. Arbitrary stock COSMIC dock applets require the stock dock.

See [installation, upgrade, and rollback](INSTALL.md). Verify the archive against `SHA256SUMS` before extracting it. **Turn Off** restores the COSMIC dock. **Uninstall** restores the dock and removes Glass Dock from the account.

Read the [desktop safety guide](../docs/DESKTOP-SAFETY.md), [native dependency inventory](../docs/NATIVE-DEPENDENCIES.md), and [security reporting policy](../SECURITY.md) before redistributing this candidate. This is a pre-release candidate pending approval and a full logout/login test.
