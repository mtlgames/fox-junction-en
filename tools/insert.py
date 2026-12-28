"""insert.py: put the English into an unpacked disc tree (tools/build.py calls insert()).

Text from script/*.json through encode.py (the bytes the check measured), the talk and drum rows laid out again with
their tables rewritten, the compass lookup table, the name-entry grid, the paired-letter renderer and the redrawn
pictures from gfx.py. Every write checks that the bytes it replaces are the original's."""
import struct
import subprocess
from pathlib import Path

import batches
import encode
import gfx
import latin
import markers
import messages
import movie
import re_scan

ROOT = Path(__file__).resolve().parents[1]
PAD = "　".encode("cp932")
COMPASS = dict(zip("東西南北　", "EWSN "))
NUL_PADDED = {"memory_card"}  # NUL-terminated messages: trailing spaces would run past the box
GFX_FILES = {"SLPS_013.55": None, "1426.bin": 1426, "1427.bin": 1427, "1408.bin": 1408, "0627.bin": 627}


class Tree:
    """The two files the text lives in, addressed by bank: "exe" or a DATAFILE entry number."""

    def __init__(self, tree):
        self.paths = {"exe": tree / "SLPS_013.55", "data": tree / "DATAFILE.DAT"}
        self.data = {k: bytearray(p.read_bytes()) for k, p in self.paths.items()}
        self.entries, _ = re_scan.index(bytes(self.data["exe"]), len(self.data["data"]))

    def place(self, bank, offset):
        if bank == "exe":
            return self.data["exe"], offset
        return self.data["data"], self.entries[int(bank)][0] * 2048 + offset

    def write(self, bank, offset, new, old):
        buf, pos = self.place(bank, offset)
        if buf[pos:pos + len(old)] != old or len(new) != len(old):
            raise ValueError(f"{bank}:{offset:#x}: not the original bytes, or a length change")
        buf[pos:pos + len(new)] = new

    def save(self):
        for key, path in self.paths.items():
            path.write_bytes(self.data[key])


def renderer(tree):
    """Assemble the paired-letter glyph routine into the EXE."""
    blob = tree / "latin.bin"
    blob.write_bytes(latin.font())
    subprocess.run([ROOT / "tools/armips/armips.exe", ROOT / "tools/asm/latin.asm", "-erroronwarning"],
                   cwd=tree, check=True)
    blob.unlink()


def overlay(stage, tree, entry, source_asm):
    """Assemble an armips file against one DATAFILE entry, opened as NNNN.bin."""
    start, count = tree.entries[entry]
    blob = stage / f"{entry}.bin"
    blob.write_bytes(tree.data["data"][start * 2048:(start + count) * 2048])
    subprocess.run([ROOT / "tools/armips/armips.exe", ROOT / "tools/asm" / source_asm, "-erroronwarning"],
                   cwd=stage, check=True)
    tree.data["data"][start * 2048:(start + count) * 2048] = blob.read_bytes()
    blob.unlink()


def source(row):
    return row["jp"].replace("[n]", "\r\n").encode("cp932")


def pad(row, data):
    room = row["max"] - len(data)
    if room < 0:
        raise ValueError(f"{row['id']}: {len(data)} bytes, the field holds {row['max']}")
    if row["box"] in NUL_PADDED:
        return data + bytes(room)
    if room % 2:
        raise ValueError(f"{row['id']}: odd number of bytes left")
    return data + PAD * (room // 2)


def script():
    """{bank file stem: (rows as stored, entries as translated)} for the JSON banks."""
    return {path.stem: (doc, entries) for path, doc, entries in batches.docs() if path.suffix == ".json"}


def layout(rows, entries, tables, data):
    """New rows for one pool and the table writes: ([bytes per row], [(offset, old, new)])."""
    heads = {e["id"]: e for e in entries}
    units = []  # (first original row, original row count, entry)
    for i, row in enumerate(rows):
        entry = heads.get(row.get("msg", row["id"]))
        if row.get("msg", row["id"]) == row["id"]:
            units.append((i, len(entry["_rows"]), entry))
    if [i for i, n, _ in units] != [sum(n for _, n, _ in units[:k]) for k in range(len(units))]:
        raise ValueError("a message's rows are not next to each other")
    lines = {i: [encode.cells(t) for t in encode.message({**e, "rows": n}, e["en"])] for i, n, e in units}
    need = sum(map(len, lines.values()))
    for i, n, e in reversed(units):  # rows no table shows are the reserve
        if need > len(rows) and "msg" not in rows[i]:
            need -= len(lines[i])
            lines[i] = []
    if need > len(rows):
        raise ValueError(f"{need} rows, the pool has {len(rows)}")
    out, start, end = [], {}, {}
    for i, n, e in units:
        start[i] = len(out)
        out += [pad(rows[i], line) for line in lines[i]]
        end[i + n] = len(out)
    out += [PAD * (rows[0]["max"] // 2)] * (len(rows) - len(out))
    writes = []
    for pos, first, stop, _, table in messages.spans(data, tables):
        extra = next(t[4] for t in tables if t[0] == table)
        new_first = start.get(first, need)
        new_stop = end[stop] if first < stop else new_first
        writes.append((pos, struct.pack("<2h", first, stop - extra), struct.pack("<2h", new_first, new_stop - extra)))
    return out, writes


def text(tree):
    banks = script()
    for stem, (rows, entries) in banks.items():
        bank = stem.split("_")[0]
        pooled = set()
        if stem in messages.POOLS:
            tables, box, _, _ = messages.POOLS[stem]
            members = [r for r in rows if r["box"] == box]
            pooled = {r["id"] for r in members}
            entry = tree.entries[int(bank)]
            data = bytes(tree.data["data"][entry[0] * 2048:(entry[0] + entry[1]) * 2048])
            new, writes = layout(members, [e for e in entries if e["box"] == box], tables, data)
            for row, line in zip(members, new):
                tree.write(bank, row["offset"], line, source(row))
            for pos, old, now in writes:
                tree.write(bank, pos, now, old)
        for e in entries:
            row = e["_row"]
            if row["id"] in pooled:
                continue
            if row["box"] == "name_grid":
                new = b"".join(latin.pair(c) for c in markers.GRID)
            elif row["box"] == "compass":
                new = b"".join(latin.pair(COMPASS[c]) for c in row["jp"])
            elif e["en"]:
                new = pad(row, encode.fields(row, e["en"])[0])
            else:
                continue
            tree.write(bank, row["offset"], new, source(row))


def pictures(tree):
    rows = gfx.table("intro.tsv")
    for name, (path, off, draw) in gfx.IMAGES.items():
        picture = gfx.Picture(path, off)
        draw(picture, rows)
        new = picture.packed()
        bank = GFX_FILES[path.name]
        tree.write("exe" if bank is None else str(bank), off, new, picture.data[off:off + len(new)])


def insert(stage):
    renderer(stage)
    tree = Tree(stage)
    text(tree)
    pictures(tree)
    overlay(stage, tree, 1425, "name.asm")
    movie.code(stage, tree)
    movie.wall_frames(stage)
    tree.save()
