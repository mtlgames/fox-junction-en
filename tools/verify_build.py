"""verify_build.py: build the English disc once and check what is on it. tools/check.py runs this, so the pre-commit
hook does too.

    python -X utf8 tools/verify_build.py

1. Disc: the original's size; only SLPS_013.55, DATAFILE.DAT and TIM.PAK differ.
2. Writes: every changed byte is in the build's write log (build/writes/, checked against the clean original by
   romdiff: no overlaps, nothing overwritten later) and in the ranges listed here.
3. Read-back: each field holds its encoded English, each talk and drum table entry spells its message, and every
   picture, compass pair, assembly patch, subtitle cue, credit card and wall copy is the intended one.
4. Widths: the rows as built fit their boxes (docs/boxes.tsv, the skill's boxes.py).
5. Japanese: the skill's jp_left.py finds nothing in the built EXE and overlays beyond script/jp_known.tsv."""
import argparse
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

import build
import encode
import extract
import gfx
import insert
import latin
import messages
import movie
import re_scan
import romdiff
import sites
import widths
from skill import SKILL
from str_frames import root_files

ROOT = Path(__file__).resolve().parents[1]
BUILT = ROOT / "build/foxjunction_en.bin"
PY = [sys.executable, "-X", "utf8"]
EXE, DATA, PAK = insert.FILES
OVERLAY_RAM = sites.OVERLAY_RAM
XA = 2336  # bytes a sector of TIM.PAK as unpacked: subheader, data, EDC and ECC
WALL_COPIES = range(3, 13)  # the black credits frames the empty wall goes over (docs/re/movie.md)
# rows the game wraps by itself: (columns, rows)
PAGED = {"battle": (32, 3), "memory_card": (32, 3), "name_grid": (30, 6),
         **{g: (26, 2) for g in ("description", "assembly", "destination", "bearings", "option_help")}}
SCANNED = (EXE, "1424", "1425", "1426", "1429", "1430", "1431", "1432")  # the program files tools/sjis_dump.py reads


def disc_files(path):
    """The three files off a raw disc image, in the form dumpsxiso unpacks them."""
    with path.open("rb") as disc:
        where = root_files(disc)
        out = {name: extract.read_extent(disc, where[name][0], where[name][1] // 2048) for name in (EXE, DATA)}
        lba, size = where[PAK]
        disc.seek(lba * 2352)
        raw = disc.read(size // 2048 * 2352)
    out[PAK] = b"".join(raw[i + 16:i + 2352] for i in range(0, len(raw), 2352))
    return out


def entries_of(files):
    return re_scan.index(files[EXE], len(files[DATA]))[0]


def bank(files, name):
    """"exe" or a DATAFILE entry number."""
    if name == "exe":
        return files[EXE]
    start, count = entries_of(files)[int(name)]
    return files[DATA][start * 2048:(start + count) * 2048]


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


def allowed_ranges(old):
    """(ranges of the EXE, ranges of DATAFILE.DAT) the build may change, listed apart from the write log."""
    entries = entries_of(old)
    exe = sites.offsets("exe")
    data = []

    def span(name, a, b):
        if name == "exe":
            exe.append((a, b))
        else:
            base = entries[int(name)][0] * 2048
            data.append((base + a, base + b))

    for stem, blocks in extract.BANKS.items():
        for (start, kind), (end, _) in zip(blocks, blocks[1:]):
            if not kind.startswith("-"):
                span(stem.split("_")[0], start, end)
    for name, (tables, *_) in messages.POOLS.items():
        for start, count, size, field, _, _ in tables:
            for i in range(count):  # the two row numbers only: the records also hold face, voice and drum codes
                at = start + i * size + field
                span(name.split("_")[0], at, at + 4)
    rows = gfx.table("intro.tsv")
    for name, (which, off, _) in gfx.IMAGES.items():
        span(which, off, off + len(gfx.draw(name, bank(old, which), rows)[1]))
    # name entry (tools/asm/name.asm), drum codes (battle.asm), the movie player (movie.asm) and the player's data
    for which in ("1425", "1429", str(movie.ENTRY)):
        for a, b in sites.offsets(which):
            span(which, a, b)
    span(str(movie.ENTRY), movie.BASE - OVERLAY_RAM, movie.LIMIT - OVERLAY_RAM)
    return exe, data


def wall_sectors(pak):
    """[(offset, chunk)] of TIM.PAK's sectors the wall copies go into: credits frames 3 to 12 of the original."""
    return [(at, i) for frame in WALL_COPIES
            for i, at in enumerate(movie.video_sectors(pak, movie.CREDITS_AT, frame))]


def check_writes(old, new, writes):
    """writes: {file: [(offset, original, new, writer)]} as insert.insert() returns them."""
    problems = []
    pak = bytearray(new[PAK])
    allowed_pak = []
    for at, _ in wall_sectors(old[PAK]):  # the frame's size, the header's copy of its start, the picture
        allowed_pak += [(at + 20, at + 24), (at + 28, at + 36), (at + 40, at + 40 + 2016)]
        if len(pak) == len(old[PAK]):  # mkpsxiso makes the EDC and ECC again; check_disc tests the EDC
            pak[at + 2056:at + XA] = old[PAK][at + 2056:at + XA]
    for name, built in ((EXE, new[EXE]), (DATA, new[DATA]), (PAK, bytes(pak))):
        if len(built) != len(old[name]):
            problems.append(f"{name} changed size")
            continue
        problems += [f"{name} {e}" for e in romdiff.check(old[name], built, [], writes[name])[0][:10]]
    exe, data = allowed_ranges(old)
    for name, built, allowed in ((EXE, new[EXE], exe), (DATA, new[DATA], data), (PAK, bytes(pak), allowed_pak)):
        stray = outside(diff_positions(old[name], built), allowed)
        if len(stray):
            problems.append(f"{name}: {len(stray)} bytes changed outside the allowed ranges, first {stray[0]:#x}")
    return problems


def read_back(data):
    """Disc bytes of paired Latin and Japanese cells back to text."""
    return data.replace(b"\x7f", b"%").decode("cp932")


def blank(data, at, width):
    return not data[at:at + width].decode("cp932").strip(" 　\0")


def check_text(old, new):
    problems, checked = [], 0
    for stem, (rows, script) in insert.script().items():
        name = stem.split("_")[0]
        data = bank(new, name)
        pooled = set()
        if stem in messages.POOLS:
            tables, box, _, _ = messages.POOLS[stem]
            members = [r for r in rows if r["box"] == box]
            pooled = {r["id"] for r in members}
            stride = members[1]["offset"] - members[0]["offset"]
            base, width = members[0]["offset"], members[0]["max"]
            heads = {e["id"]: e for e in script}
            before = bank(old, name)
            for (pos, first, end, _, _), (_, a, b, _, _) in zip(messages.spans(before, tables),
                                                               messages.spans(data, tables)):
                if box == "talk":  # the game writes into the rows a talk message ends on blank: they must stay
                    keep = 0
                    while keep < end - first and blank(before, base + (end - 1 - keep) * stride, width):
                        keep += 1
                    if keep and (b - a != end - first or not all(
                            blank(data, base + (b - 1 - i) * stride, width) for i in range(keep))):
                        problems.append(f"{stem} table entry {pos:#x}: lost the {keep} blank rows the game writes into")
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
    print(f"{checked} fields and table entries read back")
    return problems


def check_resources(old, new):
    """Everything that isn't a line of text, against what it should be, made again from the original."""
    problems = []
    rows = gfx.table("intro.tsv")
    for name, (which, off, _) in gfx.IMAGES.items():
        want = gfx.draw(name, bank(old, which), rows)[1]
        if bank(new, which)[off:off + len(want)] != want:
            problems.append(f"picture {name} is not on the disc")
    for stem, (script_rows, _) in insert.script().items():
        for row in script_rows:
            if not (want := insert.letters(row)):
                continue
            if bank(new, stem.split("_")[0])[row["offset"]:row["offset"] + len(want)] != want:
                problems.append(f"{row['id']}: the {row['box']} letters are not on the disc")
    player = str(movie.ENTRY)
    for label, which, make in (("paired-letter renderer", "exe", insert.renderer_code),
                               ("name entry", "1425", insert.name_entry_code),
                               ("drum code", "1429", insert.drum_code), ("movie player", player, movie.code)):
        want, runs = make(bank(old, which))
        got = bank(new, which)
        missing = [a for a, b in runs if got[a:b] != want[a:b]]
        if missing or not runs:
            problems.append(f"{label}: {len(missing)} of {len(runs)} patched ranges are not on the disc")
    if movie.data() not in bank(new, player):
        problems.append("subtitle cues and credit cards are not on the disc")
    pak = old[PAK]
    picture, start = movie.frame_data(pak, movie.video_sectors(pak, movie.CREDITS_AT, movie.WALL_FRAME))
    size = struct.pack("<I", len(picture))
    for frame in WALL_COPIES:  # every sector of the frame: the same size, header copy and padded share of the picture
        for i, at in enumerate(movie.video_sectors(pak, movie.CREDITS_AT, frame)):
            got = new[PAK][at + 20:at + 24], new[PAK][at + 28:at + 36], new[PAK][at + 40:at + 40 + 2016]
            if got != (size, start, picture[i * 2016:(i + 1) * 2016].ljust(2016, b"\0")):
                problems.append(f"credits frame {frame} is not a copy of the wall")
                break
    return problems


def check_files(old, new, writes):
    return check_writes(old, new, writes) + check_text(old, new) + check_resources(old, new)


def check_disc(old_path, new_path):
    """Sector level: nothing outside the three files changed, and TIM.PAK's changed sectors carry a right EDC."""
    problems = []
    if new_path.stat().st_size != old_path.stat().st_size:
        return ["the disc changed size"]
    with old_path.open("rb") as disc:
        where = root_files(disc)
    mine = [(lba, lba + size // 2048) for name, (lba, size) in where.items() if name in insert.FILES]
    table = []
    for i in range(256):
        for _ in range(8):
            i = i >> 1 ^ (0xD8018001 if i & 1 else 0)
        table.append(i)
    pak_start, pak_end = where[PAK][0], where[PAK][0] + where[PAK][1] // 2048
    with old_path.open("rb") as a, new_path.open("rb") as b:
        sector = 0
        while chunk := a.read(2352 * 1024):
            other = b.read(len(chunk))
            if chunk != other:
                for s in sorted({int(p) // 2352 for p in diff_positions(chunk, other)}):
                    at = sector + s
                    if not any(x <= at < y for x, y in mine):
                        problems.append(f"disc sector {at} changed, outside the three files")
                    elif pak_start <= at < pak_end:
                        raw = other[s * 2352:(s + 1) * 2352]
                        edc = 0
                        for byte in raw[16:2072]:
                            edc = edc >> 8 ^ table[(edc ^ byte) & 255]
                        if edc != struct.unpack_from("<I", raw, 2072)[0]:
                            problems.append(f"disc sector {at}: wrong EDC")
            sector += 1024
    return problems[:20]


def screen_lines(group, text, words=()):
    """(the lines the game draws, what is wrong with them); text: the field as stored, padding and all; words: the
    English words, none of which may be cut."""
    if group not in PAGED:
        return [part.rstrip(" 　") for part in text.split("\n")], []
    cols, limit = PAGED[group]
    lines, bad = messages.screen(text, cols), []
    for line, after in zip(lines, lines[1:]):
        if (after[:1].strip() and messages.columns(line + after[0]) > cols and line[-1:].strip()
                and line.split()[-1] + after.split()[0] in words):
            bad.append(f"breaks mid-word after {line!r}")
    if len(lines) > limit:
        bad.append(f"takes {len(lines)} rows of {limit}")
    return [line.rstrip(" 　") for line in lines], bad


def box_text(old, new):
    """(boxes.py's text table of the rows as they are on the built disc, problems found on the way)"""
    out, problems = ["#id\tgroup\tjp\ten"], []
    for stem, (rows, entries) in insert.script().items():
        name = stem.split("_")[0]
        before, after = bank(old, name), bank(new, name)
        english = {e["id"]: set(e["en"].replace("[n]", " ").split()) for e in entries}
        for row in rows:
            a, b = row["offset"], row["offset"] + row["max"]
            if after[a:b] == before[a:b]:
                continue  # left as it was: blank, or Japanese that jp_left.py reports
            data = after[a:b].rstrip(b"\0").replace(b"\x7f", b"%%" if "%s" in row["jp"] else b"%").decode("cp932")
            group = widths.group(row)
            try:
                jp = widths.expand(row, row["jp"])
                en = widths.expand(row, data)
            except (ValueError, TypeError) as e:
                problems.append(f"{row['id']}: format arguments differ ({e})")
                continue
            jp = "\\n".join(part.rstrip(" 　") for part in jp.split("\n"))
            if group == "compass":  # pairs of letters copied one at a time into a message
                for i in range(len(row["jp"])):
                    out.append(f"{row['id']}#{i}\t{group}\t{row['jp'][i]}\t{latin.pair(insert.COMPASS[row['jp'][i]]).decode()}")
                continue
            lines, bad = screen_lines(group, en, english.get(row["id"], ()))
            problems += [f"{row['id']}: {b}" for b in bad]
            joined = "\\n".join(lines)
            out.append(f"{row['id']}\t{group}\t{jp}\t{joined}")
    return "\n".join(out) + "\n", problems


def check_boxes(old, new):
    text, problems = box_text(old, new)
    out = ROOT / "work/qa/boxes_en.tsv"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8", newline="\n")
    p = subprocess.run(PY + [f"{SKILL}/scripts/boxes.py", str(out), "docs/boxes.tsv", "--root", "."], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    print((p.stdout + p.stderr).strip())
    return problems + (["the built rows fail the box gate"] if p.returncode else [])


def known_japanese():
    """{file: [(offset, reason)]} from script/jp_known.tsv."""
    out = {}
    for line in (ROOT / "script/jp_known.tsv").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            name, offset, reason = line.split("\t")
            if not reason.strip():
                raise SystemExit(f"script/jp_known.tsv: no reason for {name} {offset}")
            out.setdefault(name, []).append((offset, reason))
    return out


def text_ranges(name):
    """The declared text blocks of one program file, as jp_left.py --ranges lines."""
    which = "exe" if name == EXE else name
    return [f"{start:x}-{end - 1:x}" for stem, blocks in extract.BANKS.items() if stem.split("_")[0] == which
            for (start, kind), (end, _) in zip(blocks, blocks[1:]) if not kind.startswith("-")]


def check_japanese(new):
    """Whole files for text with kana; the declared text blocks again for kanji-only names."""
    problems, known = [], known_japanese()
    with tempfile.TemporaryDirectory() as tmp:
        for name in SCANNED:
            path = Path(tmp) / name
            path.write_bytes(bank(new, "exe" if name == EXE else name))
            (skip := Path(tmp) / "known.txt").write_text("".join(f"{o} {why}\n" for o, why in known.get(name, [])),
                                                         encoding="utf-8")
            scans = [[]]
            if ranges := text_ranges(name):
                (banks := Path(tmp) / "ranges.txt").write_text("\n".join(ranges), encoding="utf-8")
                scans.append(["--kanji-runs", "--min", "2", "--ranges", str(banks)])
            for extra in scans:
                p = subprocess.run(PY + [f"{SKILL}/scripts/jp_left.py", str(path), "--sjis", "--known", str(skip),
                                         *extra], capture_output=True, text=True, encoding="utf-8", errors="replace")
                if p.returncode:
                    problems.append(f"Japanese left in {name}:\n" + "\n".join((p.stdout + p.stderr).splitlines()[:15]))
    return problems


def load_writes():
    return {name: romdiff.load_writes(ROOT / "build/writes" / f"{name}.txt") for name in insert.FILES}


def check_debug_off(old, new):
    """Prove no debug warp, string viewer, or phase-5 marker build leaked into the built disc."""
    problems = []
    for addr in (0x800151A0, 0x800151D4, 0x80014F2C):  # boot intro/scroll/menu JALs that warp.lua patches in RAM
        off = addr - 0x8000F800
        if new[EXE][off:off + 4] != old[EXE][off:off + 4]:
            problems.append(f"EXE {addr:#x} modified (debug boot/menu hook present)")
    for tag, blob in ((EXE, new[EXE]), (DATA, new[DATA])):
        for marker in (b"[exe_", b"[1425_", b"[1429_", b"[1430_"):
            if marker in blob:
                problems.append(f"{tag} contains marker text {marker!r}")
    problems += check_writes(old, new, load_writes())
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jp-only", action="store_true", help="run only the leftover-Japanese check on build/")
    ap.add_argument("--debug-off", action="store_true", help="verify no debug hooks or markers exist in build/")
    args = ap.parse_args(argv)
    if args.jp_only:
        problems = check_japanese(disc_files(BUILT))
        print("\n".join(problems[:40]) or "jp_left ok")
        return 1 if problems else 0
    if args.debug_off:
        old, new = disc_files(build.DISC), disc_files(BUILT)
        problems = check_debug_off(old, new)
        print("\n".join(problems[:40]) or "debug_off ok")
        return 1 if problems else 0
    build.build(identity=False)
    old, new = disc_files(build.DISC), disc_files(BUILT)
    problems = check_disc(build.DISC, BUILT) + check_files(old, new, load_writes())
    problems += check_boxes(old, new) + check_japanese(new)
    print("\n".join(problems[:40]) or "disc ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
