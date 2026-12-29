"""The build's own gate (tools/verify_build.py) fails when something is left out or an unintended byte changes. The
English is inserted here into files read off the verified disc: nothing from work/ or build/ is used."""
import functools
import struct
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import assemble
import build
import encode
import gfx
import insert
import movie
import sites
import verify_build as v


@pytest.fixture(scope="module", autouse=True)
def remember():
    """The intended outputs are the same every time: make each once, or the omission test takes minutes."""
    with pytest.MonkeyPatch.context() as patch:
        assembled, drawn, run = {}, {}, assemble.assemble

        def once(source, name, content, files=()):
            key = source, content, tuple(files)
            if key not in assembled:
                assembled[key] = run(source, name, content, files)
            return assembled[key]

        def draw(name, data, rows, paint=gfx.draw):
            if (name, data) not in drawn:
                drawn[name, data] = paint(name, data, rows)
            return drawn[name, data]

        patch.setattr(assemble, "assemble", once)
        patch.setattr(gfx, "draw", draw)
        patch.setattr(movie, "data", functools.cache(movie.data))
        yield


@pytest.fixture(scope="module")
def disc(tmp_path_factory):
    old = v.disc_files(build.DISC)
    tree = tmp_path_factory.mktemp("tree")
    for name, data in old.items():
        (tree / name).write_bytes(data)
    writes = insert.insert(tree)
    return old, {name: (tree / name).read_bytes() for name in insert.FILES}, writes


def place(old, which, offset):
    if which == "exe":
        return v.EXE, offset
    return v.DATA, v.entries_of(old)[int(which)][0] * 2048 + offset


def changed(new, name, start, data):
    out = bytearray(new[name])
    out[start:start + len(data)] = data
    return {**new, name: bytes(out)}


def reverted(old, new, which, a, b):
    name, start = place(old, which, a)
    return changed(new, name, start, old[name][start:start + b - a])


def test_the_build_passes(disc):
    old, new, writes = disc
    assert v.check_files(old, new, writes) == []
    assert v.check_boxes(old, new) == []
    assert v.check_japanese(new) == []


def test_every_omitted_resource_fails(disc):
    old, new, _ = disc
    for name, (which, off, _) in gfx.IMAGES.items():
        size = len(gfx.draw(name, v.bank(old, which), gfx.table("intro.tsv"))[1])
        assert v.check_resources(old, reverted(old, new, which, off, off + size)) == [
            f"picture {name} is not on the disc"]
    compass = next(r for _, (rows, _) in insert.script().items() for r in rows if r["box"] == "compass")
    broken = reverted(old, new, "1429", compass["offset"], compass["offset"] + compass["max"])
    assert any("compass" in p for p in v.check_resources(old, broken))
    for label, which, make in (("paired-letter", "exe", insert.renderer_code),
                               ("name entry", "1425", insert.name_entry_code),
                               ("drum code", "1429", insert.drum_code),
                               ("movie player", "1431", movie.code)):
        a, b = max(make(v.bank(old, which))[1], key=lambda r: r[1] - r[0])
        assert any(p.startswith(label) for p in v.check_resources(old, reverted(old, new, which, a, b)))
    entry = v.bank(old, "1431")
    player = reverted(old, new, "1431", 0, len(entry))  # no hooks, no cues, no cards
    assert any("cues and credit cards" in p for p in v.check_resources(old, player))
    for frame in movie.COPIES:  # one missing copy is enough
        sector = movie.video_sectors(new[v.PAK], movie.CREDITS_AT, frame)[0]
        back = changed(new, v.PAK, sector + 40, old[v.PAK][sector + 40:sector + 40 + 2016])
        assert v.check_resources(old, back) == [f"credits frame {frame} is not a copy of the wall"]


def test_a_lost_buffer_row_is_caught(disc):
    """1425_082e9 is three blank rows where the game builds the copy and delete questions: table entry 61."""
    old, new, _ = disc
    name, at = place(old, "1425", 0x6D84 + 61 * 8 + 4)
    first, end = struct.unpack_from("<2h", new[name], at)
    assert end - first == 3
    assert any("blank rows" in p for p in v.check_text(old, changed(new, name, at, struct.pack("<2h", first, end - 2))))


def test_an_unintended_byte_is_caught(disc):
    old, new, writes = disc
    name, face = place(old, "1425", 0x6D8C)  # the second talk record's face, next to its row numbers
    problems = v.check_writes(old, changed(new, name, face, bytes([new[name][face] ^ 1])), writes)
    assert any("outside the allowed ranges" in p for p in problems)
    assert any("differing bytes outside writes" in p for p in problems)


def test_a_logged_write_to_another_movie_frame_is_caught(disc):
    """Frame 13 follows the last wall copy: logged and written like the others, it is still not allowed."""
    old, new, writes = disc
    at = movie.video_sectors(old[v.PAK], movie.CREDITS_AT, 13)[0] + 40
    byte = bytes([old[v.PAK][at] ^ 1])
    logged = {**writes, v.PAK: writes[v.PAK] + [(at, old[v.PAK][at:at + 1], byte, "extra")]}
    problems = v.check_writes(old, changed(new, v.PAK, at, byte), logged)
    assert problems == [f"TIM.PAK: 1 bytes changed outside the allowed ranges, first {at:#x}"]


def test_a_full_row_before_a_break_costs_a_row(disc):
    """The review's case: 32 columns (or 31, padded to the edge) then [n] leaves the next row empty."""
    old, new, _ = disc
    row = next(r for r in insert.script()["1429_battle"][0] if r["id"] == "1429_61d2c")
    tail = "[n]This is the end.[n]See you next time!"
    for first in ("Thank you for playing this demo!", "Thank you for playing this demo"):
        assert any("over 3 x 32" in p for p in encode.problems(row, first + tail)), first
        data = encode.pad(row, encode.fields(row, first + tail)[0])
        name, at = place(old, "1429", row["offset"])
        assert any(p.startswith("1429_61d2c: takes") for p in v.box_text(old, changed(new, name, at, data))[1])
    assert encode.problems(row, "Thank you for playing this dem" + tail) == []
    assert v.screen_lines("battle", "a" * 32 + "\nb")[0] == ["a" * 32, "", "b"]
    assert v.screen_lines("battle", "a\n\nb" + "　" * 40)[1]  # blank padding scrolls the box too


def test_changed_code_and_a_jump_into_it_are_caught(disc, monkeypatch):
    old, _, _ = disc
    assert sites.check(lambda which: v.bank(old, which)) == []
    start = 0x80146028 - sites.OVERLAY_RAM

    def patched(word, at):
        def original(which):
            data = bytearray(v.bank(old, which))
            if which == "1425":
                data[at:at + 4] = struct.pack("<I", word)
            return bytes(data)
        return sites.check(original)

    jump = 0x08000000 | (0x80146030 >> 2 & 0x3FFFFFF)  # j into the middle of the backspace hook
    assert patched(jump, 0) == ["1425 0x80141418: jumps into replaced code at 0x80146030"]
    assert patched(0x1000FFFF, start) == ["1425 0x80146028: not the original instructions"]
    merged = [s for s in sites.SITES["1425"] if s[0] not in (0x80146028, 0x8014607C)]
    merged.append((0x80146028, 0x80146128, ""))  # one area: the letter key's entry would be its middle
    monkeypatch.setitem(sites.SITES, "1425", tuple(merged))
    assert any("0x80146014: jumps into" in p for p in sites.check(lambda which: v.bank(old, which)))


def test_overwritten_and_overlapping_writes_are_caught(disc):
    old, new, writes = disc
    off, original, data, _ = writes[v.EXE][-1]
    twice = {**writes, v.EXE: writes[v.EXE] + [(off, original, data, "again")]}
    assert any("overlaps" in p for p in v.check_writes(old, new, twice))
    lost = changed(new, v.EXE, off, original)
    assert any("overwritten later" in p for p in v.check_writes(old, lost, writes))


def test_japanese_left_in_a_text_bank_fails(disc):
    old, new, _ = disc
    message = next(r for r in insert.script()["exe_card"][0] if r["box"] == "memory_card")
    broken = reverted(old, new, "exe", message["offset"], message["offset"] + message["max"])
    assert any("SLPS_013.55" in p for p in v.check_japanese(broken))


def test_lines_over_their_box_fail():
    assert v.screen_lines("description", "a" * 20 + " invincible", {"invincible"})[1]
    assert not v.screen_lines("description", "a" * 21 + " for" + "short", {"for", "short"})[1]
    assert v.screen_lines("description", "word " * 12)[1]
