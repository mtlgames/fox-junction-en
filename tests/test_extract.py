"""Phase 4 gate. All evidence comes from the verified original, never work/ or build/."""
import json
import re
import struct
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import extract
import re_scan
import text_refs

# Independent bounds and record counts, including the single-cell and ASCII tables.
# Each interval includes trailing terminators, excluding unrelated binary tables below.
RANGES = {
    "exe": [(0x5E338, 0x5E6CC, 23)],
    "1425": [(0x8C, 0x1FE, 14), (0x6FB4, 0x89F0, 228), (0x8A2C, 0x8A32, 2)],
    "1429": [(0x668, 0x814, 9), (0x1070, 0x1134, 9), (0x5B820, 0x5B848, 2),
             (0x5BBC0, 0x5D2E8, 181), (0x5D5A8, 0x611CB, 553), (0x61D20, 0x62A66, 150),
             (0x70024, 0x70063, 8)],
    "1430": [(0x104, 0x184, 18)],
}
BINARY = {
    "exe": [(0x5E3D8, 0x5E3E0)],
    "1425": [(0x1A0, 0x1B4), (0x85A0, 0x85AC), (0x87D4, 0x8878)],
    "1429": [(0x690, 0x6A8), (0x6D0, 0x6E4), (0x70C, 0x724), (0x750, 0x78C),
             (0x7E0, 0x7F8), (0x60BE4, 0x60BF8), (0x60CDC, 0x60D3C),
             (0x60E00, 0x60F40), (0x61180, 0x61190), (0x7002C, 0x7003C)],
}


@pytest.fixture(scope="module")
def files():
    return extract.original()


@pytest.fixture(scope="module")
def banks():
    return {p.stem: json.loads(p.read_text("utf8")) for p in extract.SCRIPT.glob("*.json")}


@pytest.fixture(scope="module")
def coverage(files, banks):
    """Mark every payload byte. NULs and binary tables must remain untouched."""
    masks = {name: bytearray(len(files[name])) for name in RANGES}
    for bank, rows in banks.items():
        name = bank.split("_")[0]
        for row in rows:
            pos = row["offset"]
            end = pos + row["max"]
            assert any(a <= pos < end <= b for a, b, _ in RANGES[name]), row["id"]
            assert not any(masks[name][pos:end]), row["id"]
            assert 0 not in files[name][pos:end], row["id"]
            masks[name][pos:end] = b"\1" * (end - pos)
    return masks


def test_roundtrip(files, banks):
    fresh = extract.extract(files)
    assert fresh.keys() == banks.keys()
    codec = extract.japanese_table()
    ids = set()
    for bank, rows in banks.items():
        data = files[bank.split("_")[0]]
        for row, source in zip(rows, fresh[bank], strict=True):
            assert row["id"] not in ids
            ids.add(row["id"])
            # The target, notes and status may change during translation.
            for key in ("id", "offset", "jp", "ptr"):
                assert row[key] == source[key], row["id"]
            assert isinstance(row["en"], str)
            pos, size = row["offset"], row["max"]
            raw = data[pos:pos+size]
            jp, used = codec.decode(raw, length=size)
            assert (jp, used) == (row["jp"], size)
            assert codec.encode(jp) == raw, row["id"]
            assert jp == raw.decode("cp932").replace("\r\n", "[n]"), row["id"]
    assert len(ids) == 1197


def test_ranges(files, banks, coverage):
    for name, ranges in RANGES.items():
        rows = [r for bank, records in banks.items() if bank.startswith(name + "_") for r in records]
        mask = coverage[name]
        expected = bytearray(len(mask))
        for start, end, count in ranges:
            assert sum(start <= row["offset"] < end for row in rows) == count
            expected[start:end] = bytes(int(b != 0) for b in files[name][start:end])
        for start, end in BINARY.get(name, []):
            expected[start:end] = bytes(end - start)
        for pos, (actual, want) in enumerate(zip(mask, expected, strict=True)):
            assert actual == want, f"{name}:{pos:#x} coverage {actual}, expected {want}"
    assert sum(map(sum, coverage.values())) == 30771


def test_targets(files, banks, coverage):
    for name, mask in coverage.items():
        starts = {row["offset"]: row for bank, rows in banks.items()
                  if bank.startswith(name + "_") for row in rows}
        if name in extract.POINTERS:
            first, end, base = extract.POINTERS[name]
            words = 0
            for pos in range(first, end, 4):
                addr, = struct.unpack_from("<I", files[name], pos)
                if addr != 0xFFFFFFFF:
                    assert pos in starts[addr - base]["ptr"]
                    words += 1
            assert words == {"exe": 8, "1429": 160}[name]
        # A store updates the clock inside the memory-card title. No other
        # direct text reference should land inside an extracted field.
        for hi, lo, target in text_refs.code_refs(files[name], text_refs.BASE[name]):
            if 0 <= target < len(mask) and mask[target] and target not in starts:
                assert (name, hi, lo, target) == ("exe", 0xC1B4, 0xC1C0, 0x5E352)
        if name == "1429":
            assert starts[0x61D80]["max"] == 32
            assert starts[0x61DA0]["jp"].startswith("  ＠")
            assert starts[0x60D3C]["jp"].startswith("ゼンマイ")


def test_unmasked_scan(files, coverage):
    assert len(files) == 1434  # EXE and all 1433 DATAFILE entries
    names = ("ケイジ", "ティズ", "パルマータ", "ストロード", "ギアドライブ",
             "マックス", "キット", "リキ", "リョウ", "ラン", "ケイ", "ロング", "ビッグ", "ファイン", "ドク")
    pattern = re.compile(b"|".join(re.escape(n.encode("cp932")) for n in names))
    for name, data in files.items():
        hits = [(off, len(text) * 2) for off, text in re_scan.runs(data, 4)]
        hits.extend((m.start(), len(m[0])) for m in pattern.finditer(data))
        for off, size in hits:
            if name == "1432" and 0x754 <= off < 0x4C65C:  # results-screen compressed TIM
                continue
            if name == "1429" and off == 0x3ED30:  # lhu / sw in MIPS code
                continue
            assert name in coverage and all(coverage[name][off:off+size]), f"{name}:{off:#x}"


def test_unknown_byte_and_newline():
    table = extract.japanese_table()
    raw = b"\x81\x40\xff\r\n\x82\xa0\x81\x40"
    jp, used = table.decode(raw, length=len(raw))
    assert (jp, used) == ("　[FF][n]あ　", len(raw))
    assert table.encode(jp) == raw


def test_dump_protects_translations(tmp_path):
    extract.dump({"saved": [{"en": "Keep me"}]}, tmp_path)
    with pytest.raises(FileExistsError):
        extract.dump({"new": [], "saved": []}, tmp_path)
    assert not (tmp_path / "new.json").exists()
    assert json.loads((tmp_path / "saved.json").read_text("utf8")) == [{"en": "Keep me"}]
