"""Marker invariants independent of the emulator and the skill."""
import re
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import latin
import markers
import widths


def test_font():
    font = latin.font()
    assert len(font) == 96 * 12
    assert all(x & 0x81 == 0 for x in font)
    assert font[:12] == bytes(12)
    for i in range(32, 127):
        cell = latin.pair(chr(i))
        assert len(cell) == 2 and cell[1] == 32
        assert 32 <= cell[0] < 128 and cell[0] != 37
        assert font[(cell[0]-32)*12:(cell[0]-31)*12] == font[(i-32)*12:(i-31)*12]
    assert latin.pair("Jo") + latin.pair("y") == b"Joy "
    assert set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ") <= set(markers.GRID[:85])
    assert markers.GRID[85:] == "BSEND"
    with pytest.raises(ValueError):
        latin.pair("ß")


def test_every_marker():
    seen = set()
    for i, row in enumerate(markers.records()):
        data = markers.probe(i, row)
        if row["box"] in ("compass", "name_grid"):
            assert len(data) == row["max"]
            continue
        if row["status"] in ("padding", "lookup", "ascii"):
            assert data is None
            continue
        assert len(data) == row["max"]
        code = markers.label(i)
        assert code.encode() in data and code not in seen
        seen.add(code)
        original = row["jp"].replace("[n]", "\r\n").encode("cp932")
        controls = rb"%s|\r\n|\x81[\x90\x97]"
        assert [(m.start(), m[0]) for m in re.finditer(controls, data)] == [
            (m.start(), m[0]) for m in re.finditer(controls, original)]
    assert len(seen) == 1087


def test_widths(tmp_path):
    out = tmp_path / "text.tsv"
    assert len(widths.export(out)) == 1089
    boxes = Path(__file__).resolve().parents[1] / "docs/boxes.tsv"
    limits = {f[0]: int(f[2]) for s in boxes.read_text(encoding="utf8").splitlines()
              if not s.startswith("#") for f in [s.split("\t")]}
    used = set()
    for s in out.read_text(encoding="utf8").splitlines()[1:]:
        key, group, jp, en = s.split("\t")
        assert jp and max(map(len, en.split("\\n"))) <= limits[group], key
        used.add(group)
    # letters the English build puts into other lines; the marker build leaves them in Japanese
    assert used == set(limits) - {"part_code", "part_suffix"}
    with pytest.raises(ValueError):
        widths.pages("x" * 53, 26, 2)
