"""Generate original-size probes without ever changing script/ or the unpacked disc."""
import json
import re
import subprocess
from pathlib import Path

import latin
import re_scan

ROOT = Path(__file__).resolve().parents[1]
DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
FILL = " The quick brown fox jumps over a lazy dog. Max Wi  "
GRID = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.-!?+*/:,'()&@#=<>_~$% BSEND"
SPECIAL = re.compile(r"%s|\[n\]|＄[１２]?|＠")


def records():
    for path in sorted((ROOT / "script").glob("*.json")):
        yield from json.loads(path.read_text(encoding="utf8"))


def label(i):
    return DIGITS[i // 36] + DIGITS[i % 36]


def probe(i, r):
    """Labels count all source rows including skipped entries, starting at 00."""
    box, jp, size = r["box"], r["jp"], r["max"]
    if box == "name_grid":
        return b"".join(latin.pair(c) for c in GRID)
    if r["status"] in ("padding", "ascii", "lookup"):
        return None
    if box == "compass":
        directions = dict(zip("東西南北　", "EWSN "))
        return b"".join(latin.pair(directions[c]) for c in jp)
    code = label(i)
    if box == "memory_card" and "はい" in jp:
        # The cursor lands in the blank before each answer. Keep both positions.
        end = jp.index("はい")
        prompt = jp[:end].rstrip("　")
        tail = jp[len(prompt):]
        answers = tail.translate(str.maketrans({"　": "  "})).replace("はい", "Yes ").replace("いいえ", "No    ")
        return probe(i, dict(r, jp=prompt, max=size-len(answers))) + latin.pair(answers)
    if r["id"] == "1429_60bf8":
        # Only five cells are uploaded. The allocation includes two spare cells.
        return latin.pair(f"[{code}] The q".ljust(size))
    # Fill each printable span without moving the game's fields or breaking SJIS controls.
    chunks = re.split(f"({SPECIAL.pattern})", jp)
    slots = [len(s.encode("cp932")) for s in chunks[::2]]
    widest = max(slots)
    tag = f"[{code}]" if widest >= 4 else code
    if not widest:
        raise ValueError(r)
    span = slots.index(widest)
    out = bytearray()
    for k, s in enumerate(chunks):
        if k % 2:
            out.extend(b"\r\n" if s == "[n]" else s.encode("cp932"))
        else:
            n = slots[k // 2]
            prefix = tag if k // 2 == span else ""
            out.extend(latin.pair((prefix + FILL * 2)[:n]))
    assert len(out) == size, r
    return bytes(out)


def insert(tree):
    exe = tree / "SLPS_013.55"
    archive = tree / "DATAFILE.DAT"
    entries, _ = re_scan.index(exe.read_bytes(), archive.stat().st_size)
    (tree / "latin.bin").write_bytes(latin.font())
    subprocess.run([ROOT / "tools/armips/armips.exe", ROOT / "tools/asm/latin.asm",
                    "-erroronwarning"], cwd=tree, check=True)
    with exe.open("r+b") as main, archive.open("r+b") as data:
        for i, r in enumerate(records()):
            payload = probe(i, r)
            if payload is None:
                continue
            bank = r["id"].split("_")[0]
            stream = main if bank == "exe" else data
            off = r["offset"] + (0 if bank == "exe" else 2048 * entries[int(bank)][0])
            stream.seek(off)
            source = r["jp"].replace("[n]", "\r\n").encode("cp932")
            if len(payload) != r["max"] or stream.read(len(payload)) != source:
                raise ValueError(r["id"])
            stream.seek(off)
            stream.write(payload)
    (tree / "latin.bin").unlink()
