"""Rebuild, verify on-disc probes, cold boot, measure and gate every script group."""
import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import build
import extract
import latin
import markers
import re_scan
import widths
from skill import SCRIPTS

sys.path.append(SCRIPTS)
import sheet

ROOT = markers.ROOT
QA = ROOT / "work/qa/marker"
ROM = ROOT / "build/foxjunction_en.cue"
WARP = ROOT / "tools/debug/warp.lua"
PY = [sys.executable, "-X", "utf8", "tools/skill.py"]


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()


def verify(payloads):
    with ROM.with_suffix(".bin").open("rb") as f:
        exe = extract.read_extent(f, 24, 210)
        archive = extract.read_extent(f, 207282, 24101)
    entries, _ = re_scan.index(exe, len(archive))
    if latin.font() not in exe[0x434e0:0x43ab8]:
        raise ValueError("No Latin font on disc")
    for key, data in payloads.items():
        bank, addr = key.split("_")
        pos = int(addr, 16)
        buf = exe
        if bank != "exe":
            buf = archive
            pos += entries[int(bank)][0] * 2048
        if buf[pos:pos+len(data)] != data:
            raise ValueError(f"Disc mismatch at {key}")


def routes(p):
    def window(key, *values):
        row = {"id": key}
        return widths.expand(row, p[key].decode("cp932"), values).encode("cp932")

    # Every printable character, with a double space before punctuation.
    chars = latin.pair(" " + "".join(map(chr, range(32, 127))))
    assert len(chars) == 96
    intro = window("1425_0013c", "99", "99", "99", "99", p["1425_08754"].decode(),
                   "99", "99", "99", "99", "99")
    part = p["1429_5d234"].decode()
    status = [
        p["1429_5d5a8"] + p["1429_5d5c3"],
        window("1429_006a8", part, "A ", "3 "),
        p["1429_61058"],
        p["1429_6112c"] + window("1429_007f8", "=>", "  "),
        p["1429_60de4"] + window("1429_007f8", "  ", "=>"),
        p["1429_60b74"],
        window("1429_627cc").replace(b"8888", p["1429_010b0"][:4]),
    ]
    # The 16x3 printer shares the battle pen, atlas and glyph upload with the card screen.
    # Align the first control slot with the visible cursor at x80.
    three = p["1429_62654"] + p["1429_6274c"] + window("1429_61dbc").rjust(32)
    assert len(three) == 96 and all(len(page) == 52 for page in status)
    yield "smoke", ["--route", "tools/routes/boot.txt", "--smoke"]

    def scene(name, end, shots=(), debug=False, **kwargs):
        args = ["--script", str(WARP), "--frames", str(end), "--var", f"SCENE='{name}'"]
        if debug:
            args.append("--debugger")
        if shots:
            args.extend(["--shots", ",".join(map(str, shots))])
        for key, val in kwargs.items():
            args.extend(["--var", f"{key}={val!r}"])
        return args

    yield "main_menu", scene("main_menu", 1500, debug=True)
    yield "name_confirm", scene("name_confirm", 2500, [1500, 2000])
    yield "ranking_time", scene("ranking_time", 2000)
    yield "save_prompt", scene("save_prompt", 3600)
    yield "messages", scene("save_prompt", 3600, CARD_HEX=three.hex())
    yield "glyphs", scene("name_entry", 2100, GRID_TEST=chars.hex())
    yield "status_bank", scene("status_bank", 2750, [2100])
    yield "items", scene("status_screen", 3900, [2400, 2700, 3000, 3300, 3600],
                         ITEMS=5, EXTRA_KEYS="2200:right 2500:right 2800:right 3100:right 3400:right 3700:right")
    yield "status", scene("viewer_status", 4550, range(2750, 4550, 300),
                          VIEW_HEX=",".join(s.hex() for s in status))
    yield "slots", scene("viewer_talk", 1650, VIEW_HEX=intro.hex())


def tour(route, signature):
    name, args = route
    dest = QA / name
    proof = dest / "proof.json"
    key = hashlib.sha256(json.dumps([signature, args]).encode()).hexdigest()
    if proof.exists():
        info = json.loads(proof.read_text())
        if info["key"] == key and all((dest / f).exists() and sha(dest / f) == h
                                     for f, h in info["shots"].items()):
            print(name, "unchanged", flush=True)
            return
    subprocess.run(PY + ["emu.py", str(ROM), "--out", str(dest), *args], cwd=ROOT, check=True)
    log = (dest / "log.txt").read_text(encoding="utf8")
    expected = {"glyphs": "grid probe frame", "messages": "card probe frame",
                "status": "VIEW probe7", "slots": "VIEW probe1"}
    if name in expected and expected[name] not in log:
        raise ValueError(f"{name}: missing {expected[name]} in emulator log")
    shots = {"final.png"}
    if "--shots" in args:
        shots.update(f"f{int(x):06d}.png" for x in args[args.index("--shots")+1].split(","))
    info = {"key": key, "shots": {s: sha(dest / s) for s in sorted(shots)}}
    proof.write_text(json.dumps(info, indent=2), encoding="ascii")


def check_ink():
    """Check actual letter strokes, not just the existence of the proof PNGs."""
    font = latin.font()

    def check(scene, *samples):
        path = QA / (scene + ".png" if "/" in scene else scene + "/final.png")
        _, _, stride, pixels = sheet.read_png(path)
        shade = 139 if scene.startswith(("items", "status")) else 255
        for x, y, letters in samples:
            for index, code in enumerate(latin.pair(letters)):
                offset = (code - 32) * 12
                for dy, row in enumerate(font[offset:offset+12]):
                    for dx in range(8):
                        if not row & (128 >> dx):
                            continue
                        left = stride * (x + index * 8 + dx)
                        if pixels[y + dy][left:left+3] != bytes([shade] * 3):
                            raise ValueError(f"{path}: missing ink in {letters!r} at letter {index}")

    check("main_menu", (48, 65, "[5H] The quick b"), (32, 161, "[2S] The quick brown fox jumps o"))
    check("slots", (32, 161, "99990A9999 T[64] The T9999999999"))
    check("name_confirm/f001500", (32, 177, "[0C]"))
    check("name_confirm", (64, 161, "[6J]"), (144, 161, "[05]"), (80, 193, "[6K]"), (192, 193, "[6M]"))
    check("ranking_time", (32, 33, "[6O]"), (96, 49, "[0D]"), (64, 97, "[0E]"), (192, 97, "[WS] The q"))
    check("messages", (33, 153, "[A6]"), (33, 169, "[AE]"), (97, 185, "[75]"))
    check("save_prompt", (33, 153, "[X5]"), (97, 185, "Yes"))
    check("items/f002700", (148, 60, "[PV] The quick b"))
    check("status_bank/f002100", (48, 50, "[UZ] The q"))
    check("status_bank", (56, 170, "[VG]"))
    check("status/f002750", (56, 170, "[BG]"), (56, 186, "[BH]"))
    check("status/f003050", (56, 170, "[UG]"), (184, 170, "[6U]"))
    check("status/f003350", (56, 170, "[VQ]"))
    check("status/f003650", (56, 170, "[VU]"), (184, 186, "[70]"))
    check("status/f003950", (56, 170, "[VI]"))
    check("status/f004250", (56, 170, "[UX]"))
    check("status", (56, 170, "[AI]"), (168, 170, "N E "))
    keys = " " + "".join(map(chr, range(32, 127)))
    check("glyphs", *((8 + i % 15 * 20, 97 + i // 15 * 20, keys[2*i:2*i+2]) for i in range(48)))
    # The two command labels are contiguous runs with no 4px key gutter.
    check("name_confirm/f002000", (208, 197, "B S "), (248, 197, "E N D "),
          *((8 + i % 15 * 20, 97 + i // 15 * 20, c) for i, c in enumerate(markers.GRID[:85])))
    print("Verified marker IDs and printable glyph strokes in emulator shots")


def main():
    QA.mkdir(parents=True, exist_ok=True)
    build.build(False, markers=True)
    text = QA / "text.tsv"
    payloads = widths.export(text)
    verify(payloads)
    signature = [sha(ROM.with_suffix(".bin")), sha(WARP), sha(ROOT / "tools/routes/boot.txt")]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda r: tour(r, signature), routes(payloads)))
    check_ink()
    subprocess.run(PY + ["boxes.py", str(text), "docs/boxes.tsv"], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
