# Desktop changes and recovery

## What changes on your account

| Operation | User-level files and behavior |
| --- | --- |
| Deploy | Installs the app under `${XDG_DATA_HOME:-~/.local/share}/cosmic-glass`. The App Library symlink lives under `${XDG_DATA_HOME:-~/.local/share}/applications`. The login symlink lives under `${XDG_CONFIG_HOME:-~/.config}/autostart`. Both point to launchers inside the installed app folder. |
| Preview | Starts a separate dock surface. The stock dock profile stays active. Starting a session can first complete older pending recovery. |
| Turn On | Waits for the overlay and COSMIC window tracking to be ready. The controller snapshots the stock setup in `state/recovery.json` and temporarily removes the Dock entry from the user's COSMIC panel list. If COSMIC supplied the list from system defaults, the controller creates a user override to make that change. A marker inside the app records the next-login preference. |
| Settings | Stores preferences, engine data, logs, and cache beneath the installed folder's `state` directory. Settings changes use a restart with a rollback attempt if the new dock cannot become ready. |

With standard XDG paths the temporarily changed file is `~/.config/cosmic/com.system76.CosmicPanel/v1/entries`. The controller uses the user's systemd session and local COSMIC/Wayland interfaces. The installer runs as the current user.

## Recovery and uninstall

**Turn Off** restores the original entries file or removes the temporary override when the original came from system defaults. If necessary, Glass asks COSMIC to restart its per-user panel process and checks for the stock dock applets. **Uninstall** restores the dock first, then removes the install folder and registrations.

After a forced shutdown, a subsequent Glass startup can replay the recovery journal. An external modification to the same entries file can block automatic recovery. The controller retains the journal in that case so the saved and current states can be reviewed. When that conflict occurs, keep the current COSMIC file and recovery journal. Compare the intended panel list with the saved original before editing anything. If the external change should survive, reconcile it deliberately with the stock Dock entry. To retry the controller's original restore, first back up the external file separately and restore the controller-written temporary list, then run recovery. Avoid deleting the package or journal manually when recovery is pending. Use the [troubleshooting steps](GUIDE.md#verify-the-download-or-troubleshoot).

## Downloads and network behavior

The terminal install fetches the archive and its SHA-256 checksum from GitHub. Comparing the checksum detects a mismatch against the published value. It is not a digital signature or independent proof of who created the archive.

The audited controller, desktop launch, and recovery paths use local files, local sockets, and the desktop session. Update checks are off in the packaged defaults. This review did not audit all optional upstream applets or applications you launch from the dock for network activity.
