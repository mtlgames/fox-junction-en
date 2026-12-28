"""credits_scan.py: what each frame of the credits movie shows, for the player that draws the English over it.

    python -X utf8 tools/str_frames.py TIM.PAK:41930-87096      (once: decodes the frames into work/frames/)
    python -X utf8 tools/credits_scan.py                        writes script/credits_frames.tsv

A frame is the empty stone wall, faded, in some columns (the strip wipes) and a picture or black in the others. Over
the wall columns the Japanese card text is painted out and the English drawn. Per frame: fade of the wall (0-32),
strength of the card text (0-32) and the wall columns as start-end ranges. Also prints the box all Japanese text lies
in (the only part of the wall the player has to keep)."""
import csv
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FRAMES = ROOT / "work/frames/TIM_PAK_41930-87096"
WALL = 170  # a frame with no card, full brightness
FADE_IN_END = 26  # the movie opens from black: up to here the whole frame is the faded wall
COUNT = 3011
EDGE = 14  # rows at the top and bottom that no card text reaches


def frame(n):
    return np.asarray(Image.open(FRAMES / f"f{n:06d}.png").convert("RGB"), np.float32)


def cards():
    out = {}
    with (ROOT / "script/credits.tsv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            out[r["id"].split("_")[0]] = (int(r["start"]), int(r["end"]))
    return out


def wall_columns(img, wall):
    """(fade 0..1, boolean per column): the columns whose top and bottom rows are the wall at one brightness."""
    rows = np.r_[0:EDGE, 240 - EDGE:240]
    a, w = img[rows], wall[rows]
    k = (a * w).sum(axis=(0, 2)) / (w * w).sum(axis=(0, 2))  # best brightness per column
    miss = np.abs(a - k[None, :, None] * w).mean(axis=(0, 2))
    ok = (miss < 5) & (k > 0.06) & (k < 1.15)
    if not ok.any():
        return 0.0, ok
    fade = float(np.median(k[ok]))
    ok &= np.abs(k - fade) < 0.12
    return min(fade, 1.0), ok


def ranges(mask):
    edges = np.flatnonzero(np.diff(np.r_[0, mask.astype(np.int8), 0]))
    return list(zip(edges[::2], edges[1::2]))


def main():
    wall = frame(WALL)
    spans = cards()
    rows, strength = [], {}
    box = [320, 240, 0, 0]
    for n in range(1, COUNT + 1):
        img = frame(n)
        fade, ok = wall_columns(img, wall)
        # a lone narrow "wall" run inside a picture is a coincidence of colours
        runs = [(a, b) for a, b in ranges(ok) if b - a >= 3]
        card = next((name for name, (a, b) in spans.items() if a <= n <= b), None)
        ink = 0.0
        if n <= FADE_IN_END or (card and 0 < fade * 32 <= 3.5):  # nearly black: paint the whole frame
            runs = [(0, 320)]
        if runs and fade:
            cols = np.zeros(320, bool)
            for a, b in runs:
                cols[a:b] = True
            extra = (img - fade * wall)[:, cols].mean(axis=2)
            lit = extra > 40
            ink = float(extra[lit].mean() * lit.sum() / cols.sum()) if lit.any() else 0.0
            if lit.sum() > 20:
                ys, xs = np.nonzero(extra > 25)
                xs = np.flatnonzero(cols)[xs]
                box = [min(box[0], xs.min()), min(box[1], ys.min()), max(box[2], xs.max()), max(box[3], ys.max())]
        if card:
            strength.setdefault(card, []).append((n, ink, sum(b - a for a, b in runs)))
        rows.append([n, round(fade * 32), 0, card or "", " ".join(f"{a}-{b}" for a, b in runs)])
    for card, values in strength.items():
        # the text fades with its card: its ink per wall column against the card's usual ink
        full = [ink for _, ink, width in values if width >= 300]
        usual = float(np.percentile(full or [ink for _, ink, _ in values], 75))
        for n, ink, width in values:
            level = 32 if width < 300 else min(32, round(32 * ink / usual)) if usual else 0
            rows[n - 1][2] = level if rows[n - 1][1] > 3 or n <= FADE_IN_END else 0
    with (ROOT / "script/credits_frames.tsv").open("w", encoding="utf-8", newline="\n") as f:
        f.write("frame\tfade\ttext\tcard\twall\n")
        f.writelines("\t".join(map(str, r)) + "\n" for r in rows)
    print("text box", box)
    for card, values in strength.items():
        print(card, " ".join(str(rows[n - 1][2]) for n, _, _ in values[:8]), "...",
              " ".join(str(rows[n - 1][2]) for n, _, _ in values[-6:]))


if __name__ == "__main__":
    main()
