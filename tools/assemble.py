"""Run one of tools/asm/*.asm on a copy of a file and report exactly which bytes it writes.

armips patches in place and says nothing about where, so the file is assembled three times: onto its real bytes (the
result) and onto all-00 and all-FF images of the same size. A byte either fill lost is one the source writes."""
import subprocess
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def assemble(source, name, content, files=()):
    """(new bytes, [(start, end)]) for tools/asm/<source>, which opens <name> and may .incbin the (name, bytes) files."""
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for blob_name, blob in files:
            (work / blob_name).write_bytes(blob)
        for data in (content, bytes(len(content)), b"\xff" * len(content)):
            (work / name).write_bytes(data)
            subprocess.run([ROOT / "tools/armips/armips.exe", ROOT / "tools/asm" / source, "-erroronwarning"],
                           cwd=work, check=True)
            results.append((work / name).read_bytes())
    new, zeros, ones = results
    if not len(new) == len(zeros) == len(ones) == len(content):
        raise ValueError(f"{source}: the file changed size")
    written = (np.frombuffer(zeros, np.uint8) != 0) | (np.frombuffer(ones, np.uint8) != 0xFF)
    edges = np.flatnonzero(np.diff(np.concatenate(([False], written, [False]))))
    return new, [(int(a), int(b)) for a, b in zip(edges[::2], edges[1::2])]
