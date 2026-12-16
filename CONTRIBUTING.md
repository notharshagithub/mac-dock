# Contributing

Use the [support guide](SUPPORT.md) for bugs and requests. Small improvements to instructions, accessibility, or error messages are welcome. Read the [code of conduct](CODE_OF_CONDUCT.md) before participating.

## Review and development

1. Fork the repository and work on a branch.
2. For an app change, extract the current archive into a scratch directory. It contains the Python sources Glass Dock runs, the bundled Docking engine, and the native libraries. The readable historical source tree at [`6d1ee0b`](https://github.com/notharshagithub/mac-dock/tree/6d1ee0b/cosmic-glass) is useful for comparison. Use the current archive as the starting point for runtime changes.
3. Keep a readable source diff for review. For code changes, show the changed source as a patch with the pull request or attach it through a branch. Coordinate changes to the package and checksum with the maintainer. Keep local user settings, logs, and native build intermediates out of the package.
4. Run the checks below and describe where you tested the change in the pull request. Include a COSMIC desktop test for changes to the engine, installer, or restoration behavior.

From the repository root run:

```sh
/usr/bin/python3 -B .github/checks/verify.py
```

The Python 3.12 check extracts the package into a temporary directory, verifies its layout and checksum, and runs the recovery tests against the extracted code. It works without a desktop session. The [release checklist](docs/RELEASING.md) covers manual COSMIC testing.
