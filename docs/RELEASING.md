# Release process

The current public installer lives in [downloads](../downloads). It is an unversioned download from a mutable branch. Use this process for the first numbered release after maintainer approval.

1. Review the changes in a pull request. Record user-facing changes and known limitations in the [changelog](../CHANGELOG.md).
2. Choose a semantic version such as `v1.0.0`. On the reviewed commit, record the exact app source and native dependency versions. Build the install archive from that source, including the notices and corresponding source for anything shipped under copyleft terms. Make the source and any needed reproducibility materials available with the release.
3. Compute `SHA256SUMS` from the exact artifact to be uploaded. Run `/usr/bin/python3 -B .github/checks/verify.py` against the candidate package under its expected local filename before publication.
4. Run the manual compatibility checks below. Save the log and tested package SHA-256.
5. After approval, tag the reviewed commit and create the GitHub Release manually. Attach the versioned archive, checksum, and corresponding source. Include compatibility, install steps, known limitations, and the test summary in the notes.
6. Download the release artifacts through the public links and verify their digests. Update the README and terminal instructions to point at the verified versioned artifact.

CI validates pull requests and pushes. It never publishes a release or validates desktop behavior on an Ubuntu runner.

## Local 1.0.0-rc.1 build

The candidate can be built without touching the current download or publishing to GitHub:

```sh
./release/build-candidate.sh /path/to/review-artifacts
/usr/bin/python3 -B .github/checks/verify_candidate.py
```

The builder verifies the immutable baseline digest, applies the reviewed patch, and adds the version and supplemental notices. [The input manifest](../release/UPSTREAM-INPUTS.tsv) records native and source checksums. [Candidate notes](../release/RELEASE-NOTES.md) and [installation instructions](../release/INSTALL.md) are ready for review. The versioned artifacts stay separate from the public downloads.

## Manual compatibility checklist

Use Pop!_OS 24.04 LTS on x86-64 with COSMIC Wayland. Record display count and scaling, plus the COSMIC versions if available.

- Verify the link and checksum, then extract into an empty directory.
- Deploy from a fresh user profile. Open the App Library entry and try **Preview**.
- Use **Turn On**. Verify hover magnification, auto-hide, pins, and focusing a live test window.
- Sign out and back in. Verify that enabled Glass returns at login and that **Turn Off** is remembered.
- Use **Turn Off** and compare the stock panel profile and applets with the baseline. Test both a customized profile and an account using system defaults.
- Simulate an unexpected engine exit in a disposable profile and confirm recovery.
- Upgrade from the previous published build. Check retained settings, pins, and the App Library entry.
- Uninstall, then confirm that the stock dock works and the app bundle and registrations have been removed.
