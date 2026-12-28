"""Rebuild Fox Junction. --identity tests a clean round trip without touching build/."""
import argparse
import hashlib
import subprocess
import tempfile
from pathlib import Path

import check_rom

ROOT = Path(__file__).resolve().parents[1]
DISC = ROOT / "rom" / "Fox Junction (Japan).bin"
TOOLS = ROOT / "tools" / "mkpsxiso" / "mkpsxiso-2.30-win64"


def run(tool, *args, cwd):
    exe = TOOLS / f"{tool}.exe"
    if not exe.is_file():
        raise SystemExit(f"Missing {exe}. Run python -X utf8 tools/skill.py fetch_emu.py mkpsxiso")
    result = subprocess.run([exe, *args], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        raise SystemExit(f"{tool} failed ({result.returncode})\n{result.stdout.decode(errors='replace')}")


def verify_identity(image):
    if image.stat().st_size != DISC.stat().st_size:
        raise SystemExit(f"Wrong disc size: {image.stat().st_size}, expected {DISC.stat().st_size}")
    with DISC.open("rb") as original, image.open("rb") as rebuilt:
        while expected := original.read(1024 * 1024):
            actual = rebuilt.read(len(expected))
            if expected != actual:
                offset = rebuilt.tell() - len(actual)
                offset += next(i for i, pair in enumerate(zip(expected, actual)) if pair[0] != pair[1])
                sector, byte = divmod(offset, 2352)
                raise SystemExit(f"Disc differs at 0x{offset:X} (sector {sector}, byte {byte})")
    print(f"Identity passed: all {image.stat().st_size:,} bytes match the original.")


def write_log(folder, writes):
    """One romdiff --writes file per changed file: OFFSET ORIGINAL NEW writer."""
    folder.mkdir(exist_ok=True)
    for name, rows in writes.items():
        (folder / f"{name}.txt").write_text(
            "".join(f"{off:X} {old.hex()} {new.hex()} {who}\n" for off, old, new, who in rows), encoding="utf-8")


def build(identity, markers=False):
    check_rom.check()
    work = ROOT / "work"
    work.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work, prefix="disc-") as tmp:
        stage = Path(tmp)
        # Feed the verified single-track BIN directly. Keep "tree" relative in layout.xml.
        run("dumpsxiso", "-x", "tree", "-s", "layout.xml", DISC, cwd=stage)
        if markers:
            import markers as probes
            probes.insert(stage / "tree")
        elif not identity:
            import insert
            writes = insert.insert(stage / "tree")
        image = stage / "foxjunction_en.bin"
        cue = image.with_suffix(".cue")
        run("mkpsxiso", "-y", "-o", image.name, "-c", cue.name, "layout.xml", cwd=stage)
        lines = [line.strip() for line in cue.read_text().splitlines() if line.strip()]
        if lines != [f'FILE "{image.name}" BINARY', "TRACK 01 MODE2/2352", "INDEX 01 00:00:00"]:
            raise SystemExit(f"Unexpected cue sheet: {lines}")
        if identity:
            verify_identity(image)
        else:
            out = ROOT / "build"
            out.mkdir(exist_ok=True)
            if not markers:
                write_log(out / "writes", writes)
            image = image.replace(out / image.name)
            cue.replace(out / cue.name)
            print(f"Built {image} and {cue.name}")
        with image.open("rb") as f:
            print("SHA-1", hashlib.file_digest(f, "sha1").hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--identity", action="store_true", help="compare unmodified rebuild with the dump")
    mode.add_argument("--markers", action="store_true", help="install Latin renderer and width probes")
    args = parser.parse_args()
    build(args.identity, args.markers)
