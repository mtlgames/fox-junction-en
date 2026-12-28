"""review.py: run the review agent (docs/decisions.md D8) over pairs or chapter files, up to four at a time.

    python -X utf8 tools/review.py batch work/review/b001.txt ...              -> work/review/b001.report.md
    python -X utf8 tools/review.py story work/qa/story/chapters/x.txt ...      -> work/qa/story/reports/x.report.md

The reviewer can't open files, so its prompt holds the brief, glossary, style reference, synopsis and the text."""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
BRIEFS = {"batch": "reviewer-brief.md", "story": "story-reviewer-brief.md"}


def review(kind, path, spec):
    parts = [ROOT / "docs" / BRIEFS[kind], ROOT / "glossary.md", ROOT / "docs/style-reference.md",
             ROOT / "docs/synopsis.md", path]
    prompt = "\n\n".join(f"===== {p.name} =====\n{p.read_text(encoding='utf-8')}" for p in parts)
    folder = path.parent if kind == "batch" else ROOT / "work/qa/story/reports"
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / f"{path.stem}.report.md"
    p = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), spec, "--out",
                        str(out)], input=prompt, cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return out, p.returncode, (p.stdout + p.stderr)[-600:]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=BRIEFS)
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--agent", default="codex")
    a = ap.parse_args()
    failed = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        for out, code, log in pool.map(lambda p: review(a.kind, p.resolve(), a.agent), a.files):
            print(f"{out}: {'ok' if code == 0 else f'FAILED ({code}) {log}'}")
            failed += code != 0
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
