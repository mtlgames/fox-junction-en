"""sjis_dump.py: every NUL-terminated Shift-JIS string in the EXE and the overlays, one per line.

    python -X utf8 tools/sjis_dump.py [--out work/recon/strings.tsv]

Columns: file, offset, byte length, string (control bytes shown as <xx>). Recon only: run tools/re_scan.py
--split work/datafile first."""
import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# files that carry text, with the span scanned (None = whole file)
FILES = ["work/disc/tree/SLPS_013.55", "work/datafile/1424.bin", "work/datafile/1425.bin", "work/datafile/1426.bin",
         "work/datafile/1429.bin", "work/datafile/1430.bin", "work/datafile/1431.bin", "work/datafile/1432.bin"]
# printable ASCII, the control bytes a string might carry, or a Shift-JIS pair; ended by NUL
STRING = re.compile(rb"(?:[\x09\x0a\x0d\x20-\x7e]|[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc])+(?=\x00)")
JAPANESE = re.compile("[\u3000-\u30ff\u4e00-\u9fff\uff00-\uffef]")


def strings(data):
    for m in STRING.finditer(data):
        try:
            text = m.group().decode("cp932")
        except UnicodeDecodeError:
            continue
        if len(JAPANESE.findall(text)) >= 2:
            yield m.start(), len(m.group()), text


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT / "work" / "recon" / "strings.tsv")
    a = ap.parse_args()
    rows = []
    for name in FILES:
        found = list(strings((ROOT / name).read_bytes()))
        for off, size, text in found:
            shown = re.sub(r"[\x00-\x1f]", lambda m: f"<{ord(m.group()):02x}>", text)
            rows.append(f"{Path(name).name}\t{off:#x}\t{size}\t{shown}")
        print(Path(name).name, len(found), "strings", sum(len(t) for _, _, t in found), "chars")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text("\n".join(rows) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
