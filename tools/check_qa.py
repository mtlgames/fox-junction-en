"""check_qa.py: phase 8 gate. Exit 0 only when every string was shown in the QA tour or is waived with a reason, every
contact sheet of the tour has a current "ok" (or waived) verdict for this build, every text the original centres is
centred (docs/centred.tsv) and the build boots.

    python -X utf8 tools/check_qa.py     after tools/tour.py; it reads work/qa/ and doesn't rebuild
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = [sys.executable, "-X", "utf8", "tools/skill.py"]


def centred():
    """One inkbox.py command per line of docs/centred.tsv: case/shot, options, rects."""
    out = {}
    for line in (ROOT / "docs/centred.tsv").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            shot, options, rects = line.split("\t")[:3]
            out[f"centred: {shot}"] = ["inkbox.py", f"work/qa/run/en/{shot}.png", *rects.split(), *options.split()]
    return out


def main():
    checks = {
        "text coverage": ["textcover.py", "work/qa/cover", "build/strings.tsv", "--waive", "docs/text_unshown.tsv"],
        "sheet verdicts": ["qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts", "--polish",
                           "docs/polish.md"],
        "smoke": ["emu.py", "build/foxjunction_en.cue", "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt",
                  "--smoke"],
        **centred(),
    }

    def run(cmd):
        return subprocess.run(SKILL + cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")

    failed = 0
    with ThreadPoolExecutor(4) as pool:
        for name, p in zip(checks, pool.map(run, checks.values())):
            last = (p.stdout.strip() or p.stderr.strip()).splitlines()[-1:] or [""]
            print(f"{'ok  ' if p.returncode == 0 else 'FAIL'} {name}: {last[0]}")
            if p.returncode:
                failed += 1
                print((p.stdout + p.stderr).strip()[-3000:])
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
