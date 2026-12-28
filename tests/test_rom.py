"""Verify the supported dump and rebuild every sector (skipped in a clone without the dump)."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_disc_identity():
    if not (ROOT / "rom" / "Fox Junction (Japan).bin").is_file():
        pytest.skip("no dump in rom/")
    subprocess.run([sys.executable, "-X", "utf8", "tools/build.py", "--identity"], cwd=ROOT, check=True)
