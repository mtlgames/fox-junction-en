"""movie.py: English subtitles and staff credits, drawn by the movie player at run time (tools/asm/movie.asm).

The player (DATAFILE entry 1431) gets the code and its data in the unused tail of its first bitstream buffer: a glyph
set, the subtitle cues (script/fmv.tsv), the credit cards (script/credits.tsv) and, per credits frame, what to paint
(script/credits_frames.tsv). No footage is re-encoded: the only movie data written are copies of one of the disc's own
empty-wall frames over black frames at the start of the credits, where the player takes the wall it paints with."""
import csv
import struct
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

import gfx

ROOT = Path(__file__).resolve().parents[1]
ENTRY = 1431
BASE = 0x80154000          # in the player: above the 61 KB the largest frame needs of the buffer at 801420B0
LIMIT = 0x8016A0B0         # the second buffer starts here
ORIGIN = 0x80141418        # load address of the entry
FPS = 15
STREAMS = {"M1": 0, "M2": 1, "TIM": 2}
SUB_FACE, SUB_SIZE, SUB_PITCH, SUB_BOTTOM = f"{gfx.FIRA}Medium", 15, 16, 190
CREDITS_AT = 41930         # first sector of the credits inside TIM.PAK
WALL_FRAME, COPIES = 170, range(3, 13)  # several copies: the player may drop a frame


def rows(name):
    with open(ROOT / "script" / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


class Glyphs:
    """Every (face, size, character) drawn once: 4 bits a pixel, high two the letter, low two what surrounds it."""

    def __init__(self):
        self.index, self.list = {}, []

    def get(self, face, size, char, outline):
        key = face, size, char, outline
        if key not in self.index:
            pad = 5
            font = gfx.font(face, size)
            im = Image.new("L", (int(font.getlength(char)) + size + pad * 2, sum(font.getmetrics()) + pad * 2))
            ImageDraw.Draw(im).text((pad, pad), char, fill=255, font=font)
            if outline:
                halo = im.filter(ImageFilter.MaxFilter(3))
            else:
                halo = im.filter(ImageFilter.GaussianBlur(2.2)).point(lambda v: min(255, int(v * 1.5)))
            letter = im.point(lambda v: (v * 3 + 127) // 255)
            around = halo.point(lambda v: (v * 3 + 127) // 255)
            both = Image.frombytes("L", im.size, bytes(a << 2 | b for a, b in zip(letter.tobytes(), around.tobytes())))
            box = both.getbbox()
            if box is None:
                self.index[key] = None, 0, 0
            else:
                part = both.crop(box)
                self.index[key] = len(self.list), box[0] - pad, box[1] - pad
                self.list.append(part)
        return self.index[key]

    def line(self, x, y, text, face, size, outline, gap=0):
        """[(x, y, glyph)] for one line whose pen starts at x with its top at y."""
        font, out, pen = gfx.font(face, size), [], 0.0
        for i, char in enumerate(text):
            glyph, dx, dy = self.get(face, size, char, outline)
            if glyph is not None:
                out.append((x + round(pen) + dx, y + dy, glyph))
            pen += font.getlength(text[i:i + 2]) - font.getlength(text[i + 1:i + 2])  # with kerning
            pen += gap if char == " " else 0
        return out

    def pack(self):
        table, data = bytearray(), bytearray()
        start = len(self.list) * 8
        for im in self.list:
            w, h = im.size
            table += struct.pack("<IHH", start + len(data), w, h)
            pixels = im.tobytes()
            for row in range(h):
                line = pixels[row * w:(row + 1) * w] + b"\0"
                data += bytes(line[i] | line[i + 1] << 4 for i in range(0, w, 2))
        return bytes(table + data)


def item(glyphs, placed, height):
    """One picture of text: a count and its glyphs."""
    for x, y, g in placed:
        w, h = glyphs.list[g].size
        if not (x > -w and x + w <= 320 and y >= 0 and y + h <= height):
            raise ValueError(f"a glyph at {x},{y} ({w}x{h}) leaves the {height} line picture")
    return struct.pack("<H", len(placed)) + b"".join(struct.pack("<3h", *p) for p in placed)


def subtitles(glyphs):
    """(per stream [(first frame, last frame, item)])."""
    out = [[], [], []]
    font = gfx.font(SUB_FACE, SUB_SIZE)
    for r in rows("fmv.tsv"):
        lines = r["en"].split("[n]")
        placed = []
        for i, text in enumerate(lines):
            width = font.getlength(text)
            if width > 312:
                raise ValueError(f"{r['id']}: {text!r} is {width:.0f} px")
            y = SUB_BOTTOM - SUB_PITCH * (len(lines) - i) - 3
            placed += glyphs.line(round((320 - width) / 2), y, text, SUB_FACE, SUB_SIZE, True)
        first, last = round(float(r["start"]) * FPS) + 1, round(float(r["end"]) * FPS)
        out[STREAMS[r["movie"]]].append((first, last, item(glyphs, placed, 192)))
    return out


def credits(glyphs):
    """(card items, frame records): a record holds from its first frame until the next one's."""
    cards = {}
    for name, lines in gfx.credit_layout().items():
        placed = []
        for x, y, text, face, size in lines:
            placed += glyphs.line(x, y, text, face, size, False, gap=2)
        cards[name] = item(glyphs, placed, 240)
    order = list(cards)
    records, last = [], None
    with (ROOT / "script/credits_frames.tsv").open(encoding="utf-8") as f:
        next(f)
        for line in f:
            frame, fade, text, card, wall = line.rstrip("\n").split("\t")
            spans = [tuple(map(int, s.split("-"))) for s in wall.split()]
            state = (int(fade), int(text), order.index(card) if card else 0xFFFF, tuple(spans))
            if state != last:
                records.append(struct.pack("<HBBHH", int(frame), *state[:2], state[2], len(spans))
                               + b"".join(struct.pack("<2H", *s) for s in spans))
                last = state
    records.append(struct.pack("<HBBHH", 0xFFFF, 0, 0, 0xFFFF, 0))
    return [cards[n] for n in order], b"".join(records)


def data():
    """The blob movie.asm reads: a table of five section offsets, then the sections."""
    glyphs = Glyphs()
    subs = subtitles(glyphs)
    cards, records = credits(glyphs)
    items = bytearray()

    def keep(blob):
        offset = len(items)
        items.extend(blob)
        return offset

    cues = bytearray()
    starts = []
    for stream in subs:
        starts.append(len(cues))
        for first, last, blob in stream:
            cues += struct.pack("<HHI", first, last, keep(blob))
        cues += struct.pack("<HHI", 0xFFFF, 0, 0)
    streams = struct.pack("<3I", *(12 + s for s in starts)) + cues
    card_table = b"".join(struct.pack("<I", keep(blob)) for blob in cards)
    sections = [streams, card_table, records, bytes(items), glyphs.pack()]
    head, body = [], bytearray()
    for section in sections:
        section += b"\0" * (-len(section) % 4)
        head.append(4 * len(sections) + len(body))
        body += section
    return struct.pack(f"<{len(sections)}I", *head) + bytes(body)


def code(stage, tree):
    """Assemble the player hooks with their data into the entry."""
    start, count = tree.entries[ENTRY]
    blob = stage / f"{ENTRY}.bin"
    entry = tree.data["data"][start * 2048:(start + count) * 2048]
    blob.write_bytes(entry)
    (stage / "movie.dat").write_bytes(data())
    subprocess.run([ROOT / "tools/armips/armips.exe", ROOT / "tools/asm/movie.asm", "-erroronwarning"],
                   cwd=stage, check=True)
    new = blob.read_bytes()
    if len(new) != len(entry):
        raise ValueError("the movie player grew")
    tree.data["data"][start * 2048:(start + count) * 2048] = new
    blob.unlink()
    (stage / "movie.dat").unlink()


def video_sectors(pak, first, frame):
    """Offsets (2336-byte sectors) of the chunks of one frame, in order; first: sector where the movie starts."""
    found = {}
    pos = first * 2336
    while pos < len(pak):
        magic, chunk, count, number = struct.unpack_from("<IHHI", pak, pos + 8)
        if magic == 0x80010160 and not pak[pos + 2] & 4:
            if number == frame:
                found[chunk] = pos
                if len(found) == count:
                    return [found[i] for i in range(count)]
            elif number > frame:
                break
        pos += 2336
    raise ValueError(f"no frame {frame}")


def wall_frames(tree):
    """Copy the empty wall's bitstream over black frames of the credits."""
    path = tree / "TIM.PAK"
    pak = bytearray(path.read_bytes())
    source = video_sectors(pak, CREDITS_AT, WALL_FRAME)
    size, = struct.unpack_from("<I", pak, source[0] + 8 + 12)
    picture = b"".join(pak[p + 40:p + 40 + 2016] for p in source)[:size]
    start_of_stream = bytes(pak[source[0] + 8 + 20:source[0] + 8 + 28])
    for frame in COPIES:
        target = video_sectors(pak, CREDITS_AT, frame)
        if size > 2016 * len(target):
            raise ValueError(f"frame {frame} has no room for the wall")
        for i, p in enumerate(target):
            struct.pack_into("<I", pak, p + 8 + 12, size)
            pak[p + 8 + 20:p + 8 + 28] = start_of_stream
            pak[p + 40:p + 40 + 2016] = picture[i * 2016:(i + 1) * 2016].ljust(2016, b"\0")
    path.write_bytes(pak)
