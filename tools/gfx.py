"""gfx.py: draw the graphics text in English (survey: docs/re/graphics.md), from script/intro.tsv and script/credits.tsv.

    python -X utf8 tools/gfx.py [NAME ...]   draw into build/gfx/ (NAME: one row of IMAGES, or credits)
    python -X utf8 tools/gfx.py --check      draw everything in memory and check it, write nothing

IMAGES are compressed TIMs: each is redrawn in its own palette, only inside its rects, and must pack into the bytes
the original used. build/gfx/NAME.png is the picture, NAME.ctim the bytes for the build to put back at the same place.
The credits movie gets one transparent layer per card (build/gfx/credits/crNN.png), to lay over the wall it is filmed
on. Nothing drawn from the game's art is committed: this script makes it from the user's own disc."""
import argparse
import csv
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import ctim
import extract

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/gfx"
FIRA, CRIMSON = ROOT / "fonts/FiraSansCondensed/FiraSansCondensed-", ROOT / "fonts/CrimsonText/CrimsonText-"


def table(name):
    with open(ROOT / "script" / name, encoding="utf-8", newline="") as f:
        return {r["id"]: r for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)}


def font(face, size):
    return ImageFont.truetype(f"{face}.ttf", size)


def ink(text, face, size, max_width=None, gap=0):
    """The text as an L mask cropped left and right to its ink, on a line of the font's full height; gap widens the
    spaces between words by that many pixels."""
    f = font(face, size)
    ascent, descent = f.getmetrics()
    im = Image.new("L", (int(f.getlength(text)) + size * 2 + gap * text.count(" "), ascent + descent))
    x = size
    for word in text.split(" "):
        ImageDraw.Draw(im).text((x, 0), word, fill=255, font=f)
        x += round(f.getlength(word + " ")) + gap
    box = im.getbbox()
    im = im.crop((box[0], 0, box[2], im.height))
    if max_width and im.width > max_width:
        raise ValueError(f"{text!r}: {im.width} px, {max_width} allowed")
    return im


def nearest(rgb, palette):
    """Palette index of each pixel's closest colour."""
    d = ((rgb[..., None, :].astype(np.int32) - palette.astype(np.int32)) ** 2).sum(axis=-1)
    return d.argmin(axis=-1).astype(np.uint8)


class Picture:
    """A compressed TIM as palette indices, with what is drawn kept in its own colours."""

    def __init__(self, data, off):
        self.data, self.off = bytes(data), off
        self.tim = t = ctim.parse(self.data, off)
        pixels, _ = ctim.decode(self.data, t)
        self.bits, raw = ctim.depth(t), np.frombuffer(pixels, np.uint8)
        if self.bits == 4:
            raw = np.stack([raw & 15, raw >> 4], axis=1)
        self.old = raw.reshape(t["h"], -1)
        self.new = self.old.copy()
        clut = np.frombuffer(t["clut"], "<u2").astype(np.int32)
        self.colours = np.stack([(clut & 31) << 3, (clut >> 5 & 31) << 3, (clut >> 10 & 31) << 3], axis=1)
        self.use(0)
        self.rects = []

    def use(self, n):
        """Draw in palette n: the parts of a texture page can each have their own."""
        self.palette = self.colours[n << self.bits:(n + 1) << self.bits]

    def rgb(self, pixels):
        return self.palette[pixels].astype(np.uint8)

    def rect(self, x, y, w, h):
        self.rects.append((x, y, w, h))
        return self.new[y:y + h, x:x + w]

    def blend(self, mask, x, y, colour, among=None):
        """Lay colour over the picture through an L mask, in the palette's (or among's) colours."""
        a = np.asarray(mask, np.float32)[..., None] / 255
        part = self.new[y:y + mask.height, x:x + mask.width]
        among = np.arange(len(self.palette)) if among is None else np.array(among)
        mixed = self.rgb(part) * (1 - a) + np.array(colour, np.float32) * a
        hit = a[..., 0] > 0.06
        part[hit] = among[nearest(mixed[hit], self.palette[among])]

    def packed(self):
        x = np.nonzero(self.old != self.new)
        inside = np.zeros(self.old.shape, bool)
        for rx, ry, w, h in self.rects:
            inside[ry:ry + h, rx:rx + w] = True
        if not inside[x].all():
            raise ValueError("a pixel outside the declared rects changed")
        flat = self.new.reshape(-1)
        raw = (flat[0::2] | flat[1::2] << 4).astype(np.uint8) if self.bits == 4 else flat
        return ctim.replace(self.data, self.off, raw.tobytes())

    def png(self):
        return Image.fromarray(self.rgb(self.new))


def card(p, text):
    """Stage title card: centred between the two ornaments, in the lettering's ramp of browns."""
    p.rect(0, 9, 160, 22)[:] = 0
    mask = ink(text, f"{FIRA}Medium", 15, 156)
    capital = ink("M", f"{FIRA}Medium", 15).getbbox()
    p.blend(mask, (160 - mask.width) // 2, 20 - (capital[1] + capital[3]) // 2, p.palette[15])


def scroll(p, rows):
    """The intro monologue: two 320 px columns (the second one starts at x 512), 22 px a line, as in the original."""
    starts = {"in01": (160, 111), "in02": (160, 221), "in03": (160, 331), "in04": None, "in05": (672, 154),
              "in06": (672, 264), "in07": (672, 374)}
    p.rect(0, 100, 320, 412)[:] = 0
    p.rect(512, 0, 320, 420)[:] = 0
    for key, at in starts.items():
        for i, line in enumerate(rows[key]["en"].split("[n]")):
            if key == "in04":  # its first line ends the first column, the rest start the second
                x, y = (160, 485) if i == 0 else (672, (i - 1) * 22)
            else:
                x, y = at[0], at[1] + i * 22
            mask = ink(line, f"{FIRA}MediumItalic", 16, 304)
            p.blend(mask, x - mask.width // 2, y, p.palette[15], [0, 5, 10, 15])  # four shades: it must pack small


def ribbon(p, _):
    """The katakana reading of the English logo has no job in English: the ornament closes into one line instead."""
    x, y, w, h = 133, 267, 370, 62
    part = p.rect(x, y, w, h)
    old = p.rgb(p.old).astype(np.float32)
    patch = old[y + h:y + 2 * h, x:x + w]  # the stone and the cloak's folds run on below the ribbon
    fade = np.zeros((h, w), np.float32)
    fade[3:-3, 8:-7] = 1  # the ornaments' own edges stay
    soft = Image.fromarray((fade * 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(2))
    a = np.asarray(soft, np.float32)[..., None] / 255
    text = np.zeros((h, w), bool)
    text[:, 5:-4] = True
    mixed = nearest(old[y:y + h, x:x + w] * (1 - a) + patch * a, p.palette)
    part[text] = mixed[text]
    part[10:19] = p.old[y + 10:y + 19, 100:101]  # the ornament's bar, carried across


def sound(p, rows):
    """Labels on alternate lines, like the original's (it is drawn over the picture, interlaced)."""
    for key, (x, y, w, h), tail in (("gx05", (0, 4, 168, 34), ""), ("gx06", (0, 42, 100, 34), ""),
                                    ("gx07", (0, 82, 60, 28), ""), ("gx08", (112, 82, 60, 28), "")):
        part = p.rect(x, y, w, h)
        used = part[part != 0]
        colour = p.palette[np.bincount(used).argmax()]
        shades = [0, *np.unique(used)]
        rows_used = np.nonzero(part.any(axis=1))[0]
        phase = (rows_used[0] + y) % 2
        part[:] = 0
        big = key in ("gx05", "gx06")
        mask = ink(rows[key]["en"], f"{CRIMSON}Bold", 28 if big else 24, w - 2)
        box = mask.getbbox()
        mask = mask.crop((0, box[1], mask.width, box[3]))
        p.blend(mask, x + 2, y + (h - mask.height) // 2, colour, shades)
        lines = np.arange(y, y + h) % 2 != phase
        part[lines] = 0


def wall_sign(p, rows):
    """Painted on the stone wall of signboard town: patch the wall from below the sign, then paint."""
    p.use(4)
    x, y, w, h = 86, 201, 148, 31
    part = p.rect(x, y, w, h)
    part[:] = p.old[y + h + (np.arange(h) - h) % 16, x:x + w]  # the 16 rows below, repeated: copies pack to nothing
    paint = np.bincount(p.old[y + 4:y + h - 4, x + 4:x + w - 4].reshape(-1)).argmax()  # the old letters' flat colour
    colour = p.palette[paint]
    mask = ink(rows["gx09"]["en"].upper(), f"{CRIMSON}Bold", 21, w)
    box = mask.getbbox()
    mask = mask.crop((0, box[1], mask.width, box[3]))
    at = x + (w - mask.width) // 2, y + (h - mask.height) // 2
    shadow = Image.new("L", mask.size)
    shadow.paste(mask, (1, 1))
    p.blend(shadow, *at, p.palette[p.palette.sum(axis=1)[1:].argmin() + 1])  # the darkest but colour 0
    p.blend(mask, *at, colour)


def gallery(p, rows):
    """The shooting-gallery target: two lines of pale stone lettering with a dark edge, over the target's own pattern."""
    p.use(1)
    x, y, w, h = 64, 99, 64, 29
    part = p.rect(x, y, w, h)
    part[:] = p.old[y - 32:y - 32 + h, x:x + w]
    layer = Image.new("L", (w, h))
    for i, word in enumerate(rows["gx10"]["en"].upper().split()):
        mask = ink(word, f"{FIRA}SemiBold", 14, w - 4)
        box = mask.getbbox()
        layer.paste(mask.crop((0, box[1], mask.width, box[3])), ((w - mask.width) // 2, 3 + i * 13))
    edge = layer.filter(ImageFilter.MaxFilter(3))
    p.blend(edge, x, y, p.palette[14], range(1, 16))  # colour 0 is a bright blue nothing here uses
    p.blend(layer, x, y, p.palette[15], range(1, 16))


def poster(p, rows):
    """The monster poster in signboard town: its title runs down the right side, one letter a line."""
    p.use(10)
    x, y, w, h = 170, 195, 18, 53
    part = p.rect(x, y, w, h)
    part[:, 4:] = p.old[248 + np.arange(h) % 2, x + 4:x + w]  # the two bare rows under the title
    part[:, :4] = part[:, 4:8]
    layer = Image.new("L", (w, h))
    letters = rows["gx11"]["en"].upper()
    for i, letter in enumerate(letters):
        mask = ink(letter, f"{CRIMSON}Bold", 56)
        mask = mask.crop(mask.getbbox())
        mask = mask.resize((round(mask.width * 13 / 40), 9), Image.Resampling.BOX)
        layer.paste(mask, ((w - mask.width) // 2, i * (h - 9) // (len(letters) - 1)))
    p.blend(layer.point(lambda v: min(255, v * 3 // 2)), x, y, p.palette[2])


# name: (bank as in extract.original(): "exe" or a DATAFILE entry number, offset, drawing)
IMAGES = {
    "card_departure": ("exe", 0x48DB0, lambda p, r: card(p, r["gx01"]["en"])),
    "card_past": ("exe", 0x494F8, lambda p, r: card(p, r["gx02"]["en"])),
    "card_time": ("exe", 0x49BF8, lambda p, r: card(p, r["gx03"]["en"])),
    "intro_scroll": ("1426", 0x13B8, scroll),
    "title": ("1427", 0x0, ribbon),
    "sound_test": ("1408", 0x0, sound),
    "sign_wall": ("627", 0x7218, wall_sign),
    "sign_gallery": ("627", 0xED10, gallery),
    "sign_poster": ("627", 0x18, poster),
}


def draw(name, data, rows):
    """(Picture, bytes for the disc) of one row of IMAGES; data: the original bytes of its bank."""
    _, off, paint = IMAGES[name]
    p = Picture(data, off)
    paint(p, rows)
    packed = p.packed()
    if (p.new == p.old).all():
        raise ValueError("still the original picture")
    return p, packed

STYLE = {"credit-title": ("SemiBoldItalic", 22, 22), "credit-role": ("SemiBoldItalic", 15, 18),
         "credit-org": ("SemiBoldItalic", 15, 18), "credit-name": ("SemiBoldItalic", 20, 21),
         "credit-note": ("SemiBoldItalic", 13, 16)}
CORE, GLOW = (255, 246, 236), (214, 120, 84)
SONG = "cr31"  # two columns: what they did, then who


def credit_layout():
    """{card: [(x, y, text, face, size)]}: the lines of each card stacked and centred on the screen."""
    cards = {}
    for r in table("credits.tsv").values():
        cards.setdefault(r["id"].split("_")[0], []).append(r)
    out = {}
    for name, rows in cards.items():
        lines, y = [], 0
        for i, r in enumerate(rows):
            face, size, pitch = STYLE[r["box"]]
            beside = name == SONG and i > 2 and r["box"] == "credit-name"  # on the line of its role
            if r["box"] == "credit-role" and i and not (name == SONG and i > 2):
                y += 14
            if name == SONG and i == 2:
                y += 8
            indent = {"credit-role": 0, "credit-org": 10}.get(r["box"], 12)
            if r["box"] == "credit-name" and any(q["box"] == "credit-org" for q in rows[:i]):
                indent = 18
            x = 96 + indent
            if name == SONG:
                x = 36 if i == 0 else 168 if r["box"] in ("credit-name", "credit-note") else 36
            if name == SONG and i == 1:
                x, beside = 56, False
            if beside:
                y -= pitch - 3
            if r["box"] == "credit-org" and rows[i - 1]["box"] == "credit-name":
                y += 6
            mask = ink(r["en"], f"{CRIMSON}{face}", size, gap=2)
            if r["box"] == "credit-title":
                x = 160 - mask.width // 2
            if x + mask.width > 300:
                raise ValueError(f"{r['id']}: {r['en']!r} ends at x {x + mask.width}")
            lines.append((x, y, r["en"], f"{CRIMSON}{face}", size))
            y += pitch
        if y > 200:
            raise ValueError(f"{name}: {y} px tall")
        out[name] = [(x, 120 - y // 2 + dy, text, face, size) for x, dy, text, face, size in lines]
    return out


def credit_layers():
    """{card: RGBA layer} with the original's warm glow: what the movie player draws, for looking at offline."""
    out = {}
    for name, lines in credit_layout().items():
        text = Image.new("L", (320, 240))
        for x, y, words, face, size in lines:
            mask = ink(words, face, size, gap=2)
            under = text.crop((x, y, x + mask.width, y + mask.height))
            text.paste(ImageChops.lighter(mask, under), (x, y))
        halo = text.filter(ImageFilter.GaussianBlur(2.2)).point(lambda v: min(255, int(v * 1.5)))
        a, b = np.asarray(text, np.float32)[..., None] / 255, np.asarray(halo, np.float32)[..., None] / 255 * 0.8
        alpha = a + b * (1 - a)
        colour = (np.array(CORE) * a + np.array(GLOW) * b * (1 - a)) / np.maximum(alpha, 1e-6)
        out[name] = Image.fromarray(np.concatenate([colour, alpha * 255], axis=2).round().astype(np.uint8), "RGBA")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*", metavar="NAME")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if unknown := set(a.names) - {*IMAGES, "credits"}:
        ap.error(f"unknown: {', '.join(sorted(unknown))}")
    rows, failed = table("intro.tsv"), []
    files = extract.original()  # the verified disc: nothing needs a prior extraction in work/
    for name, (bank, _, _) in IMAGES.items():
        if a.names and name not in a.names:
            continue
        try:
            p, data = draw(name, files[bank], rows)
        except ValueError as e:
            failed.append(f"{name}: {e}")
            continue
        if not a.check:
            OUT.mkdir(parents=True, exist_ok=True)
            p.png().save(OUT / f"{name}.png")
            (OUT / f"{name}.ctim").write_bytes(data)
    if not a.names or "credits" in a.names:
        try:
            layers = credit_layers()
        except ValueError as e:
            failed.append(f"credits: {e}")
        else:
            if not a.check:
                (OUT / "credits").mkdir(parents=True, exist_ok=True)
                for name, im in layers.items():
                    im.save(OUT / "credits" / f"{name}.png")
    print("\n".join(failed) or "graphics ok")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
