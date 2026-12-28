"""check_recon.py: phase 1 proof. Re-checks the findings in docs/re/ against the unpacked disc; exit 1 on any miss.

    python -X utf8 tools/check_recon.py

Needs work/disc/tree/ (dumpsxiso). Takes about a minute (decodes every compressed image)."""
import struct
import sys

import ctim
import re_scan

BASE_EXE = 0x8000F800
SLOT_A, SLOT_B = 0x80141418, 0x801BA4A8
OVERLAYS = {1425: SLOT_A, 1429: SLOT_A, 1426: SLOT_B, 1430: SLOT_B}
# (file, first offset, record size, records) of fixed-width text tables, docs/re/text.md
RECORDS = [(1429, 0x5BC04, 17, 6), (1429, 0x5C168, 53, 2), (1429, 0x5D665, 27, 12), (1425, 0x6FB5 - 1, 33, 8)]
# graphics-text rows of docs/re/graphics.md: (file, offset, width, height, bits)
IMAGES = [("exe", 0x48DB0, 160, 40, 4), ("exe", 0x494F8, 160, 40, 4), ("exe", 0x49BF8, 160, 40, 4),
          (1426, 0x13B8, 832, 512, 4), (1427, 0x0, 640, 509, 8), (1408, 0x0, 320, 248, 8)]
TEXT = [("exe", 0x5E338, 0x5E6CA), (1425, 0x8C, 0x1FC), (1425, 0x6FB4, 0x89EC), (1429, 0x6A8, 0x812),
        (1429, 0x5BBC0, 0x5D2CC), (1429, 0x5D5A8, 0x611CA), (1429, 0x61D20, 0x62A62)]

failures = []


def expect(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        failures.append(what)


def jal_hit_rate(code, base):
    """Share of the calls into the overlay itself that land on a function start when loaded at base."""
    words = struct.unpack_from(f"<{len(code) // 4}I", code)
    starts = {i * 4 for i, w in enumerate(words) if w >> 16 == 0x27BD and w & 0x8000}
    starts |= {i * 4 + 8 for i, w in enumerate(words) if w == 0x03E00008}
    targets = {(w & 0x3FFFFFF) << 2 | 0x80000000 for w in words if w >> 26 == 3}
    own = [t for t in targets if base <= t < base + len(code)]
    return (sum(t - base in starts for t in own) / len(own) if own else 0), len(own)


def main():
    exe = (re_scan.TREE / "SLPS_013.55").read_bytes()
    dat = (re_scan.TREE / "DATAFILE.DAT").read_bytes()
    table, _end = re_scan.index(exe, len(dat))
    expect(len(table) == 1433 and table[-1][0] + table[-1][1] == len(dat) // 2048, "DATAFILE index: 1433 entries")
    entry = {i: dat[s * 2048:(s + n) * 2048] for i, (s, n) in enumerate(table)}
    entry["exe"] = exe

    for number, base in OVERLAYS.items():
        rate, count = jal_hit_rate(entry[number], base)
        expect(count >= 5 and rate >= 0.8, f"overlay {number} at {base:#x}: {rate:.0%} of {count} own calls hit")

    krom = struct.pack("<I", 3 << 26 | (0x80055120 & 0x0FFFFFFF) >> 2)
    expect(exe[0x80019700 - BASE_EXE:0x80019730 - BASE_EXE].find(krom) >= 0, "glyph routine calls Krom2RawAdd")

    for name, first, end in TEXT:
        chunks = [c for c in entry[name][first:end].split(b"\0") if len(c) >= 2 and (0x81 <= c[0] <= 0x9F or c[:2] == b"%s")]
        good = sum(1 for c in chunks if c.decode("cp932", "ignore").encode("cp932") == c)
        expect(chunks and good / len(chunks) > 0.95, f"text {name} {first:#x}-{end:#x}: {good}/{len(chunks)} decode")

    for name, first, size, count in RECORDS:
        rows = [entry[name][first + i * size:first + (i + 1) * size] for i in range(count)]
        expect(all(r[-1] == 0 and 0 not in r[:-1] for r in rows), f"{name} {first:#x}: {count} records of {size}")

    for name, off, width, height, bits in IMAGES:
        t = ctim.parse(entry[name], off)
        found = t and (t["w"] * 16 // ctim.depth(t), t["h"], ctim.depth(t))
        expect(found == (width, height, bits), f"image {name} {off:#x}: {width}x{height} {bits}bpp")
    total = sum(1 for i in range(len(table)) for _ in ctim.scan(entry[i])) + sum(1 for _ in ctim.scan(exe))
    expect(total == 1413, f"compressed TIMs decoded: {total}")

    print(f"{len(failures)} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
