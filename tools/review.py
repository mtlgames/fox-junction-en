"""review.py: run the review agent (docs/decisions.md D8) over pairs or chapter files, up to four at a time.

    python -X utf8 tools/review.py batch work/review/b001.txt ...              -> work/review/b001.report.md
    python -X utf8 tools/review.py story work/qa/story/chapters/x.txt ...      -> work/qa/story/reports/x.report.md
    python -X utf8 tools/review.py todo s01      -> work/review/s01.txt: every line whose current English no batch
                                                    review has seen (new, or edited since)
    python -X utf8 tools/review.py check         exit 1 while such a line exists, or a line still reads as it did when
                                                 a batch review called it Critical or Important; a finding we disagree
                                                 with needs a row in docs/review_rulings.tsv (id, English, reason)

The reviewer can't open files, so its prompt holds the brief, glossary, style reference, synopsis and the text."""
import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import batches
from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
REVIEWS = ROOT / "work/review"
RULINGS = ROOT / "docs/review_rulings.tsv"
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


def flagged(report):
    """Ids named at the start of a finding under the report's Critical and Important headings."""
    out, serious = set(), False
    for line in report.splitlines():
        if line.startswith("#"):
            serious = bool(re.search(r"Critical|Important", line))
        elif serious and line.startswith("- "):
            out |= set(re.findall(r"\w+", line[2:].split(" - ")[0]))
    return out


def reviewed():
    """Per finished batch review, oldest first: (name, {id: digest of the English it saw}, ids it flagged)."""
    done = []
    for report in REVIEWS.glob("*.report.md"):
        pairs = report.with_name(report.name.replace(".report.md", ".txt"))
        hashes = Path(f"{pairs}.hashes")
        if hashes.exists() and report.stat().st_mtime >= pairs.stat().st_mtime:  # else the text changed after it
            done.append((report.stat().st_mtime, pairs.stem, dict(r[:2] for r in batches.read_tsv(hashes)),
                         flagged(report.read_text(encoding="utf-8"))))
    return [d[1:] for d in sorted(done, key=lambda d: d[0])]


def shipped():
    return {k: e["en"] for k, e in batches.index().items() if e.get("en")}


def unseen(english, reviews):
    return [k for k, en in english.items() if not any(seen.get(k) == batches.digest(en) for _, seen, _ in reviews)]


def open_findings(english, reviews):
    """[(id, review)]: the last review to see this very English called it Critical or Important."""
    out = []
    for k, en in english.items():
        last = [(name, ids) for name, seen, ids in reviews if seen.get(k) == batches.digest(en)][-1:]
        out += [(k, name) for name, ids in last if k in ids]
    return out


def check():
    english, reviews = shipped(), reviewed()
    rows = [r for r in batches.read_tsv(RULINGS) if not r[0].startswith("#")] if RULINGS.exists() else []
    ruled = {(r[0], r[1]) for r in rows if len(r) == 3 and r[2].strip()}
    bad = [f"{k}: no batch review has seen {english[k]!r}" for k in unseen(english, reviews)]
    bad += [f"{k}: {name} calls {english[k]!r} Critical or Important: fix it or rule on it in {RULINGS.name}"
            for k, name in open_findings(english, reviews) if (k, english[k]) not in ruled]
    print(f"{len(english)} English lines, {len(reviews)} batch reviews, {len(bad)} problems")
    print("\n".join(bad[:100]))
    return 1 if bad else 0


def todo(name):
    ids = unseen(shipped(), reviewed())
    if not ids:
        print("every line has been reviewed")
        return 0
    (batches.TL / f"{name}.tsv").write_text("".join(f"{k}\n" for k in ids), encoding="utf-8", newline="\n")
    return batches.pairs([name], REVIEWS / f"{name}.txt")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=[*BRIEFS, "todo", "check"])
    ap.add_argument("files", nargs="*")
    ap.add_argument("--agent", default="codex")
    a = ap.parse_args()
    if a.kind == "check":
        return check()
    if not a.files:
        ap.error(f"{a.kind} needs a name")
    if a.kind == "todo":
        return todo(a.files[0])
    failed = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        for out, code, log in pool.map(lambda p: review(a.kind, Path(p).resolve(), a.agent), a.files):
            print(f"{out}: {'ok' if code == 0 else f'FAILED ({code}) {log}'}")
            failed += code != 0
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
