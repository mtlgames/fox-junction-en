"""messages.py: paragraphs spread over fixed-width rows (Tiz's talk rows and the message drums).

    python -X utf8 tools/messages.py mark    write "msg" (the first row's id) and "speaker" on every row of a message

The game addresses rows by index through tables (docs/re/text.md, Message tables), so a message may take more or
fewer rows than the Japanese as long as each pool's total holds. The build re-lays the rows and rewrites the tables.
In script/ the whole English paragraph sits on the message's first row."""
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"

# file offset, entries, bytes per entry, (first, last) field offsets, rows shown past `last`, speaker
TALK = [(0x6D84, 70, 8, 4, 0, "Tiz")]
DRUMS = [(0x5D2E8, 59, 6, 2, 2, "J.B."), (0x5D44C, 19, 6, 2, 2, "Silka"), (0x5D4C0, 21, 6, 2, 2, "Li-Li"),
         (0x5D540, 9, 6, 2, 2, ""), (0x5D578, 4, 6, 2, 2, "")]
RECIPES = 0x5D540  # parts lists: every row is its own record, never one paragraph
# bank: (tables, box, columns per row, rows per page)
POOLS = {"1425_menu": (TALK, "talk", 32, 3), "1429_drums": (DRUMS, "drum", 26, 2)}


def spans(data, tables):
    """[(table entry offset, first row, end row, speaker, table)] with end exclusive."""
    out = []
    for start, count, size, field, extra, who in tables:
        for i in range(count):
            pos = start + i * size
            first, last = struct.unpack_from("<2h", data, pos + field)
            out.append((pos + field, first, last + extra, who, start))
    return out


def wrap(text, cols):
    """Rows of at most cols half-width columns. [n] forces a break; fullwidth characters take two columns and must
    start on an even one (one cell holds two letters). A last row of one word takes another from the row above, if
    that leaves two there."""
    rows = []
    for part in text.split("[n]"):
        line, *words = part.split(" ")
        first = len(rows)
        for word in words:
            if line.strip() and columns(f"{line} {word}") > cols:
                rows.append(line)
                line = word
            else:
                line += f" {word}"
        if len(rows) > first and line and " " not in line and len(rows[-1].split()) > 2:
            above, word = rows[-1].rsplit(" ", 1)
            if word and columns(f"{word} {line}") <= cols:
                rows[-1], line = above, f"{word} {line}"
        rows.append(line)
    return rows


def columns(text):
    n = 0
    for c in text:
        n += 1 if c.isascii() else 2 + n % 2
    return n


def screen(text, cols):
    """The rows a box of cols half-width columns fills with a stored string, "\\n" for CR LF. The printers (1429
    0x8014E89C, EXE 0x8001A228) move on when the last cell is taken, before they look at the next code, and CR LF
    moves on again: after a full row it leaves an empty one. Padding takes rows too, and a code past the last row
    scrolls the box, so pass the field as stored."""
    rows, row = [], ""
    for i, part in enumerate(text.split("\n")):
        if i:
            if columns(row) >= cols:
                rows.append(row)
                row = ""
            rows.append(row)  # the row the CR LF is on
            row = ""
        for c in part:
            if columns(row + c) > cols:
                rows.append(row)
                row = ""
            row += c
    if row or not rows:
        rows.append(row)
    return rows


def mark():
    """Read the tables from the verified disc and tag the rows; safe to run again."""
    import extract
    files = extract.original()
    for bank, (tables, box, _, _) in POOLS.items():
        path = SCRIPT / f"{bank}.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        rows = [r for r in doc if r["box"] == box]
        seen = {}
        for _, first, end, who, table in spans(files[bank.split("_")[0]], tables):
            for i in range(first, end):
                head = rows[i if table == RECIPES else first]["id"]
                if seen.setdefault(i, head) != head:
                    raise ValueError(f"{bank} row {i} is in two messages: {seen[i]}, {head}")
                rows[i]["msg"] = head
                rows[i]["speaker"] = who
        free = [r["id"] for i, r in enumerate(rows) if i not in seen]
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(f"{bank}: {len(rows)} rows, {len(set(seen.values()))} messages, not in a table: {free}")


if __name__ == "__main__":
    if sys.argv[1:] != ["mark"]:
        sys.exit(__doc__)
    mark()
