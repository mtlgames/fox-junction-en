"""cards.py: PS1 memory-card images for the card prompts the QA tour can't reach with a good, empty card.

    python -X utf8 tools/cards.py     writes work/qa/cards/full.mcd and unformatted.mcd (tools/tour.py does it too)"""
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "work/qa/cards"
SIZE, FRAME = 128 * 1024, 128


def frame(data):
    """128 bytes ending in the XOR of the rest."""
    data = bytearray(data.ljust(FRAME, b"\0"))
    check = 0
    for b in data[:-1]:
        check ^= b
    data[-1] = check
    return bytes(data)


def full():
    """A formatted card with every block taken by some other game's one-block save."""
    card = bytearray(frame(b"MC"))
    for i in range(1, 16):
        name = f"BISLPS-00000QA{i:02d}".encode("ascii")
        card += frame(b"\x51\0\0\0" + (8192).to_bytes(4, "little") + b"\xff\xff" + name)
    for _ in range(20):  # no broken sectors
        card += frame(b"\xff\xff\xff\xff" + bytes(4) + b"\xff\xff")
    return bytes(card.ljust(SIZE, b"\0"))


def write():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "full.mcd").write_bytes(full())
    (OUT / "unformatted.mcd").write_bytes(bytes(SIZE))


if __name__ == "__main__":
    write()
