"""re_scan.py: recon helper. Reads the unpacked disc, prints the DATAFILE.DAT index and where Shift-JIS text sits.

    python -X utf8 tools/re_scan.py [--split work/datafile] [--min 4]

The index in SLPS_013.55 follows the name "\\DATAFILE.DAT;1": u16 pairs (start sector, sector count), 2048 bytes a
sector. --split writes each entry to its own file."""
import argparse
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "work" / "disc" / "tree"
SECTOR = 2048
SJIS = rb"(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc])"
KANA = re.compile("[\u3041-\u3096\u30a1-\u30fa]")


def index(exe, size):
    """[(start, count)] from the EXE; entries are contiguous, so stop at the first that isn't."""
    name = b"\\DATAFILE.DAT;1"
    pos = exe.index(name) + len(name) + 1
    pos += -pos % 4
    out, want = [], 0
    while want * SECTOR < size:
        start, count = struct.unpack_from("<HH", exe, pos)
        if start != want & 0xFFFF:
            break
        out.append((want, count))
        want += count
        pos += 4
    return out, pos


def runs(data, least):
    for m in re.finditer(SJIS + rb"{%d,}" % least, data):
        try:
            text = m.group().decode("cp932")
        except UnicodeDecodeError:
            continue
        if len(KANA.findall(text)) * 3 >= len(text):
            yield m.start(), text


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--split", type=Path)
    ap.add_argument("--min", type=int, default=4)
    a = ap.parse_args()
    exe = (TREE / "SLPS_013.55").read_bytes()
    dat = (TREE / "DATAFILE.DAT").read_bytes()
    table, end = index(exe, len(dat))
    last = table[-1][0] + table[-1][1] if table else 0
    print(f"{len(table)} entries, table ends at EXE {end:#x}, covers {last} of {len(dat) // SECTOR} sectors")
    if a.split:
        a.split.mkdir(parents=True, exist_ok=True)
    found = list(runs(exe, a.min))
    print(f"EXE: {len(found)} runs", [(hex(o), t[:24]) for o, t in found[:8]])
    for i, (start, count) in enumerate(table):
        part = dat[start * SECTOR:(start + count) * SECTOR]
        if a.split:
            (a.split / f"{i:04d}.bin").write_bytes(part)
        found = list(runs(part, a.min))
        if found:
            chars = sum(len(t) for _, t in found)
            print(f"{i:04d} sec {start:#x}+{count} head {part[:8].hex()} runs {len(found)} chars {chars} "
                  f"at {found[0][0]:#x}-{found[-1][0]:#x} {found[0][1][:20]}")


if __name__ == "__main__":
    main()
