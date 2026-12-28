"""Window assignments and worst-case printable text for the paired-letter renderer."""
import re

import markers

# One conversion per %s. Names = five cells. The copy screen uses the expanded
# 8-cell slot label. Two-cell words like @ and $ here are cursor glyph slots.
ARGUMENTS = {
    "1425_0008c": (2, 10), "1425_000a8": (16,), "1425_000bc": (16,),
    "1425_000d0": (2, 10), "1425_000ec": (2, 8, 2, 8), "1425_00104": (2, 8, 2, 8),
    "1425_0011c": (2, 10), "1425_00128": (2,),
    "1425_0013c": (2, 2, 2, 2, 8, 2, 2, 2, 2, 2), "1425_0017c": (2, 2),
    "1425_001b4": (2, 2, 2), "1425_001c8": (2, 2, 2, 2, 2, 10),
    "1425_001e4": (2, 2, 2, 2, 2, 2, 10),
    "1429_006a8": (16, 2, 2), "1429_006e4": (16,), "1429_0078c": (16,),
    "1429_007b4": (16,), "1429_007f8": (2, 2),
}


def group(row):
    key = row["id"]
    if key in ("1425_0011c", "1425_00128"):
        return "slot"
    if key == "1425_001b4":
        return "clear_count"
    if key == "1429_60bf8":
        return "status_name"
    if key in ("1429_62794", "1429_627cc"):
        return "bearings"
    return row["box"]


def expand(row, text, values=None):
    args = ARGUMENTS.get(row["id"], ())
    if text.count("%s") != len(args):
        raise ValueError(row["id"])
    if args:
        values = values or tuple("8" * n for n in args)
        assert tuple(len(s.encode("cp932")) for s in values) == args
        text = text % values
    text = re.sub("＄[１２]", "8888", text)
    return text.replace("＠", "  ").replace("＄", "  ").replace("[n]", "\n").replace("\r\n", "\n")


def pages(text, cols, limit):
    """Explicitly charge each drawn cell. Do not trim spaces that the game advances over."""
    lines = []
    for line in text.split("\n"):
        while len(line) > cols:
            lines.append(line[:cols])
            line = line[cols:]
        lines.append(line)
    if len(lines) > limit:
        raise ValueError(f"{cols} x {limit} overflow: {text!r}")
    return "\\n".join(lines)


def export(path):
    records = {}
    lines = ["#id\tgroup\tjp\ten"]
    for i, row in enumerate(markers.records()):
        data = markers.probe(i, row)
        if not data:
            continue
        key = row["id"]
        records[key] = data
        box = group(row)
        jp = expand(row, row["jp"]).replace("\n", "\\n")
        en = expand(row, data.decode("cp932"))
        if box == "name_grid":
            en = pages(en, 30, 6)
        elif box == "compass":
            # Two-glyph lookup pairs copied into 4-byte variable slots.
            for j in range(32):
                lines.append(f"{key}#{j}\t{box}\t{jp[j*2:j*2+2]}\t{en[j*4:j*4+4]}")
            continue
        elif box in ("battle", "memory_card"):
            en = pages(en, 32, 3)
        elif box in ("description", "assembly", "destination", "bearings", "option_help"):
            en = pages(en, 26, 2)
        elif box == "status_name":
            en, jp = en.rstrip(), jp.rstrip()
        if box == "name_grid":
            en = en.translate({127: 37})
        lines.append(f"{key}:{markers.label(i)}\t{box}\t{jp}\t{en}")
    path.write_text("\n".join(lines) + "\n", encoding="utf8")
    return records
