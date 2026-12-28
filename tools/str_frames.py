"""str_frames.py: decode a movie or TIM.PAK from the raw disc image and make contact sheets of distinct frames.

    python -X utf8 tools/str_frames.py M1.STR [TIM.PAK:41930-87096 ...] [--out work/frames] [--diff 6] [--cols 8]

FILE:A-B decodes only sectors A up to B of the file (TIM.PAK holds two movies: 0-41930 and 41930-87096).

Reads the file's raw 2352-byte sectors from the .bin (so it works however dumpsxiso stored it), decodes with ffmpeg
(psxstr), and keeps a frame when it differs from the last kept one by more than --diff (mean grey level, 0-255).
Writes <out>/<name>/f%06d.png, kept.tsv (file number = 1-based frame) and sheet_NN.png labelled with frame numbers."""
import argparse
import shutil
import struct
import subprocess
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageStat

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "rom" / "Fox Junction (Japan).bin"


def root_files(disc):
    """{name: (lba, size)} of the ISO9660 root directory of a raw 2352-byte image."""
    def data(lba):
        disc.seek(lba * 2352 + 24)
        return disc.read(2048)

    pvd = data(16)
    lba, size = struct.unpack_from("<I", pvd, 158)[0], struct.unpack_from("<I", pvd, 166)[0]
    out = {}
    for s in range(size // 2048):
        sector, pos = data(lba + s), 0
        while pos < 2048 and sector[pos]:
            rec = sector[pos:pos + sector[pos]]
            name = rec[33:33 + rec[32]].decode("latin-1").split(";")[0]
            out[name] = (struct.unpack_from("<I", rec, 2)[0], struct.unpack_from("<I", rec, 10)[0])
            pos += sector[pos]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="+")
    ap.add_argument("--out", type=Path, default=ROOT / "work" / "frames")
    ap.add_argument("--diff", type=float, default=6)
    ap.add_argument("--cols", type=int, default=8)
    a = ap.parse_args()
    with BIN.open("rb") as disc:
        files = root_files(disc)
        for name in a.names:
            file, _, span = name.partition(":")
            lba, size = files[file]
            if span:
                first, last = (int(v) for v in span.split("-"))
                lba, size = lba + first, (last - first) * 2048
            out = a.out / name.replace(".", "_").replace(":", "_")
            shutil.rmtree(out, ignore_errors=True)
            out.mkdir(parents=True)
            raw = out / "raw.str"
            disc.seek(lba * 2352)
            raw.write_bytes(disc.read(size // 2048 * 2352))
            subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(raw), "-an", "-fps_mode", "passthrough",
                            str(out / "f%06d.png")], check=True)
            raw.unlink()
            frames = sorted(out.glob("f*.png"))
            kept, last = [], None
            for path in frames:
                small = Image.open(path).convert("L").resize((80, 48))
                if last is None or ImageStat.Stat(ImageChops.difference(small, last)).mean[0] > a.diff:
                    kept.append(path)
                    last = small
            (out / "kept.tsv").write_text("".join(f"{p.name}\n" for p in kept), encoding="utf-8")
            per = a.cols * 8
            for n in range(0, len(kept), per):
                group = kept[n:n + per]
                w, h = Image.open(group[0]).size
                w, h = w // 2, h // 2
                sheet = Image.new("RGB", (a.cols * w, (len(group) + a.cols - 1) // a.cols * h), (64, 0, 64))
                for i, path in enumerate(group):
                    x, y = i % a.cols * w, i // a.cols * h
                    sheet.paste(Image.open(path).convert("RGB").resize((w, h)), (x, y))
                    ImageDraw.Draw(sheet).text((x + 2, y + 1), str(int(path.stem[1:])), fill=(0, 255, 0))
                sheet.save(out / f"sheet_{n // per:02d}.png")
            print(f"{name}: lba {lba} {size // 2048} sectors, {len(frames)} frames, {len(kept)} distinct, "
                  f"{(len(kept) + per - 1) // per} sheets")


if __name__ == "__main__":
    main()
