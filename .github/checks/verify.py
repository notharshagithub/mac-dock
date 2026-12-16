"""Verify the published package without starting the desktop application."""

import hashlib
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = "cosmic-glass-pop-os-amd64.tar.xz"
REQUIRED = {
    "glassctl", "glass-runtime", "settings.py", "session.py", "preferences.py",
    "panel_reload.py", "package-id", "defaults.json", "clear-glass.json",
    "upstream/LICENSE", "runtime/gtk-layer-shell-COPYRIGHT",
    "runtime/libgtk-layer-shell.so.0", "runtime/libgtk-layer-shell.so.0.8.2",
}


def verify_docs():
    readme = (ROOT / "README.md").read_text()
    terminal = readme.split("### Install from the terminal", 1)[1]
    script = re.search(r"```sh\n(.*?)```", terminal, re.S)
    if script is None:
        raise ValueError("README terminal installation block is missing")
    subprocess.run(["sh", "-n"], input=script.group(1), text=True, check=True)
    for path in ROOT.glob("*.md"):
        verify_links(path)
    for path in (ROOT / "docs").rglob("*.md"):
        verify_links(path)


def verify_links(path):
    for link in re.findall(r"\]\(([^) ]+)\)", path.read_text()):
        target = link.partition("#")[0]
        if target and "://" not in target and not (path.parent / target).exists():
            raise ValueError(f"{path.relative_to(ROOT)} has a missing link target {link}")


def verify_package(destination, downloads=ROOT / "downloads", filename=ARCHIVE):
    checksum = (downloads / "SHA256SUMS").read_text().split()
    archive = downloads / filename
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if checksum != [digest, filename]:
        raise ValueError("Package checksum does not match SHA256SUMS")
    with tarfile.open(archive, mode="r:xz") as bundle:
        members = {}
        for member in bundle:
            path = PurePosixPath(member.name)
            if path.is_absolute() or not path.parts or path.parts[0] != "cosmic-glass":
                raise ValueError(f"Archive member is outside the app folder: {member.name}")
            if ".." in path.parts or path in members:
                raise ValueError(f"Unsafe or duplicate archive member: {member.name}")
            if member.issym():
                if str(path) != "cosmic-glass/runtime/libgtk-layer-shell.so.0" or (
                    member.linkname != "libgtk-layer-shell.so.0.8.2"
                ):
                    raise ValueError(f"Unexpected archive link: {member.name}")
            elif not (member.isfile() or member.isdir()):
                raise ValueError(f"Unsupported archive member: {member.name}")
            if set(path.parts[1:2]) & {"state", "tests", "diagnostics"}:
                raise ValueError(f"Development or user state in archive: {member.name}")
            if "__pycache__" in path.parts or member.mode & 0o6000:
                raise ValueError(f"Unexpected cache or privileged mode: {member.name}")
            members[path] = member
        expected = {PurePosixPath("cosmic-glass", name) for name in REQUIRED}
        if missing := expected - members.keys():
            raise ValueError(f"Missing archive files: {sorted(map(str, missing))}")
        bundle.extractall(destination, filter="data")

    app = destination / "cosmic-glass"
    for name in ("glassctl", "glass-runtime", "Open COSMIC Glass Dock"):
        if not (app / name).stat().st_mode & 0o100:
            raise ValueError(f"Missing executable bit on {name}")
    for name in ("glass-runtime", "Open COSMIC Glass Dock"):
        subprocess.run(["sh", "-n", app / name], check=True)
    for path in (app / "glassctl", *app.rglob("*.py")):
        compile(path.read_bytes(), str(path.relative_to(app)), "exec")
    return app


def main():
    verify_docs()
    with tempfile.TemporaryDirectory(prefix="glass-dock-ci-") as directory:
        base = Path(directory)
        app = verify_package(base)
        tests = app / "tests"
        tests.mkdir()
        shutil.copy2(ROOT / ".github/checks/test_recovery.py", tests)
        subprocess.run(
            [sys.executable, "-B", "-m", "unittest", "discover", "-s", str(tests), "-v"],
            check=True,
        )
    print("Verified download, archive layout, shell and Python syntax, recovery tests and documentation links.")


if __name__ == "__main__":
    main()
