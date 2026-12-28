"""ctim.py: the game's compressed TIM format, decoder and contact sheets (EXE unpacker at 0x800182e8).

    python -X utf8 tools/ctim.py [--out work/ctim]

Layout: u32 0x10, u32 flags; with flags bit 3 a normal CLUT block (u32 length, rect, colours) followed directly by
the image; without it a u32 length word first. Image: rect x, y, w, h (u16, w in 16-bit words), u32 mask length,
u32 literal length, then the mask bits, the literal bytes and the literal words.

Each row has w/2 code bytes, kept from the row above and XORed with the next literal byte where the mask bit is set.
Each nibble (high first) is one 16-bit word: 0 takes the next literal word, 1-15 copies the word OFFSETS[n] back.

--out writes sheet_NN.png and index.tsv (label, source, offset, texture width, height, bits, VRAM x, y, end)."""
import argparse
import struct
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
BITS = {0: 4, 1: 8, 2: 16, 8: 4, 9: 8, 10: 16}
# (rows, words) back for nibbles 1-15; the tables at EXE 0x8006bd1c / 0x8006bd2c
BACK = [(0, 1), (0, 2), (0, 4), (1, 0), (1, 1), (2, 0), (2, 1), (2, 2), (4, 0), (4, 1), (4, 2), (8, 0), (8, 1),
        (8, 2), (16, 0)]


def parse(data, off):
    """dict for the compressed TIM at off, or None if the header doesn't hold together."""
    try:
        magic, flags = struct.unpack_from("<II", data, off)
        if magic != 0x10 or flags not in BITS:
            return None
        pos, clut = off + 8, b""
        if flags & 8:
            length, _x, _y, cw, ch = struct.unpack_from("<IHHHH", data, pos)
            if length != 12 + cw * ch * 2 or not (0 < cw <= 1024 and 0 < ch <= 512):
                return None
            clut = data[pos + 12:pos + length]
            pos += length
        else:
            pos += 4
        x, y, w, h, mask_len, lit_len = struct.unpack_from("<HHHHII", data, pos)
        pos += 16
    except struct.error:
        return None
    if not (0 < w <= 320 and 0 < h <= 512 and x < 1024 and y < 512) or w % 2:
        return None
    if not (w // 2 * h + 7) // 8 <= mask_len <= (w // 2 * h + 7) // 8 + 4 or lit_len > w // 2 * h + 4:
        return None
    return {"flags": flags, "clut": clut, "x": x, "y": y, "w": w, "h": h, "mask": pos, "lit": pos + mask_len,
            "words": pos + mask_len + (lit_len & 0xFFFE)}


def decode(data, t):
    """(pixel bytes, end offset) of a parsed compressed TIM."""
    w, h = t["w"], t["h"]
    offsets = [rows * w + words for rows, words in BACK]
    mask, lit, word = t["mask"], t["lit"], t["words"]
    row = bytearray(w // 2)
    out = []
    bit = 0x80
    for _ in range(h):
        for i in range(w // 2):
            if data[mask] & bit:
                row[i] ^= data[lit]
                lit += 1
            bit >>= 1
            if not bit:
                bit, mask = 0x80, mask + 1
            for code in (row[i] >> 4, row[i] & 15):
                if code:
                    back = len(out) - offsets[code - 1]
                    out.append(out[back] if back >= 0 else 0)
                else:
                    out.append(data[word] | data[word + 1] << 8)
                    word += 2
    return struct.pack(f"<{len(out)}H", *out), word


def depth(t):
    """Bits per texel: the flags, except that the game marks its 8-bit images (256-colour CLUT) as 4-bit."""
    return 8 if t["flags"] == 8 and len(t["clut"]) == 512 else BITS[t["flags"]]


def render(t, pixels):
    bits, h = depth(t), t["h"]
    width = t["w"] * 16 // bits
    if bits == 16:
        return Image.frombytes("RGB", (width, h), pixels, "raw", "BGR;15")
    n = 1 << bits
    colours = [v for v, in struct.iter_unpack("<H", t["clut"][:n * 2])]
    pal = [((v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3) for v in colours]
    if len(set(pal)) < 2:
        pal = [(i * 255 // (n - 1),) * 3 for i in range(n)]
    if bits == 4:
        index = bytearray(len(pixels) * 2)
        index[0::2] = bytes(b & 15 for b in pixels)
        index[1::2] = bytes(b >> 4 for b in pixels)
    else:
        index = pixels
    im = Image.frombytes("P", (width, h), bytes(index))
    im.putpalette([c for rgb in pal + [(0, 0, 0)] * (256 - len(pal)) for c in rgb])
    return im.convert("RGB")


def scan(data):
    off = data.find(b"\x10\x00\x00\x00")
    while off >= 0:
        t = parse(data, off) if off % 4 == 0 else None
        if t:
            try:
                pixels, end = decode(data, t)
            except IndexError:
                pass
            else:
                yield off, t, pixels, end
        off = data.find(b"\x10\x00\x00\x00", off + 4)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT / "work" / "ctim")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    sources = sorted((ROOT / "work" / "datafile").glob("*.bin")) + [ROOT / "work" / "disc" / "tree" / "SLPS_013.55"]
    seen, images, rows = {}, [], []
    for path in sources:
        for off, t, pixels, end in scan(path.read_bytes()):
            key = (pixels, t["w"], t["flags"])
            if key not in seen:
                seen[key] = len(images)
                images.append(render(t, pixels))
            rows.append(f"{seen[key]}\t{path.name}\t{off:#x}\t{images[seen[key]].width}\t{t['h']}\t{depth(t)}"
                        f"\t{t['x']}\t{t['y']}\t{end:#x}")
    (a.out / "index.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    sheet, x, y, shelf, number = None, 0, 0, 0, 0

    def flush():
        nonlocal number
        sheet.crop((0, 0, 1280, max(y + shelf, 1))).save(a.out / f"sheet_{number:02d}.png")
        number += 1

    for label, im in enumerate(images):
        cw, ch = max(im.width, 28) + 4, im.height + 14
        if sheet is not None and x + cw > 1280:
            x, y, shelf = 0, y + shelf, 0
        if sheet is None or y + ch > 1280:
            if sheet is not None:
                flush()
            sheet, x, y, shelf = Image.new("RGB", (1280, 1280), (64, 0, 64)), 0, 0, 0
        ImageDraw.Draw(sheet).text((x + 1, y + 1), str(label), fill=(0, 255, 0))
        sheet.paste(im, (x, y + 12))
        x, shelf = x + cw, max(shelf, ch)
    if sheet is not None:
        flush()
    print(f"{len(rows)} compressed TIMs, {len(images)} distinct, {number} sheets")


if __name__ == "__main__":
    main()
