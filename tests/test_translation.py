"""Phase 6: message wrapping and row pools, the compressed-TIM encoder, and the timing of the movie text."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import batches
import ctim
import encode
import extract
import messages


def table(name):
    with open(ROOT / "script" / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def test_wrap_breaks_between_words_and_at_codes():
    assert messages.wrap("one two three", 7) == ["one two", "three"]
    assert messages.wrap("one[n]two", 26) == ["one", "two"]
    assert messages.columns("a：b") == 5  # a fullwidth character starts on an even column


def test_script_marks_match_the_tables_on_the_disc():
    files = extract.original()
    for bank, (tables, box, _, _) in messages.POOLS.items():
        entries = next(es for path, _, es in batches.docs() if path.stem == bank)
        rows = [row for e in entries if e["box"] == box for row in e["_rows"]]
        for _, first, end, _, start in messages.spans(files[bank.split("_")[0]], tables):
            if start != messages.RECIPES and first < end:  # unused table entries have no rows
                assert {r["msg"] for r in rows[first:end]} == {rows[first]["id"]}


def test_a_message_opening_on_a_blank_row_still_needs_english():
    rows = [{"id": i, "msg": "a", "box": "talk", "max": 32, "en": "", "jp": jp, "status": status}
            for i, jp, status in (("a", "　　", "padding"), ("b", "これで　", "untranslated"), ("c", "　　", "padding"))]
    entry, = batches.records(rows)
    assert batches.needs_english(entry)


def test_overdrawn_prompts_are_checked():
    entry = next(e for _, _, es in batches.docs() for e in es if e["id"] == "1425_07791")
    row = {**entry["_row"], "rows": len(entry["_rows"])}
    assert not encode.problems(row, entry["en"])
    assert encode.problems(row, "Can't save data on this card at all. Continue?")


def test_encoder_round_trips_the_title_cards_and_never_grows():
    exe = extract.original()["exe"]
    for off in (0x48DB0, 0x494F8, 0x49BF8):
        t = ctim.parse(exe, off)
        pixels, end = ctim.decode(exe, t)
        new = ctim.replace(exe, off, pixels)
        assert len(new) == end - off
        assert ctim.decode(new, ctim.parse(new, 0))[0] == pixels
        assert len(ctim.encode(pixels, t["w"], t["h"])) <= end - t["mask"] + 8


def test_subtitles_are_in_order_and_do_not_overlap():
    last = {}
    for r in table("fmv.tsv"):
        start, end = float(r["start"]), float(r["end"])
        assert last.get(r["movie"], 0) <= start < end, r["id"]
        assert end - start >= 0.9, r["id"]
        last[r["movie"]] = end


def test_credit_cards_have_one_time_span_each():
    spans = {}
    for r in table("credits.tsv"):
        spans.setdefault(r["id"].split("_")[0], set()).add((int(r["start"]), int(r["end"])))
    assert len(spans) == 45 and all(len(s) == 1 for s in spans.values())
    order = [s.pop() for s in spans.values()]
    assert all(a[1] < b[0] for a, b in zip(order, order[1:]))
