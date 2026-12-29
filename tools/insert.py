"""insert.py: put the English into an unpacked disc tree (tools/build.py calls insert()).

Text from script/*.json through encode.py (the bytes the check measured), the talk and drum rows laid out again with
their tables rewritten, the compass lookup table, the name-entry grid, the paired-letter renderer, the redrawn
pictures from gfx.py and the movie player. Every write checks that the bytes it replaces are the original's where the
caller knows them, and is logged with the clean original's bytes for romdiff (insert() returns the log)."""
import struct
import unicodedata

import assemble
import batches
import encode
import gfx
import latin
import markers
import messages
import movie
import re_scan
import sites

COMPASS = dict(zip("東西南北　", "EWSN "))
FILES = ("SLPS_013.55", "DATAFILE.DAT", "TIM.PAK")


class Tree:
    """The files the build changes. Text and pictures are addressed by bank: "exe" or a DATAFILE entry number."""

    def __init__(self, tree):
        self.paths = {name: tree / name for name in FILES}
        self.clean = {name: p.read_bytes() for name, p in self.paths.items()}
        self.data = {name: bytearray(data) for name, data in self.clean.items()}
        self.entries, _ = re_scan.index(self.clean["SLPS_013.55"], len(self.clean["DATAFILE.DAT"]))
        self.writes = {name: [] for name in FILES}  # (offset, original bytes, new bytes, writer)

    def place(self, bank):
        """(file, offset of the bank in it)"""
        if bank == "exe":
            return "SLPS_013.55", 0
        return "DATAFILE.DAT", self.entries[int(bank)][0] * 2048

    def original(self, bank):
        if bank == "exe":
            return self.clean["SLPS_013.55"]
        start, count = self.entries[int(bank)]
        return self.clean["DATAFILE.DAT"][start * 2048:(start + count) * 2048]

    def put(self, name, pos, new, writer):
        self.writes[name].append((pos, self.clean[name][pos:pos + len(new)], bytes(new), writer))
        self.data[name][pos:pos + len(new)] = new

    def write(self, bank, offset, new, old, writer):
        name, base = self.place(bank)
        if self.data[name][base + offset:base + offset + len(old)] != old or len(new) != len(old):
            raise ValueError(f"{bank}:{offset:#x}: not the original bytes, or a length change")
        self.put(name, base + offset, new, writer)

    def patch(self, bank, result, writer):
        """Apply what assemble.assemble() reported: only the bytes the source writes."""
        new, runs = result
        name, base = self.place(bank)
        for a, b in runs:
            self.put(name, base + a, new[a:b], writer)

    def save(self):
        for name, path in self.paths.items():
            path.write_bytes(self.data[name])


def renderer_code(exe):
    """(EXE with the paired-letter glyph routine, written ranges)"""
    return assemble.assemble("latin.asm", "SLPS_013.55", exe, [("latin.bin", latin.font())])


def renderer(tree):
    """The routine alone, in place in an unpacked tree (the marker build)."""
    exe = tree / "SLPS_013.55"
    exe.write_bytes(renderer_code(exe.read_bytes())[0])


def name_entry_code(entry):
    return assemble.assemble("name.asm", "1425.bin", entry)


def drum_code(entry):
    return assemble.assemble("battle.asm", "1429.bin", entry)


def source(row):
    return row["jp"].replace("[n]", "\r\n").encode("cp932")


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
        out += [encode.pad(rows[i], line) for line in lines[i]]
        end[i + n] = len(out)
    out += [encode.PAD * (rows[0]["max"] // 2)] * (len(rows) - len(out))
    writes = []
    for pos, first, stop, _, table in messages.spans(data, tables):
        extra = next(t[4] for t in tables if t[0] == table)
        new_first = start.get(first, need)
        new_stop = end[stop] if first < stop else new_first
        writes.append((pos, struct.pack("<2h", first, stop - extra), struct.pack("<2h", new_first, new_stop - extra)))
    return out, writes


def compass(row):
    """Two cells a direction, copied together: " N" + "E " reads as NE. English says north or south first."""
    out = b""
    for a, b in zip(row["jp"][::2], row["jp"][1::2]):
        a, b = sorted((COMPASS[a], COMPASS[b]), key=" NSEW".index)
        out += latin.pair(f" {a}") + latin.pair(f"{b} ")
    return out


def letters(row):
    """The bytes of a lookup row the build draws in its own letters, None for every other row."""
    if row["box"] == "compass":
        return compass(row)
    if row["box"] == "name_grid":
        return name_grid()
    if row["box"] == "part_suffix":  # the body type and level put into "Body type %s  Level %s"
        return latin.pair(unicodedata.normalize("NFKC", row["jp"]))
    return None


def name_grid():
    return b"".join(latin.pair(c) for c in markers.GRID)


def text(tree):
    for stem, (rows, entries) in script().items():
        bank = stem.split("_")[0]
        pooled = set()
        if stem in messages.POOLS:
            tables, box, _, _ = messages.POOLS[stem]
            members = [r for r in rows if r["box"] == box]
            pooled = {r["id"] for r in members}
            new, writes = layout(members, [e for e in entries if e["box"] == box], tables, tree.original(bank))
            for row, line in zip(members, new):
                tree.write(bank, row["offset"], line, source(row), row["id"])
            for pos, old, now in writes:
                tree.write(bank, pos, now, old, f"table@{pos:#x}")
        for e in entries:
            row = e["_row"]
            if row["id"] in pooled:
                continue
            if new := letters(row):
                pass
            elif e["en"]:
                new = encode.pad(row, encode.fields(row, e["en"])[0])
            else:
                continue
            tree.write(bank, row["offset"], new, source(row), row["id"])


def pictures(tree):
    rows = gfx.table("intro.tsv")
    for name, (bank, off, _) in gfx.IMAGES.items():
        data = tree.original(bank)
        new = gfx.draw(name, data, rows)[1]
        tree.write(bank, off, new, data[off:off + len(new)], name)


def movies(tree):
    tree.patch(str(movie.ENTRY), movie.code(tree.original(str(movie.ENTRY))), "movie.asm")
    for pos, new in movie.wall_frames(tree.clean["TIM.PAK"]):
        tree.put("TIM.PAK", pos, new, "wall_frame")


def insert(stage):
    """Change the unpacked files in stage; return {file: [(offset, original, new, writer)]}."""
    tree = Tree(stage)
    if problems := sites.check(tree.original):
        raise SystemExit("\n".join(problems))
    tree.patch("exe", renderer_code(tree.original("exe")), "latin.asm")
    text(tree)
    pictures(tree)
    tree.patch("1425", name_entry_code(tree.original("1425")), "name.asm")
    tree.patch("1429", drum_code(tree.original("1429")), "battle.asm")
    movies(tree)
    tree.save()
    return tree.writes
