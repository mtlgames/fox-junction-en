"""encode.py: one English script entry -> the bytes of its field(s), or the reasons it doesn't fit.

Shared by batches.py (the check) and the build (insertion), so a line that passes the check is the line that ships.
English notation: [n] line break, [yesno] the two answers at the Japanese cell positions, %s / ＠ / ＄ / ＄１ / ＄２ the
game's own controls. Fullwidth symbols (：｜．－) and digits stay single cells; ASCII packs two letters to a cell."""
import re

import latin
import messages
import widths

PAD = "　".encode("cp932")
# NUL-terminated messages: trailing spaces would run past the box, or stand between a name and " gained!"
NUL_PADDED = {"memory_card", "battle"}
ANSWERS = re.compile(r"(?:\[n\])?　+はい　+いいえ$")
CURSOR = re.compile(r"＄[１２]?|＠")  # cursor spots and numbered variables: filled in by position, so the order is fixed
CONTROL = re.compile(rf"(%s|\[n\]|{CURSOR.pattern})")
SYMBOLS = set("：｜．－～／＜＞▼⇒×・" + "０１２３４５６７８９" + "ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺ")
# columns, rows per box (docs/boxes.tsv has the measured widths). Boxes not listed: one row of the group's line_max.
WRAPPED = {"description": (26, 2), "option_help": (26, 2), "destination": (26, 2), "bearings": (26, 2),
           "assembly": (26, 2), "memory_card": (32, 3)}
ONE_ROW = {"menu_format": 32, "slot": 16, "clear_count": 18, "ranking_format": 32, "menu": 16, "area_name": 8,
           "player_name": 10, "choice": 8, "ranking": 32, "assembly_choice": 26, "battle": 32, "transfer": 32,
           "item_name": 16, "part_name": 16, "status_name": 10, "item_prompt": 26, "option_prompt": 26,
           "default_name": 10}


# Memory-card prompts the game finishes itself: formats 1425_00104 (yes/no) and 1425_0017c (free blocks) land on the
# row after these, so the text may use this many rows and the message keeps its Japanese row count.
OVERDRAWN = {"1425_07791": 1, "1425_077f4": 1, "1425_08433": 2, "1425_08496": 2, "1425_084f9": 2, "1425_07899": 2}


def cells(text, formatted=False):
    """Bytes of one run of text: letter pairs, SJIS symbols and raw controls."""
    out = bytearray()
    for part in CONTROL.split(text):
        if part == "%s" and formatted or part[:1] in "＄＠" and part:
            out += part.encode("cp932")
        elif part == "[n]":
            out += b"\r\n"
        else:
            for run in re.findall(r"[ -~]+|[^ -~]+", part):
                out += latin.pair(run) if run.isascii() else run.encode("cp932")
    return bytes(out)


def pad(row, data):
    """The bytes filled out to the field, as the build stores them."""
    room = row["max"] - len(data)
    if room < 0:
        raise ValueError(f"{row['id']}: {len(data)} bytes, the field holds {row['max']}")
    if row["box"] in NUL_PADDED:
        return data + bytes(room)
    if room % 2:
        raise ValueError(f"{row['id']}: odd number of bytes left")
    return data + PAD * (room // 2)


def pool(row):
    """(columns, rows per page) when the row's text is a table-driven message, else None."""
    return next((p[2:] for p in messages.POOLS.values() if row["box"] == p[1]), None)


def buffers(row):
    """The talk rows a message ends on blank: the game writes into them at run time (the slot's play time and area,
    the answers, and all three rows of 1425_082e9, where it builds the delete and copy questions)."""
    if row["box"] != "talk":
        return 0
    blank = [not r["jp"].strip(" 　") for r in row.get("_rows", [])]
    return next((i for i, b in enumerate(reversed(blank)) if not b), len(blank))


def message(row, en):
    """The screen rows a message takes from its pool; row["rows"] is the Japanese count. A prompt the game finishes
    itself, or writes into, keeps all of its rows, blank ones included."""
    lines = messages.wrap(en or row["jp"].rstrip(" 　"), pool(row)[0])
    if row["id"] in OVERDRAWN or buffers(row):
        lines += [""] * (row["rows"] - len(lines))
    return lines


def fields(row, en):
    """[bytes] for the row's field; one item per screen row for a message. Never pads to the slot: the build does."""
    formatted = "%s" in row["jp"]
    if pool(row):
        return [cells(line) for line in message(row, en)]
    tail = ANSWERS.search(row["jp"])
    group = widths.group(row)
    if tail:
        # Yes and No go where はい and いいえ were: the cursor positions are fixed.
        prompt = row["jp"][:tail.start()]
        text, blank = en.replace("[yesno]", ""), ""
        while text.endswith("[n]"):  # a trailing break is a blank row the Japanese has too: joining would drop it
            text, blank = text[:-3], blank + "[n]"
        lines = messages.wrap(text, 32)
        breaks = tail[0].count("[n]")
        room = -(-len(prompt) // 16) * 32 if breaks else len(prompt) * 2
        body = "".join(line.ljust(32) for line in lines).rstrip()
        if len(body) > room:
            raise ValueError(f"prompt takes {len(body)} columns, the answers start after {room}")
        answers = tail[0].replace("　", "  ").replace("はい", "Yes ").replace("いいえ", "No    ")
        body = body.ljust(len(body) + len(body) % 2 if breaks else room)
        return [cells(body) + cells(blank) + cells(answers)]
    if formatted or "＄" in en:
        return [cells(en, formatted)]
    if group in WRAPPED and "[n]" not in row["jp"]:
        lines = messages.wrap(en, WRAPPED[group][0])
        return [b"".join(cells(line.ljust(WRAPPED[group][0])) for line in lines[:-1]) + cells(lines[-1])]
    return [cells(en)]


def problems(row, en):
    """Everything the engine would reject or draw wrong. Empty when the line ships as it is."""
    bad = [c for c in dict.fromkeys(re.sub(r"\[\w+\]|＄[１２]?|＠", "", en)) if not (" " <= c <= "~" or c in SYMBOLS)]
    if bad:
        return [f"unencodable characters {bad}"]
    want, have = CURSOR.findall(row["jp"]), CURSOR.findall(en)
    if want != have:
        return [f"game controls differ: JP {want} EN {have}"]
    try:
        data = fields(row, en)
    except ValueError as e:
        return [str(e)]
    if box := pool(row):
        cols, _ = box
        text = messages.wrap(en, cols)
        out = [f"word over {cols} columns: {line!r}" for line in text if messages.columns(line) > cols]
        if len(text) > OVERDRAWN.get(row["id"], 99):
            out.append(f"takes {len(text)} rows, the game draws over row {OVERDRAWN[row['id']] + 1}")
        elif buffers(row) and en and len(text) > row["rows"] - buffers(row):
            out.append(f"takes {len(text)} rows, the game writes into row {row['rows'] - buffers(row) + 1}")
        if len(data) > row["rows"] + 1:
            out.append(f"takes {len(data)} rows, the Japanese has {row['rows']} (one more is the limit)")
        return out
    out = []
    if len(data[0]) > row["max"]:
        out.append(f"{len(data[0])} bytes, the field holds {row['max']}")
    group = widths.group(row)
    if ANSWERS.search(row["jp"]):
        return out
    try:
        shown = widths.expand(row, data[0].replace(b"\x7f", b"%%" if "%s" in row["jp"] else b"%").decode("cp932"))
    except (ValueError, TypeError) as e:
        return [f"format arguments differ: {e}"]
    cols, rows = WRAPPED.get(group, (ONE_ROW.get(group, 32), 1))
    if "[n]" in row["jp"]:
        cols, rows = 32, 3
    if (group in WRAPPED or "[n]" in row["jp"]) and row["box"] not in NUL_PADDED:
        shown += "　" * ((row["max"] - len(data[0])) // 2)  # the padding the build adds is drawn too
    elif rows == 1:
        shown = shown.rstrip()
    if len(messages.screen(shown, cols)) > rows:
        out.append(f"over {rows} x {cols} columns: {shown!r}")
    return out
