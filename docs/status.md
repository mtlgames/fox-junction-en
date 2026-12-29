# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9, done. v1.0 published on 2026-12-29 (D14): https://github.com/mtlgames/fox-junction-en/releases/tag/v1.0
  (tag on `1470952`; the public download was checked against the SHA-1 below). All phases 0-9 pass.
- **Disk cleaned after the release** (`clean.py`): `build/`, most of `work/` and `tools/pcsx`, `tools/armips`,
  `tools/xdelta3` are gone. Before the next change, restore the tools with `fetch_emu.py` (`pcsx`, `armips`,
  `xdelta3`; `tools/bios` was kept), unpack the disc to `work/disc/` again and run `tools/marker.py`, or the pre-commit check fails. For just
  the patched disc, apply `release/FoxJunction_EN_v1.0.xdelta` to the dump in `rom/`.
- **Build:** `python -X utf8 tools/build.py` makes the English disc in `build/` (`tools/insert.py`: text, talk/drum
  tables, name grid, redrawn graphics, `tools/asm/name.asm` for 10-letter name entry, `tools/asm/battle.asm`,
  `tools/movie.py` + `tools/asm/movie.asm` for movie subtitles and English credits drawn at run time). RE notes:
  `docs/re/movie.md`. SHA-1 of the verified v1.0 build: `2c39ac65d6828f149a31e68cfbbd681ec0216a87` (CRC32 `1D0E59E3`).
- **Check for phase 7:** `python -X utf8 tools/check_build.py` (`tools/check.py`, polish list, boot smoke).
  `check.py` (the pre-commit hook, ~43 s) includes `tools/verify_build.py`: build, write log against the original,
  every text and picture read back, box gate on the built rows, leftover-Japanese scan (`script/jp_known.tsv`).
  The box gate wants the phase-5 shots in `work/qa/marker/` (in a fresh clone: `tools/marker.py`).
  Each build needs ~1.2 GB free and two run at once. No emulator may hold the disc image while it builds.
- **Check for phase 8:** `python -X utf8 tools/check_qa.py` (string coverage, sheet verdicts, smoke, centring). It reads
  the tour's output in `work/qa/`, which is not in git: in a fresh clone run `tools/tour.py` and the review first.
- **Check for phase 9:** `python -X utf8 tools/release.py --version 1.0 --force` (build, tests, smoke, `jp_left`,
  `qa_gate` on both tour and story manifests, 4 page screenshots in `docs/screenshots/`, `textcover`, `boxes`,
  `docs/polish.md` + `docs/bugs.md`, `README.md` + `docs/release/README.txt`, `debug_off`, xdelta3 patch, re-apply
  compare, `patchaudit.py`, release zip).
- **After any change to the text, code or graphics:** build, `python -X utf8 tools/tour.py` (background; every English
  case runs again on a new build), then `qa_gate.py init`, `todo`, `vqa.py codex` and `check_qa.py`. Sheets whose
  pixels did not change keep their verdict, so a review round is short. How the tour works: `docs/re/flow.md` §QA tour.
- **Phase 8 result:** 594 of 617 strings seen in game, the other 23 waived with reasons (`docs/text_unshown.tsv`); 177
  sheets reviewed by codex (two passes each, the original beside them where there is one), none open.
  Found and fixed: signboards missed by the survey or drawn in the wrong palette (KAIJU, the shooting gallery), the
  run-down message cut after its first row, drum control codes, compass order (NE, not EN), one word alone on a last
  line (`messages.wrap`), cure messages and the ranking heading off centre.
- **Phase 9 result:**
  - **Agent playtest** (`docs/playtester-brief.md`, `docs/bugs.md`): four sessions (205 turns total) played cold boot
    through Title, Intro Scroll, Main Menu, Options, Name Entry (`Alex`), Opening Movie M1 subtitles, Stage 1
    (`pt_opening`, 55 steps), Stage 2 (`pt_stage2`, 50 steps), Trial Mode, Rankings, Trial Stage, Game Over, Extras
    Movies 2 & 3 + Karaoke (`pt_trial`, 53 steps), and Memory Card Rename (`Swiftwheel`), Copy, Delete, Story Continue,
    and in-stage `DISCONTINUE` save round-trip (`pt_card`, 47 steps).
  - **Playtest fixes:** changed `1425_08960` (`作らない`) from `"Don't"` to `"No"` on the save-file creation prompt and
    added a clean page boundary `[n]` in `1425_0813c` (Trial Mode intro) within the same 6-row budget. Re-verified in
    game, re-toured (`122/122` cases, `0 scenes to re-tour`), re-reviewed by codex (batch, story, two-pass visual QA),
    and ticked both in `docs/bugs.md`.
  - **Release artifacts (local, gitignored):**
    - `release/FoxJunction_EN_v1.0.xdelta` (209,089 bytes, SHA-1 `3652c8156cf7af5c5328f39e81c37a5dd85d0c9e`, re-applied
      byte-identical to `build/foxjunction_en.bin`, `patchaudit.py` clean: 0.2 MB carried, 0 original data)
    - `release/FoxJunction_EN_v1.0.zip` (SHA-1 `7b2647d2ac87735a261d4c34afcfa474a0b7d1f0`: patch + `README.txt`)
  - **Page screenshots:** `docs/screenshots/01-title.png`, `02-dialogue.png`, `03-play.png`, `04-menu.png` committed.
- **Stress cases:** ten W as the name, typed, saved, read back and shown on the rename, copy and delete screens
  (`stress_name`) and in both rankings (`stress_ranking`).
- **Next:** player bug reports (`gh issue list --label bug`); nothing else is planned.
- **Optional wording** (review Minors, not done): 1425_074dc "Cage! You gotta find them both!", 1425_07f8f / 080fa.
- **Note:** `tools/routes/boot.txt` ends on the intro scroll, not the main menu; it is only a smoke check. Use the
  `main_menu` scene to reach the menu. The `card_5e...` cases put every memory-card message into one prompt, so the
  arrow overlaps "Yes" there, in the original too.
- **Not checked:** real hardware (the movie drawing costs CPU during fades and strip wipes), keyboard input in the
  PCSX-Redux window (unattended run), old saves with Japanese names, and what the trap behind "You triggered a timer!"
  (1429_6261c) does; the message itself was seen. No stage was played all the way to its tower/boss clear end-to-end
  without warps. The sound-test labels cannot be reached in the game (`docs/re/graphics.md`), nor was the debug label
  "atack" (1430_00154) ever seen. The Japanese of the movies comes from speech recognition corrected by hand, not from
  a published script.
- **Open bugs:** none.
- **Waiting on the user** (nothing here stops the work):
  - Twenty staff names in the credits have no published reading; the most usual one was used (list in
    `docs/polish.md`). The rest follow the game's MobyGames listing. A staff list with readings would settle them.
  - The lyrics of the credits song are not subtitled (D11). Say so if you want them.
