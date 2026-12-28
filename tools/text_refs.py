"""Find candidate MIPS references to extracted text in the owning file.

    python -X utf8 tools/text_refs.py 1429 0x61da0

These are hints for tracing, not safe relocation sites. Check the instruction,
register lifetime and branch paths before changing any address.
"""
import argparse
import struct

import extract

BASE = {"exe": 0x8000F800, "1425": 0x80141418, "1429": 0x80141418, "1430": 0x801BA4A8}


def code_refs(data, base):
    """Yield (LUI offset, consumer offset, target file offset), including delay slots."""
    words = [w for w, in struct.iter_unpack("<I", data)]
    for i, upper in enumerate(words):
        if upper >> 26 != 15:  # lui
            continue
        reg = (upper >> 16) & 31
        if not reg:
            continue
        for j in range(i + 1, min(i + 17, len(words))):
            word = words[j]
            op = word >> 26
            if (word >> 21) & 31 == reg and op in (8, 9, 13, 32, 33, 35, 36, 37, 40, 41, 43):
                low = word & 0xFFFF
                if op != 13 and low >= 0x8000:  # ORI zero-extends, address displacements sign-extend
                    low -= 0x10000
                yield i * 4, j * 4, ((upper & 0xFFFF) << 16) + low - base
            if op in (8, 9, 10, 11, 12, 13, 14, 15, 32, 33, 35, 36, 37) and (word >> 16) & 31 == reg:
                break
            if op == 0 and (word >> 11) & 31 == reg:
                break


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", choices=BASE)
    parser.add_argument("offset", type=lambda value: int(value, 0))
    args = parser.parse_args()
    files = extract.original()
    for pos in extract.pointers(files)[args.file, args.offset]:
        print(f"word {pos:#x}")
    for hi, lo, target in code_refs(files[args.file], BASE[args.file]):
        if target == args.offset:
            print(f"lui {hi:#x} consumer {lo:#x}")


if __name__ == "__main__":
    main()
