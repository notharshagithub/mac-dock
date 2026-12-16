# Support

Start with the [FAQ](FAQ.md) and [recovery instructions](docs/GUIDE.md#verify-the-download-or-troubleshoot). Search [existing issues](https://github.com/notharshagithub/mac-dock/issues) before opening a [bug report or feature request](https://github.com/notharshagithub/mac-dock/issues/new/choose).

For a bug report, include the download tag or commit if known, the Pop!_OS version, the desktop session, the CPU architecture, and the smallest sequence that reproduces the issue. These commands can help:

```sh
lsb_release -ds
uname -m
printf '%s\n' "$XDG_CURRENT_DESKTOP" "$XDG_SESSION_TYPE"
~/.local/share/cosmic-glass/glassctl status
```

If helpful, read the engine log at `~/.local/share/cosmic-glass/state/engine.log` and share a short excerpt around the error. Remove usernames, home-directory paths, window titles, credentials, and private URLs. Keep the recovery journal and complete config files private.

Use the [security policy](SECURITY.md) for vulnerabilities.
