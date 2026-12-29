# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release is next. Phase 8 passed on 2026-12-29.
- **Build:** `python -X utf8 tools/build.py` makes the English disc in `build/` (`tools/insert.py`: text, talk/drum
  tables, name grid, redrawn graphics, `tools/asm/name.asm` for 10-letter name entry, `tools/asm/battle.asm`,
  `tools/movie.py` + `tools/asm/movie.asm` for movie subtitles and English credits drawn at run time). RE notes:
  `docs/re/movie.md`. SHA-1 of the build QA passed on: `4c211288a41dd22aee1be4bcb286c0cecb831489`.
- **Check for phase 7:** `python -X utf8 tools/check_build.py` (`tools/check.py`, polish list, boot smoke).
  `check.py` (the pre-commit hook, ~50 s) includes `tools/verify_build.py`: build, write log against the original,
  every text and picture read back, box gate on the built rows, leftover-Japanese scan (`script/jp_known.tsv`).
  The box gate wants the phase-5 shots in `work/qa/marker/` (in a fresh clone: `tools/marker.py`).
  Each build needs ~1.2 GB free and two run at once; C: was down to 0.5 GB once and the identity test failed.
  No emulator may hold the disc image while it builds.
- **Check for phase 8:** `python -X utf8 tools/check_qa.py` (string coverage, sheet verdicts, smoke, centring). It reads
  the tour's output in `work/qa/`, which is not in git: in a fresh clone run `tools/tour.py` and the review first.
- **After any change to the text, code or graphics:** build, `python -X utf8 tools/tour.py` (background; every English
  case runs again on a new build), then `qa_gate.py init`, `todo`, `vqa.py codex` and `check_qa.py`. Sheets whose
  pixels did not change keep their verdict, so a review round is short. How the tour works: `docs/re/flow.md` §QA tour.
- **Phase 8 result:** 594 of 617 strings seen in game, the other 23 waived with reasons (`docs/text_unshown.tsv`); 177
  sheets reviewed by codex (two passes each, the original beside them where there is one), none open.
  Found and fixed: signboards missed by the survey or drawn in the wrong palette (KAIJU, the shooting gallery), the
  run-down message cut after its first row, drum control codes, compass order (NE, not EN), one word alone on a last
  line (`messages.wrap`), cure messages and the ranking heading off centre.
- **Stress cases:** ten W as the name, typed, saved, read back and shown on the rename, copy and delete screens
  (`stress_name`) and in both rankings (`stress_ranking`).
- **Next (phase 9):** set up `tools/release.py`, README with the base disc's hashes, 4 page screenshots, agent playtest
  of every chapter on the release candidate. Never `gh release create`; the run ends at a built and verified zip.
- **Optional wording** (review Minors, not done): 1425_074dc "Cage! You gotta find them both!", 1425_07f8f / 080fa.
- **Note:** `tools/routes/boot.txt` ends on the intro scroll, not the main menu; it is only a smoke check. Use the
  `main_menu` scene to reach the menu. The `card_5e...` cases put every memory-card message into one prompt, so the
  arrow overlaps "Yes" there, in the original too.
- **Not checked:** real hardware (the movie drawing costs CPU during fades and strip wipes), keyboard input in the
  PCSX-Redux window (unattended run), old saves with Japanese names, and what the trap behind "You triggered a timer!"
  (1429_6261c) does; the message itself was seen. The tour warps to scenes: no stage has been played from start to end.
  The sound-test labels cannot be reached in the game (`docs/re/graphics.md`), nor was the debug label "atack"
  (1430_00154) ever seen. The Japanese of the movies comes from speech recognition corrected by hand, not from a
  published script.
- **Open bugs:** none.
- **Waiting on the user** (nothing here stops the work):
  - Twenty staff names in the credits have no published reading; the most usual one was used (list in
    `docs/polish.md`). The rest follow the game's MobyGames listing. A staff list with readings would settle them.
  - The lyrics of the credits song are not subtitled (D11). Say so if you want them.
