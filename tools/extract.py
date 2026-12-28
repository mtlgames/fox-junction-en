"""Extract original Fox Junction text. Never overwrite an existing translation.

    python -X utf8 tools/extract.py [--out script] [--lang en]
"""
import argparse
import json
import re
import struct
from collections import defaultdict
from pathlib import Path

import check_rom
import re_scan
from tbl import Table

ROOT = Path(__file__).resolve().parents[1]
DISC = ROOT / "rom" / "Fox Junction (Japan).bin"
SCRIPT = ROOT / "script"

# File-relative, end exclusive, including terminators and inter-record zeroes.
# Each block ends at the next address. "-" excludes a named binary table.
# "+" fields are adjacent with no NUL. "*" keeps a lookup or ASCII table
# out of ordinary translation batches, while retaining every byte in JSON.
BANKS = {
    "exe_card": [
        (0x5E338, "*card_title"), (0x5E360, "default_name"),
        (0x5E3D8, "-mask words"), (0x5E3E0, "memory_card"), (0x5E6CC, None),
    ],
    "1425_formats": [
        (0x8C, "menu_format"), (0x1A0, "-powers of ten"),
        (0x1B4, "ranking_format"), (0x1FE, None),
    ],
    "1425_menu": [
        (0x6FB4, "talk"), (0x8580, "*digits"), (0x85A0, "-coordinates"),
        (0x85AC, "*cursor"), (0x85B0, "menu"), (0x8754, "area_name"),
        (0x87D4, "-menu indices and coordinates"), (0x8878, "*name_grid"),
        (0x8930, "player_name"), (0x893C, "choice"),
        (0x896C, "+ranking"), (0x898C, "+ranking"), (0x89AC, "+ranking"),
        (0x89CC, "ranking"), (0x89F0, None),
    ],
    "1425_cursor": [(0x8A2C, "*cursor"), (0x8A32, None)],
    "1429_assembly": [
        (0x668, "*map_hud"), (0x690, "-jump table"), (0x6A8, "assembly"),
        (0x6D0, "-jump table"), (0x6E4, "assembly"), (0x70C, "-numeric tables"),
        (0x724, "*condition_hud"), (0x750, "-jump table"), (0x78C, "assembly"),
        (0x7E0, "-jump table"), (0x7F8, "assembly_choice"), (0x814, None),
    ],
    "1429_compass": [
        (0x1070, "*part_code"), (0x109C, "+*digits"),
        (0x10B0, "compass"), (0x1134, None),
    ],
    "1429_life": [(0x5B820, "battle"), (0x5B848, None)],
    "1429_items": [
        (0x5BBC0, "item_name"), (0x5C168, "description"),
        (0x5D234, "part_name"), (0x5D2D0, "*part_suffix"), (0x5D2E8, None),
    ],
    "1429_drums": [(0x5D5A8, "drum"), (0x60B74, None)],
    "1429_options": [
        (0x60B74, "destination"), (0x60BE4, "-numeric table"),
        (0x60BF8, "player_name"), (0x60C08, "*area_hud"),
        (0x60CDC, "-colour tables"), (0x60D3C, "description"),
        (0x60DE4, "item_prompt"), (0x60E00, "-indices and coordinates"),
        (0x60F40, "item_prompt"), (0x60FB0, "description"),
        (0x61058, "option_help"), (0x6112C, "option_prompt"),
        (0x61180, "-coordinates"), (0x61190, "*part_hud"),
        (0x611B0, "item_prompt"), (0x611CB, None),
    ],
    "1429_battle": [
        (0x61D20, "battle"), (0x61D80, "+transfer_pad"), (0x61DA0, "transfer"),
        (0x61DF8, "battle"), (0x62794, "destination"),
        (0x62804, "battle"), (0x62A66, None),
    ],
    "1429_hud": [
        (0x70024, "*cursor"), (0x7002C, "-numeric tables"),
        (0x7003C, "*status_hud"), (0x70063, None),
    ],
    "1430_actions": [(0x104, "*action_label"), (0x184, None)],
}
# Table offsets (end exclusive) and the RAM base to subtract from each word.
POINTERS = {
    "exe": (0x5E6CC, 0x5E6EC, 0x8000F800),
    "1429": (0x61994, 0x61D20, 0x80141418),
}


def read_extent(disc, sector, count):
    """MODE2 Form 1. The extents belong to the SHA-1 checked single track."""
    disc.seek(2352 * sector)
    raw = disc.read(2352 * count)
    return b"".join(raw[i+24:i+2072] for i in range(0, len(raw), 2352))


def original():
    check_rom.check()
    with DISC.open("rb") as disc:
        exe = read_extent(disc, 24, 210)
        archive = read_extent(disc, 207282, 24101)
    entries, _ = re_scan.index(exe, len(archive))
    files = {"exe": exe}
    for i, (sector, count) in enumerate(entries):
        files[str(i)] = archive[2048 * sector:2048 * (sector + count)]
    return files


def japanese_table():
    # Only standard two-byte SJIS rows plus printable ASCII and the CR LF pair.
    # Let Table escape any other byte. Use [n] to keep a batch row on one line.
    lines = ["0D0A=[n]", r"20=\s"]
    lines.extend(f"{i:02X}={chr(i)}" for i in range(33, 127))
    for lead in (*range(0x81, 0xA0), *range(0xE0, 0xEB)):
        for trail in range(0x40, 0xFD):
            code = bytes((lead, trail))
            try:
                glyph = code.decode("cp932")
            except UnicodeDecodeError:
                continue
            if glyph.encode("cp932") == code:
                lines.append(f"{code.hex()}={glyph}")
    return Table(lines)


def pointers(files):
    refs = defaultdict(list)
    for name, (start, end, base) in POINTERS.items():
        for pos in range(start, end, 4):
            addr, = struct.unpack_from("<I", files[name], pos)
            if addr != 0xFFFFFFFF:
                refs[name, addr - base].append(pos)
    return refs


def slots(data, blocks):
    """Yield offset, payload length and type. Scan only within known fields."""
    for (start, kind), (end, _) in zip(blocks, blocks[1:]):
        if kind.startswith("-"):
            continue
        if kind.startswith("+"):
            yield start, end - start, kind[1:]
            continue
        pos = start
        while pos < end:
            stop = data.index(b"\0", pos, end)
            if stop == pos:
                raise ValueError(f"Empty field at {pos:#x}")
            yield pos, stop - pos, kind
            pos = stop + 1
            while pos < end and not data[pos]:
                pos += 1


def extract(files, lang="en"):
    codec = japanese_table()
    refs = pointers(files)
    banks = {}
    for bank, blocks in BANKS.items():
        name = bank.split("_")[0]
        data = files[name]
        entries = []
        for pos, size, kind in slots(data, blocks):
            jp, used = codec.decode(data, pos, length=size)
            if used != size or codec.encode(jp) != data[pos:pos+size]:
                raise ValueError(f"Round trip failed at {name}:{pos:#x}")
            status = "untranslated"
            if not jp.strip():
                status = "padding"
            elif kind.startswith("*"):
                status = "lookup" if not jp.isascii() else "ascii"
            entries.append({
                "id": f"{name}_{pos:05x}", "offset": pos, "max": size,
                "ptr": refs.pop((name, pos), []), "box": kind.lstrip("*"),
                "jp": jp, lang: "", "status": status, "notes": "",
            })
        banks[bank] = entries
    if refs:
        raise ValueError(f"Unextracted pointer targets: {dict(refs)}")
    return banks


def dump(banks, out):
    out.mkdir(exist_ok=True, parents=True)
    for bank in banks:
        path = out / f"{bank}.json"
        if path.exists():
            raise FileExistsError(f"Refusing to overwrite {path}. Use --out for a fresh dump.")
    for bank, rows in banks.items():
        with (out / f"{bank}.json").open("x", encoding="utf8", newline="\n") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)
            f.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=SCRIPT)
    parser.add_argument("--lang", default="en")
    args = parser.parse_args()
    if not re.fullmatch("[a-z]{2,3}", args.lang) or args.lang in {"jp", "id", "max", "ptr", "box"}:
        parser.error("Use a target language code such as en or vi")
    banks = extract(original(), args.lang)
    dump(banks, args.out)
    print(f"Wrote {sum(map(len, banks.values()))} records in {len(banks)} banks to {args.out}")


if __name__ == "__main__":
    main()
