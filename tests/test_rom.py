"""The dump in rom/ is the one listed in rom.sha1 (skipped in a clone without the dump)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402


def test_dump_matches_listing():
    if not (ROOT / "rom" / "Fox Junction (Japan).bin").is_file():
        pytest.skip("no dump in rom/")
    check_rom.check()
