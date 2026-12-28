"""The yes/no prompts: the English answers must sit where the Japanese ones did, because the selection triangle is
drawn at fixed positions (0x8001D1F4). The printer (0x8001A858, 0x8001A908) draws 16 two-byte cells a row, moves on
as soon as the sixteenth is drawn, and CR LF is one more cell-sized code that starts the next row."""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import batches
import encode


def screen(data):
    """{(row, cell): the two bytes drawn there}, stepping as the printer does."""
    out, row, cell = {}, 0, 0
    for i in range(0, len(data), 2):
        code = data[i:i + 2]
        if code[0] == 0:
            break
        if code == b"\r\n":
            row, cell = row + 1, 0
        else:
            out[row, cell] = code
            cell += 1
        if cell >= 16:
            row, cell = row + 1, 0
    return out


def find(shown, word):
    codes = [word[i:i + 2] for i in range(0, len(word), 2)]
    hits = [at for at, code in shown.items()
            if all(shown.get((at[0], at[1] + k)) == c for k, c in enumerate(codes))]
    assert hits, word
    return max(hits)  # the answer, not the same letters in the prompt


def test_answers_stay_where_the_japanese_ones_were():
    seen = []
    for key, entry in batches.index().items():
        row = entry["_row"]
        if not encode.ANSWERS.search(row["jp"]):
            continue
        japanese = screen(row["jp"].replace("[n]", "\r\n").encode("cp932"))
        english = screen(encode.fields(row, entry["en"])[0])
        for jp, en in (("はい", "Yes "), ("いいえ", "No  ")):
            assert find(english, en.encode()) == find(japanese, jp.encode("cp932")), (key, jp)
        seen.append(key)
    assert len(seen) == 8
