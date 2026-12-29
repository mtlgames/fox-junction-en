"""tour.py: the QA tour. Shows every text of the game in its own screens, on the English build and the original disc,
and makes the contact sheets the visual reviewers read.

    python -X utf8 tools/tour.py [CASE ...] [--en | --jp] [--list]

A case is one cold boot: a scene of warp.lua, a routine of tools/debug/tour.lua and its variables. A case whose
inputs did not change since its last good run is skipped. Output (all rebuildable):
  work/qa/tour/<case>/sheet*.png      English sheets          work/qa/tour_jp/<case>/   the same shots on the original
  work/qa/cover/<case>/log.txt        the strings the game read (textcover.py), with build/strings.tsv
  work/qa/run/en|jp/<case>/           the frames themselves"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import build
import cards
import encode
import insert
import messages
import movie
import verify_build
from skill import SKILL

sys.path.append(f"{SKILL}/scripts")
from pool import run_cmd, run_pool  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
QA = ROOT / "work/qa"
STRINGS = ROOT / "build/strings.tsv"
PY = [sys.executable, "-X", "utf8"]
SCRIPTS = ["--script", "tools/debug/warp.lua", "--script", "tools/debug/tour.lua"]
STAGE = 0x80141418
TAGS = {"exe": 0xE0000000, "1425": 0x25000000, "1429": 0x29000000}  # as in tour.lua

# how a case's shots go on its sheets (sheet.py options)
FULL = ["--div", "1", "--cols", "4", "--max", "12"]
LARGE = ["--zoom", "2", "--cols", "2", "--max", "2"]
STATUS = ["--crop", "28,22,264,194", "--zoom", "2", "--cols", "2", "--max", "6"]
TALK = ["--crop", "24,154,272,60", "--zoom", "2", "--cols", "2", "--max", "20"]
WINDOW = ["--crop", "20,62,280,34", "--zoom", "2", "--cols", "2", "--max", "28"]
DRUM = ["--crop", "40,160,240,48", "--zoom", "2", "--cols", "3", "--max", "33"]
SUBS = ["--crop", "0,156,320,72", "--zoom", "2", "--cols", "2", "--max", "16"]


def case(scene, tour, sheet=FULL, jp=True, frames=20000, **variables):
    return {"scene": scene, "tour": tour, "sheet": sheet, "jp": jp, "frames": frames, "vars": variables}


def steps(scene, text, start=None, **more):
    extra = {} if start is None else {"START": start}
    return case(scene, "steps", STEPS=" ".join(text.split()), **extra, **more)


def message_cases():
    """The stage's message window: pickups and traps through the game's own routines, the rest by address."""
    def calls(routine, numbers, name):
        return " ".join(f"{name}{i:03d}:{routine:x}:{i:x}:0" for i in numbers)

    rows = [r for r in insert.script()["1429_battle"][1] + insert.script()["1429_life"][1]
            if r["box"] == "battle" and r["en"]]
    used = [r for r in rows if r["_row"]["offset"] >= 0x6281C or r["_row"]["offset"] < 0x60000]
    direct = " ".join(f"{r['id'][5:]}:8019a780:{STAGE + r['_row']['offset']:x}:0" for r in used)
    drums = " ".join(f"d{k}_{n}:80198810:{k:x}:{n:x}" for k in range(6) for n in (1, 4))
    return {
        "msg_items": case("trial_stage", "messages", WINDOW, LIST=calls(0x80195854, range(0, 43), "i")),
        "msg_parts_1": case("trial_stage", "messages", WINDOW, LIST=calls(0x80195854, range(64, 90), "p")),
        "msg_parts_2": case("trial_stage", "messages", WINDOW, LIST=calls(0x80195854, range(90, 116), "p")),
        "msg_traps": case("trial_stage", "messages", WINDOW, LIST=calls(0x801720C4, [*range(0, 17), 18], "t")
                          + f" enter:8019b38c:0:0 trap:8019a780:{STAGE + 0x62538:x}:0 " + drums),
        "msg_used": case("trial_stage", "messages", WINDOW, LIST=direct),
    }


def drum_cases():
    out = {}
    for kind, count, size in ((0, 59, 12), (1, 21, 11), (2, 19, 10), (3, 4, 4), (4, 4, 4), (5, 9, 9)):
        for n, first in enumerate(range(0, count, size)):
            out[f"drum_{'JLSHKP'[kind]}{n + 1}"] = case(
                "status_screen", "drums", FULL if kind in (3, 4, 5) else DRUM, KIND=kind, FROM=first,
                TO=min(first + size, count) - 1)
    return out


def symbol(name):
    """Address of a label in movie.asm."""
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        entry = verify_build.bank(verify_build.disc_files(build.DISC), str(movie.ENTRY))
        (work / f"{movie.ENTRY}.bin").write_bytes(entry)
        (work / "movie.dat").write_bytes(movie.data())
        subprocess.run([ROOT / "tools/armips/armips.exe", ROOT / "tools/asm/movie.asm", "-sym", "out.sym"], cwd=work,
                       check=True, capture_output=True)
        return int(re.search(rf"(?im)^([0-9a-f]+) {name}\s*$", (work / "out.sym").read_text())[1], 16)


def movie_cases():
    out, state = {}, symbol("state")
    cues = {}
    for r in movie.rows("fmv.tsv"):
        cues.setdefault(r["movie"], []).append((r["id"], (float(r["start"]) + float(r["end"])) / 2 * movie.FPS))
    for name, scene in (("M1", "movie_opening"), ("M2", "movie_2"), ("TIM", "movie_3")):
        out[f"movie_{name}"] = case(scene, "cues", SUBS, jp=False, frames=30000, STATE=state,
                                    STREAM=movie.STREAMS[name], CUES=" ".join(f"{i}:{int(f)}" for i, f in cues[name]))
    names = {}
    for r in movie.rows("credits.tsv"):
        names.setdefault(r["id"].split("_")[0], (int(r["start"]) + int(r["end"])) // 2)
    out["credits"] = case("credits", "cues", FULL, jp=False, frames=45000, STATE=state, STREAM=3,
                          CUES=" ".join(f"{i}:{f}" for i, f in names.items()))
    return out


def card_message_cases():
    """The memory-card box: the save question's pointer turned to each string before the game asks it."""
    out = {}
    for r in insert.script()["exe_card"][1]:
        if r["box"] == "memory_card":
            at = 0x8000F800 + r["_row"]["offset"]
            out[f"card_{r['id'][4:]}"] = steps("save_prompt", f"w32:8006dee0:{at:x} wait:1190 shot:box", 2400)
    return out


COMBINE = "circle:40 down:40 down:40 circle:40 circle:40 down:40 circle:40 triangle:60"
MENU_CASES = {
    "title": steps("title", "every:150:8", 1700, sheet=["--div", "1", "--cols", "2", "--max", "4"]),  # 640x480
    "intro": steps("intro_scroll", "every:200:12", 900),
    "menu_main": steps("main_menu", "shot:a down:40 shot:b down:40 shot:c", 1400),
    "menu_trial": steps("trial_menu", "shot:a down:40 shot:b down:40 shot:c cross:60 shot:d", 1600),
    "menu_extras": steps("extras", "shot:a down:40 shot:b down:40 shot:c down:40 shot:d cross:60 shot:e", 2000),
    "menu_options": steps("options", "shot:a down:40 shot:b down:40 shot:c", 1650),
    "menu_vibration": steps("options", "down:40 circle:90 shot:a down:40 shot:b", 1650),
    "file_areas": steps("card_rename", " ".join(f"w16:80092172:{i:x} wait:20 shot:area{i:02d}" for i in range(13)), 9600),
    **{f"bad_card_{card}{n}": {**steps(scene, text, start), "sav": card}
       for card in ("full", "unformatted")
       for n, (scene, start, text) in enumerate((
           ("story_card_check", 1400, "wait:60 shot:a wait:60 shot:b circle:120 shot:c circle:120 shot:d"),
           ("card_menu_empty", 1500, "wait:60 shot:a wait:60 shot:b circle:120 shot:c circle:120 shot:d"),
           ("save_prompt", 3000, "wait:200 shot:a circle:120 shot:b circle:120 shot:c")), 1)},
    "menu_sound": steps("sound", "shot:a down:40 shot:b right:40 shot:c circle:60 shot:d", 1950),
    "ranking_time": steps("ranking_time", "shot:a down:60 shot:b", 1950),
    "stress_ranking": steps("ranking_time", " ".join(  # ten W in every row: the EXE's defaults, before they are copied
        f"w32:{at + 12 * i:x}:57575757 w32:{at + 12 * i + 4:x}:57575757 w16:{at + 12 * i + 8:x}:5757"
        for at in (0x8006DB9C, 0x8006DB60) for i in range(5)) + " wait:1460 shot:time right:90 shot:level", 500),
    "ranking_level": steps("ranking_level", "shot:a down:60 shot:b", 2350),
    "name_entry": steps("name_entry", "shot:a circle:30 right:30 circle:30 down:30 circle:30 shot:b cross:30 shot:c "
                        "start:40 shot:d circle:90 shot:e", 2050),
    "name_confirm": steps("name_confirm", "shot:a circle:120 shot:b", 2480),
    "story_check": steps("story_card_check", "shot:a circle:150 shot:b", 1450),
    "story_start": steps("story_start", "every:220:12", 2300, frames=9000),
    "story_continue": steps("story_continue", "shot:a circle:120 shot:b circle:120 shot:c circle:120 shot:d", 9100),
    "card_empty": steps("card_menu_empty", "shot:a circle:90 shot:b", 1700),
    "card_menu": steps("card_menu", "shot:a down:40 shot:b down:40 shot:c", 8900),
    "card_rename": steps("card_rename", "wait:100 shot:a circle:90 shot:b circle:90 shot:c cross:40 shot:d cross:40 "
                         "shot:e down:30 circle:30 right:30 circle:30 shot:f start:40 shot:g circle:90 shot:h "
                         "circle:120 shot:i circle:120 shot:j wait:300 shot:k", 9500),
    # the widest name (ten Ws) typed over the old one, saved, and shown by every file screen
    "stress_name": steps("card_rename", "wait:100 circle:90 " + "cross:14 " * 6 + "down:20 " + "right:20 " * 7
                         + "circle:14 " * 10 + "wait:20 shot:typed start:40 circle:90 shot:confirm circle:120 wait:600 "
                         "down:40 circle:300 circle:120 shot:list cross:90 down:40 circle:120 shot:copy circle:90 "
                         "circle:90 shot:copy_ask cross:90 down:40 circle:700 down:40 down:40 circle:300 "
                         "shot:delete circle:90 shot:delete_ask", 9500),
    "card_copy": steps("card_copy", "shot:a circle:90 shot:b down:40 circle:90 shot:c circle:90 shot:d circle:200 "
                       "shot:e wait:300 shot:f", 9600),
    "card_delete": steps("card_delete", "shot:a circle:90 shot:b circle:120 shot:c circle:200 shot:d wait:300 shot:e",
                         9600),
}
STAGE_CASES = {
    "status": steps("status_screen", "shot:map right:60 shot:palmata right:60 shot:item right:60 shot:drum right:60 "
                    "shot:option"),
    "items_1": case("status_screen", "items", IDS="1-40"),
    "items_2": case("status_screen", "items", IDS="41-43 73-90"),
    "items_3": case("status_screen", "items", IDS="91-116"),
    "item_use": steps("status_screen", "inv:1,2,b,4 right:60 right:60 circle:40 circle:40 circle:60 shot:ask circle:60 "
                      "shot:cannot circle:50 down:40 down:40 circle:50 shot:ask2 circle:60 shot:used"),
    "item_trash": steps("status_screen", "inv:1,2,b,4 right:60 right:60 circle:40 down:40 circle:40 circle:60 shot:ask "
                        "right:40 shot:no circle:50 circle:50 circle:60 shot:gone"),
    "item_junk": steps("status_screen", f"inv:1,2,4 right:60 right:60 {COMBINE} shot:ask circle:60 shot:junk"),
    "item_assemble": steps("status_screen", f"inv:49,4c,5b,5c right:60 right:60 {COMBINE} shot:ask circle:60 shot:done"),
    "item_full": steps("status_screen", "w16:8009189e:0 w16:800918a0:0 w16:800918a2:0 inv:49,4c,5b,5c right:60 right:60 "
                       f"{COMBINE} shot:ask circle:60 shot:full"),
    "palmata": steps("status_screen", "w16:8009189e:0 w16:800918a0:3 w16:800918a2:6 inv:5b,5c,60 right:60 circle:60 "
                     "right:40 shot:body circle:50 shot:choose down:40 circle:50 shot:equipped circle:50 right:40 "
                     "shot:body2 circle:50 shot:weapons circle:50 triangle:50 shot:discard"),
    "palmata_none": steps("status_screen", "right:60 circle:60 shot:none circle:60 shot:none2"),
    "options_trial": steps("status_screen", "left:60 circle:40 shot:a circle:60 shot:b cross:40 down:40 shot:c circle:60 "
                           "shot:d cross:40 down:40 shot:e right:40 shot:f"),
    "options_story": steps("story_stage", "start:80 select:80 shot:map left:60 circle:40 circle:60 shot:quit cross:40 "
                           "down:40 circle:60 shot:lobby", 2600),
    "drums_none": steps("status_screen", "right:60 right:60 right:60 circle:60 shot:none"),
    "warp_prompt": steps("trial_stage", "call:8014e6a4:2:b wait:60 shot:no right:30 shot:yes", 1700),
    "up_prompt": steps("trial_stage", "call:8014ece4:0:b wait:60 shot:no right:30 shot:yes", 1700),
    "save_warp_prompt": steps("trial_stage", "w8:8012bd08:1 call:8014f39c:2:11 wait:60 shot:a right:30 shot:b", 1700),
    # the information drums' two messages, built when the drum is picked up and read in the drum list
    "destination": steps("trial_stage", "call:80198fcc:0:2,3,f wait:20 call:80198fcc:1:2,3,3 wait:20 w8:800918ce:f "
                         "start:200 select:400 right:60 right:60 right:60 circle:40 right:40 right:40 right:40 shot:list "
                         "circle:60 shot:h1 cross:60 down:40 circle:60 shot:h2", 1700),
    "uses_1": case("status_screen", "uses", IDS="1-21", SETUP="w16:8009189e:0 w16:800918a0:3"),
    "uses_2": case("status_screen", "uses", IDS="22-42", SETUP="w16:8009189e:0 w16:800918a0:3"),
    "cures_1": case("status_screen", "uses", IDS="31-31 35-35 37-38", AILMENTS=1),
    "cures_2": case("status_screen", "uses", IDS="31-31 35-35 37-38", AILMENTS=5),
    "cures_3": case("status_screen", "uses", IDS="38-38", SETUP="w16:8009189e:0 w16:8009186e:0 w16:800f3bb2:4"),
    "only_one": steps("status_screen", "w16:80091966:18 right:60 right:60 inv:18 circle:60 circle:60 circle:60 circle:60 "
                      "shot:one"),
    # signboard town: taps of 6 frames, 6 apart, walk Cage to the redrawn signs
    "signs_1": steps("area_06", "up:6 " * 150 + "right:6 " * 6 + "shot:kaiju right:6 right:6 shot:all", 1500),
    "signs_3": steps("area_06", "up:6 " * 162 + "right:6 " * 5 + "shot:motion right:6 shot:whole", 1500),
    "signs_2": steps("area_06", "up:6 " * 176 + "right:6 " * 6 + "up:6 " * 30 + "shot:gallery right:6 right:6 shot:near",
                     1500),
    "run_down": steps("status_screen", "w16:80091858:0 right:60 shot:palmata right:60 right:60 shot:drum left:60 inv:11 "
                      "circle:60 circle:60 circle:60 shot:use circle:60 shot:use2"),
    "bodies_1": steps("status_screen", "w16:8009189e:4 w16:800918a0:1 w16:800918a2:2 inv: right:60 circle:60 right:40 "
                      "shot:a circle:50 shot:none cross:40 right:40 shot:b right:40 shot:c triangle:60 shot:discard"),
    "bodies_2": steps("status_screen", "w16:8009189e:5 w16:800918a0:6 w16:800918a2:7 right:60 circle:60 right:40 shot:a "
                      "right:40 shot:b right:40 shot:c"),
    "bodies_3": steps("status_screen", "w16:8009189e:8 w16:800918a0:3 w16:800918a2:0 right:60 circle:60 right:40 shot:a "
                      "right:40 shot:b right:40 shot:c"),
    "demo_end": steps("trial_stage", "call:8018d9e8:0:0 wait:160 shot:a", 1700),
    "demo_notyet": steps("trial_stage", "call:8018d9e8:1:0 wait:80 shot:a", 1700),
    "trap_lost": steps("trial_stage", "w16:801183a2:1 call:801720c4:10:0 wait:90 shot:a circle:60 w16:801183a2:2 "
                       "call:801720c4:11:0 wait:90 shot:b", 1700),
    "trial_clear": steps("trial_clear", "every:150:12", 1500),
    "knocked_out": steps("knocked_out", "every:100:12", 2400),
    "save_prompt": steps("save_prompt", "every:150:12", 2400),
    "rescue_talk": steps("rescue_talk", "every:150:12", 3900),
    "karaoke": steps("karaoke", "every:300:12", 1500),
    "card_story": steps("card_story", "every:30:12", 1300),
    "card_part2": steps("card_part2", "every:30:12", 700),
    "card_trial": steps("card_trial", "every:30:12", 700),
}
AREAS = {f"area_{i:02d}": steps(f"area_{i:02d}", "shot:a start:200 select:200 shot:map", 1500) for i in range(1, 14)}


def cases():
    talk = {f"talk_{n + 1}": case("main_menu", "talk", TALK, FROM=a, TO=a + 13)
            for n, a in enumerate(range(0, 70, 14))}
    out = {**talk, **message_cases(), **drum_cases(), **MENU_CASES, **STAGE_CASES, **AREAS, **card_message_cases(),
           **movie_cases()}
    for name, c in out.items():  # small or dim text: fewer tiles on a sheet, the status screen without its frame
        if c["sheet"] is FULL and (c["scene"] == "status_screen" or name in ("destination", "status")):
            c["sheet"] = STATUS
        elif c["sheet"] is FULL and name.startswith(("bad_card", "card_copy", "card_rename", "name_", "stress", "signs",
                                                     "ranking", "options_", "trap_lost", "area_")):
            c["sheet"] = LARGE
    return out


def strings():
    """{id: the address tour.lua logs for the string on the English build} for every translated entry."""
    old, new = verify_build.disc_files(build.DISC), verify_build.disc_files(verify_build.BUILT)
    out = {}
    for stem, (rows, entries) in insert.script().items():
        bank = stem.split("_")[0]
        where = {}
        if stem in messages.POOLS:  # laid out again: a message is where its table entry now points
            tables, box, _, _ = messages.POOLS[stem]
            members = [r for r in rows if r["box"] == box]
            base, stride = members[0]["offset"], members[1]["offset"] - members[0]["offset"]
            before, after = (messages.spans(verify_build.bank(x, bank), tables) for x in (old, new))
            heads = {e["id"]: e for e in entries}
            for (_, first, end, _, _), (_, a, _, _, _) in zip(before, after):
                for i in range(first, end):
                    if (e := heads.get(members[i]["id"])) and e["_row"] is members[i]:
                        where.setdefault(e["id"], base + a * stride)
                        a += len(encode.message({**e, "rows": len(e["_rows"])}, e["en"]))
            where = {r["id"]: where.get(r["id"]) for r in members}
        for e in entries:
            if e["en"]:
                at = where.get(e["id"], e["_row"]["offset"])
                out[e["id"]] = TAGS[bank] + at if at is not None else 0
    STRINGS.write_text("".join(f"{i}\t{a:08X}\n" for i, a in out.items()), encoding="utf-8", newline="\n")
    return out


def lua(value):
    return str(value) if isinstance(value, int) else f"'{value}'"


def run_case(job, table):
    disc, name = job
    c = table[name]
    frames = QA / "run" / disc / name
    if frames.exists():
        shutil.rmtree(frames)
    frames.parent.mkdir(parents=True, exist_ok=True)
    image = "build/foxjunction_en.cue" if disc == "en" else "rom/Fox Junction (Japan).cue"
    cmd = PY + ["tools/skill.py", "emu.py", image, *SCRIPTS, "--out", str(frames), "--frames", str(c["frames"]),
                "--var", f"SCENE='{c['scene']}'", "--var", f"TOUR='{c['tour']}'"]
    for key, value in c["vars"].items():
        cmd += ["--var", f"{key}={lua(value)}"]
    if "sav" in c:
        cmd += ["--sav", str(cards.OUT / f"{c['sav']}.mcd")]
    if disc == "en":
        cmd.append("--debugger")  # the text log
    log = frames.with_suffix(".txt")
    if code := run_cmd(cmd, log, timeout=600):
        return code
    text = (frames / "log.txt").read_text(encoding="utf-8")
    if "TOUR done" not in text:
        return 90  # ran out of frames
    shots = [str(frames / f"{s}.png") for s in re.findall(r"^SHOT (\S+)", text, re.M)]
    sheets = QA / ("tour" if disc == "en" else "tour_jp") / name
    if sheets.exists():
        shutil.rmtree(sheets)
    sheets.mkdir(parents=True)
    p = subprocess.run(PY + ["tools/skill.py", "sheet.py", *shots, *c["sheet"], "--out", str(sheets / "sheet.png")],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if p.returncode:
        log.write_text(p.stdout + p.stderr, encoding="utf-8")
        return p.returncode
    if disc == "en":
        cover = QA / "cover" / name
        cover.mkdir(parents=True, exist_ok=True)
        shutil.copy(frames / "log.txt", cover / "log.txt")
        shutil.copy(STRINGS, cover / "strings.tsv")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("names", nargs="*", help="cases, or the start of their names")
    parser.add_argument("--en", action="store_true", help="the English build only")
    parser.add_argument("--jp", action="store_true", help="the original disc only")
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args()
    table = cases()
    names = [n for n in table if not args.names or any(n.startswith(a) for a in args.names)]
    if args.list or not names:
        print("\n".join(names) or "no such case")
        return 0 if names else 1
    strings()
    cards.write()
    build_id = hashlib.sha1(verify_build.BUILT.read_bytes()).hexdigest()
    scripts = b"".join((ROOT / s).read_bytes() for s in SCRIPTS if s.endswith(".lua"))

    def key(job):
        disc, name = job
        return hashlib.sha1(scripts + json.dumps(table[name], sort_keys=True).encode()
                            + (build_id if disc == "en" else "original").encode()).hexdigest()

    jobs = [("en", n) for n in names if not args.jp] + [("jp", n) for n in names if table[n]["jp"] and not args.en]
    done = run_pool(jobs, lambda job: run_case(job, table), key=key,
                    marker=lambda job: QA / "run" / job[0] / f"{job[1]}.done",
                    cost=lambda job: table[job[1]]["frames"])
    failed = {job: r for job, r in done.items() if r.startswith("FAIL")}
    for (disc, name), r in failed.items():
        log = (QA / "run" / disc / f"{name}.txt").read_text(encoding="utf-8", errors="replace")
        errors = [line for line in log.splitlines() if "rror" in line][:2]
        print(f"{disc} {name}: {r} {' '.join(errors)[:200]}")
    print(f"{len(done)} runs, {sum(r == 'skipped' for r in done.values())} unchanged, {len(failed)} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
