"""check_build.py: phase 7 gate. Exit 0 only when the text checks pass, the English build boots, every write in it is
one the build is meant to make, and every translated line reads back off the built disc.

    python -X utf8 tools/check_build.py

1. tools/check.py (tests, text lint with control codes, graphics) and tools/build.py.
2. Disc: only SLPS_013.55, DATAFILE.DAT and TIM.PAK differ, and inside them only the listed ranges.
3. Text: each field holds its encoded English; each talk and drum table entry points at rows that spell its message.
4. docs/polish.md has no open item. 5. The boot route ends on a picture."""
import json
import re
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np

import batches
import build
import encode
import extract
import gfx
import insert
import latin
import markers
import messages
import movie
import re_scan
from str_frames import root_files

ROOT = Path(__file__).resolve().parents[1]
BUILT = ROOT / "build/foxjunction_en.bin"
PY = [sys.executable, "-X", "utf8"]
EXE_RAM, OVERLAY_RAM = 0x8000F800, 0x80141418


def files(disc_path):
    with disc_path.open("rb") as disc:
        where = root_files(disc)
        return where, {name: extract.read_extent(disc, lba, size // 2048)
                       for name, (lba, size) in where.items() if name in ("SLPS_013.55", "DATAFILE.DAT")}


def diff_positions(old, new):
    if len(old) != len(new):
        raise SystemExit(f"a file changed size: {len(old)} -> {len(new)}")
    return np.flatnonzero(np.frombuffer(old, np.uint8) != np.frombuffer(new, np.uint8))


def outside(changed, allowed):
    """Changed offsets in no allowed (start, end) range."""
    ok = np.zeros(len(changed), bool)
    for a, b in allowed:
        ok |= (changed >= a) & (changed < b)
    return changed[~ok]


def allowed_ranges(entries):
    exe = [(a - EXE_RAM, b - EXE_RAM) for a, b in ((0x80052CE0, 0x800532B8), (0x80055120, 0x80055128))]
    data = []

    def span(bank, a, b):
        if bank == "exe":
            exe.append((a, b))
        else:
            base = entries[int(bank)][0] * 2048
            data.append((base + a, base + b))

    for stem, blocks in extract.BANKS.items():
        for (start, kind), (end, _) in zip(blocks, blocks[1:]):
            if not kind.startswith("-"):
                span(stem.split("_")[0], start, end)
    for bank, (tables, *_) in messages.POOLS.items():
        for start, count, size, field, _, _ in tables:
            span(bank.split("_")[0], start + field, start + count * size)
    for name, (path, off, _) in gfx.IMAGES.items():
        bank = insert.GFX_FILES[path.name]
        picture = gfx.Picture(path, off)
        span("exe" if bank is None else str(bank), off, off + len(picture.packed()))
    # name entry (tools/asm/name.asm) and the movie player (tools/asm/movie.asm)
    for a, b in ((0x80143CF4, 0x80143DCC), (0x80145E80, 0x80145EA4), (0x80146028, 0x80146128),
                 (0x801461A0, 0x801461EC), (0x8014624C, 0x801462D4)):
        span("1425", a - OVERLAY_RAM, b - OVERLAY_RAM)
    for a, b in ((0x80141A28, 0x80141A2C), (0x80141DAC, 0x80141DB0), (0x8014166C, 0x80141670),
                 (0x8014187C, 0x80141884), (movie.BASE, movie.LIMIT)):
        span(str(movie.ENTRY), a - OVERLAY_RAM, b - OVERLAY_RAM)
    return exe, data


def check_movie(where, problems):
    """TIM.PAK: only the video data of the wall copies, and their sectors' EDC is right."""
    lba, size = where["TIM.PAK"]
    with build.DISC.open("rb") as a, BUILT.open("rb") as b:
        a.seek(lba * 2352)
        b.seek(lba * 2352)
        old, new = a.read(size // 2048 * 2352), b.read(size // 2048 * 2352)
    sectors = sorted({int(p) // 2352 for p in diff_positions(old, new)})
    table = []
    for i in range(256):
        for _ in range(8):
            i = i >> 1 ^ (0xD8018001 if i & 1 else 0)
        table.append(i)
    for s in sectors:
        raw = new[s * 2352:(s + 1) * 2352]
        magic, _, _, frame = struct.unpack_from("<IHHI", raw, 24)
        edc = 0
        for byte in raw[16:2072]:
            edc = edc >> 8 ^ table[(edc ^ byte) & 255]
        if not (s >= movie.CREDITS_AT and magic == 0x80010160 and frame in movie.COPIES):
            problems.append(f"TIM.PAK sector {s} changed")
        if edc != struct.unpack_from("<I", raw, 2072)[0]:
            problems.append(f"TIM.PAK sector {s}: wrong EDC")
    if not sectors:
        problems.append("TIM.PAK: no wall copy")


def check_writes(problems):
    where, new = files(BUILT)
    _, old = files(build.DISC)
    if BUILT.stat().st_size != build.DISC.stat().st_size:
        problems.append("the disc changed size")
    # every sector outside the three files is the original's
    mine = [(lba, lba + size // 2048) for name, (lba, size) in where.items()
            if name in ("SLPS_013.55", "DATAFILE.DAT", "TIM.PAK")]
    with build.DISC.open("rb") as a, BUILT.open("rb") as b:
        sector = 0
        while chunk := a.read(2352 * 1024):
            other = b.read(len(chunk))
            if chunk != other:
                for s in sorted({int(p) // 2352 + sector for p in diff_positions(chunk, other)}):
                    if not any(x <= s < y for x, y in mine):
                        problems.append(f"disc sector {s} changed, outside the three files")
                        break
            sector += 1024
    entries, _ = re_scan.index(old["SLPS_013.55"], len(old["DATAFILE.DAT"]))
    exe, data = allowed_ranges(entries)
    for name, allowed in (("SLPS_013.55", exe), ("DATAFILE.DAT", data)):
        stray = outside(diff_positions(old[name], new[name]), allowed)
        if len(stray):
            problems.append(f"{name}: {len(stray)} bytes changed outside the allowed ranges, first {stray[0]:#x}")
    check_movie(where, problems)
    return entries, new


def read_back(data):
    """Disc bytes of paired Latin and Japanese cells back to text."""
    return data.replace(b"\x7f", b"%").decode("cp932")


def check_text(entries, new, problems):
    def bank_bytes(bank):
        if bank == "exe":
            return new["SLPS_013.55"]
        start, count = entries[int(bank)]
        return new["DATAFILE.DAT"][start * 2048:(start + count) * 2048]

    checked = 0
    for stem, (rows, script) in insert.script().items():
        bank = stem.split("_")[0]
        data = bank_bytes(bank)
        pooled = set()
        if stem in messages.POOLS:
            tables, box, _, _ = messages.POOLS[stem]
            members = [r for r in rows if r["box"] == box]
            pooled = {r["id"] for r in members}
            stride = members[1]["offset"] - members[0]["offset"]
            base, width = members[0]["offset"], members[0]["max"]
            original = extract.original()[bank]
            heads = {e["id"]: e for e in script}
            for (pos, first, end, _, _), (_, a, b, _, _) in zip(messages.spans(original, tables),
                                                               messages.spans(data, tables)):
                want = []
                for i in range(first, end):
                    row = members[i]
                    if row.get("msg", row["id"]) == row["id"]:
                        e = heads[row["id"]]
                        want += messages.wrap(e["en"] or e["jp"], 999)
                got = [read_back(data[base + i * stride:base + i * stride + width]) for i in range(a, b)]
                if " ".join(want).split() != " ".join(got).split():
                    problems.append(f"{stem} table entry {pos:#x}: rows {a}-{b} read {' '.join(got)[:60]!r}")
                checked += 1
        for e in script:
            row = e["_row"]
            if row["id"] in pooled or row["box"] in ("name_grid", "compass") or not e["en"]:
                continue
            want = encode.fields(row, e["en"])[0]
            if data[row["offset"]:row["offset"] + len(want)] != want:
                problems.append(f"{row['id']}: the disc doesn't hold {e['en']!r}")
            checked += 1
    grid = b"".join(latin.pair(c) for c in markers.GRID)
    if bank_bytes("1425")[0x8878:0x8878 + len(grid)] != grid:
        problems.append("name grid not on the disc")
    print(f"{checked} fields and table entries read back")


def main():
    for cmd in (PY + ["tools/check.py"], PY + ["tools/build.py"]):
        if subprocess.run(cmd, cwd=ROOT).returncode:
            return 1
    problems = []
    entries, new = check_writes(problems)
    check_text(entries, new, problems)
    open_items = re.findall(r"^\s*- \[ \].{0,60}", (ROOT / "docs/polish.md").read_text(encoding="utf-8"), re.M)
    problems += [f"docs/polish.md open: {line}" for line in open_items]
    if subprocess.run(PY + ["tools/skill.py", "emu.py", "build/foxjunction_en.cue", "--out", "work/qa/smoke",
                            "--route", "tools/routes/boot.txt", "--smoke"], cwd=ROOT).returncode:
        problems.append("the build fails the boot smoke test")
    print("\n".join(problems[:40]) or "build ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
