"""check_translation.py: phase 6 gate. Exit 0 only when every line is translated and passes the text checks, a batch
review saw its current English with no Critical or Important finding left open (tools/review.py check), every chapter's current text passed the story review, and every graphics row draws in English and fits its place on the disc.

    python -X utf8 tools/check_translation.py

The chapter files are written again from script/ first, so a line edited after its review fails here."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
GATE, MANIFEST = PY + ["tools/skill.py", "qa_gate.py"], "work/qa/story/manifest.tsv"
STEPS = [  # each list runs in order, the lists side by side
    [PY + ["tools/batches.py", "lint"]],
    [PY + ["tools/review.py", "check"]],
    [PY + ["tools/gfx.py", "--check"]],
    [PY + ["tools/batches.py", "chapters"],
     GATE + ["init", MANIFEST, "work/qa/story/chapters", "--glob", "*.txt"],
     GATE + ["check", MANIFEST, "work/qa/story/verdicts"]],
]


def run(steps):
    out = []
    for cmd in steps:
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        out.append(f"== {' '.join(cmd[3:5])}: exit {p.returncode}\n{(p.stdout + p.stderr).strip()}")
        if p.returncode:
            return 1, "\n".join(out)
    return 0, "\n".join(out)


def main():
    with ThreadPoolExecutor() as pool:
        results = list(pool.map(run, STEPS))
    print("\n".join(text for _, text in results))
    return max(code for code, _ in results)


if __name__ == "__main__":
    sys.exit(main())
