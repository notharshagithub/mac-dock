"""Build and check the private candidate without altering the public archive."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from verify import ROOT, verify_package

with tempfile.TemporaryDirectory(prefix="glass-rc-check-") as directory:
    temporary = Path(directory)
    artifacts = temporary / "artifacts"
    subprocess.run(["sh", "-n", ROOT / "release/build-candidate.sh"], check=True)
    subprocess.run([ROOT / "release/build-candidate.sh", artifacts], check=True)
    archive, = artifacts.glob("*.tar.xz")
    app = verify_package(temporary / "expanded", artifacts, archive.name)
    version = (app / "VERSION").read_text().strip()
    assert version == "1.0.0-rc.1" and f"-{version}-" in archive.name
    assert subprocess.check_output([app / "glassctl", "--version"], text=True).strip().endswith(version)
    for file in (ROOT / "release/notices").iterdir():
        assert file.read_bytes() == (app / "runtime/third-party-notices" / file.name).read_bytes()
    tests = app / "tests"
    tests.mkdir()
    for name in ("test_recovery.py", "test_candidate.py"):
        shutil.copy2(ROOT / ".github/checks" / name, tests)
    subprocess.run(
        [sys.executable, "-B", "-m", "unittest", "discover", "-s", str(tests), "-v"],
        check=True,
    )
