"""check_build.py: phase 7 gate. Exit 0 only when the one-command check passes (tools/check.py: tests, text lint,
graphics, and tools/verify_build.py on a fresh English build), docs/polish.md has no open item and the boot route
ends on a picture.

    python -X utf8 tools/check_build.py
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]


def main():
    if subprocess.run(PY + ["tools/check.py"], cwd=ROOT).returncode:
        return 1
    problems = []
    open_items = re.findall(r"^\s*- \[ \].{0,60}", (ROOT / "docs/polish.md").read_text(encoding="utf-8"), re.M)
    problems += [f"docs/polish.md open: {line}" for line in open_items]
    if subprocess.run(PY + ["tools/skill.py", "emu.py", "build/foxjunction_en.cue", "--out", "work/qa/smoke",
                            "--route", "tools/routes/boot.txt", "--smoke"], cwd=ROOT).returncode:
        problems.append("the build fails the boot smoke test")
    print("\n".join(problems) or "build ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
