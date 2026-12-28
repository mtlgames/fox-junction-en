"""tim_sweep.py: every TIM image in the DATAFILE entries (and the EXE), as labelled contact sheets.

    python -X utf8 tools/tim_sweep.py [--out work/sweep]

Writes <out>/sheet_NN.png and <out>/index.tsv (label, source, offset, width, height, bits). Identical images are
shown once; index.tsv lists every copy. A 4/8-bit TIM is drawn with the first palette of its CLUT. Recon only: run
tools/re_scan.py --split work/datafile first. Images inside compressed data are not found."""
import argparse
import hashlib
import struct
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
BITS = {0: 4, 1: 8, 2: 16, 3: 24, 8: 4, 9: 8}


def rgb15(v):
    return ((v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3)


def parse(data, off):
    """(end, bits, width, height, palette, pixels) of the TIM at off, or None if the block lengths don't add up."""
    flag = struct.unpack_from("<I", data, off + 4)[0]
    bits = BITS.get(flag)
    if bits is None:
        return None
    pos, palette = off + 8, None
    for block in (["clut"] if flag & 8 else []) + ["image"]:
        if pos + 12 > len(data):
            return None
        size, _x, _y, w, h = struct.unpack_from("<IHHHH", data, pos)
        if not (0 < w <= 1024 and 0 < h <= 512) or size != 12 + w * h * 2 or pos + size > len(data):
            return None
        body = data[pos + 12:pos + size]
        if block == "clut":
            palette = [rgb15(v) for v, in struct.iter_unpack("<H", body)]
        pos += size
    width = w * 16 // bits
    return pos, bits, width, h, palette, body


def render(bits, width, height, palette, body):
    if bits in (4, 8):
        n = 1 << bits
        pal = (palette or [(i * 255 // (n - 1),) * 3 for i in range(n)])[:n]
        if len(set(pal)) < 2:
            pal = [(i * 255 // (n - 1),) * 3 for i in range(n)]
        if bits == 4:
            index = bytearray(len(body) * 2)
            index[0::2] = bytes(b & 15 for b in body)
            index[1::2] = bytes(b >> 4 for b in body)
        else:
            index = body
        im = Image.frombytes("P", (width, height), bytes(index[:width * height]))
        im.putpalette([c for rgb in pal for c in rgb])
        return im.convert("RGB")
    if bits == 16:
        im = Image.new("RGB", (width, height))
        im.putdata([rgb15(v) for v, in struct.iter_unpack("<H", body)][:width * height])
        return im
    stride = len(body) // height
    return Image.frombytes("RGB", (width, height), b"".join(body[y * stride:y * stride + width * 3] for y in range(height)))


def tims(data):
    off = data.find(b"\x10\x00\x00\x00")
    while off >= 0:
        found = parse(data, off) if off % 4 == 0 else None
        if found:
            yield off, found
        off = data.find(b"\x10\x00\x00\x00", found[0] if found else off + 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT / "work" / "sweep")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    sources = sorted((ROOT / "work" / "datafile").glob("*.bin")) + [ROOT / "work" / "disc" / "tree" / "SLPS_013.55"]
    seen, images, rows = {}, [], []
    for path in sources:
        for off, (_end, bits, w, h, pal, body) in tims(path.read_bytes()):
            key = hashlib.sha1(body + bytes(str((bits, w, h)), "ascii")).hexdigest()
            if key not in seen:
                seen[key] = len(images)
                images.append(render(bits, w, h, pal, body))
            rows.append(f"{seen[key]}\t{path.name}\t{off:#x}\t{w}\t{h}\t{bits}")
    (a.out / "index.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    # shelf-pack at 1x into 1280-wide sheets, label above each image
    sheet, x, y, shelf, number = None, 0, 0, 0, 0

    def flush():
        nonlocal number
        sheet.crop((0, 0, 1280, max(y + shelf, 1))).save(a.out / f"sheet_{number:02d}.png")
        number += 1

    for label, im in enumerate(images):
        im = im.crop((0, 0, min(im.width, 640), min(im.height, 512)))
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
    print(f"{len(rows)} TIMs, {len(images)} distinct, {number} sheets")


if __name__ == "__main__":
    main()
