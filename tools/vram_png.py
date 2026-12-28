"""vram_png.py: the VRAM of a PCSX-Redux savestate as PNGs (recon: find where on-screen art sits).

    python -X utf8 tools/vram_png.py STATE.sstate OUTDIR

Writes <name>.vram.bin (1024x512 16-bit words) and <name>_16.png / _4.png / _8.png: the same memory read as direct
colour, and as grey 4-bit and 8-bit texture pages. The state is uncompressed protobuf; VRAM is field 3 of field 5."""
import sys
from pathlib import Path

from PIL import Image


def varint(data, pos):
    value = shift = 0
    while True:
        byte = data[pos]
        pos += 1
        value |= (byte & 127) << shift
        shift += 7
        if byte < 128:
            return value, pos


def fields(data, start, end):
    pos = start
    while pos < end:
        key, pos = varint(data, pos)
        number, wire = key >> 3, key & 7
        if wire == 0:
            _, pos = varint(data, pos)
        elif wire == 2:
            size, pos = varint(data, pos)
            yield number, pos, size
            pos += size
        else:
            pos += 4 if wire == 5 else 8


def vram(data):
    for number, start, size in fields(data, 0, len(data)):
        if number == 5:
            for inner, at, length in fields(data, start, start + size):
                if inner == 3:
                    return data[at:at + min(length, 0x100000)]
    raise ValueError("no VRAM field in this state")


def main():
    state, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    raw = vram(state.read_bytes())
    name = out / state.stem
    name.with_suffix(".vram.bin").write_bytes(raw)
    Image.frombytes("RGB", (1024, 512), raw, "raw", "BGR;15").save(f"{name}_16.png")
    nibbles = bytearray(len(raw) * 2)
    nibbles[0::2] = bytes((v & 15) * 17 for v in raw)
    nibbles[1::2] = bytes((v >> 4) * 17 for v in raw)
    Image.frombytes("L", (4096, 512), bytes(nibbles)).save(f"{name}_4.png")
    Image.frombytes("L", (2048, 512), raw).save(f"{name}_8.png")


if __name__ == "__main__":
    main()
