# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator is next. Phase 7 passed on 2026-12-29; both reviews' findings are fixed.
- **Build:** `python -X utf8 tools/build.py` makes the English disc in `build/` (`tools/insert.py`: text, talk/drum
  tables, name grid, redrawn graphics, `tools/asm/name.asm` for 10-letter name entry, `tools/movie.py` +
  `tools/asm/movie.asm` for movie subtitles and English credits drawn at run time). RE notes: `docs/re/movie.md`.
- **Check for phase 7:** `python -X utf8 tools/check_build.py` (`tools/check.py`, polish list, boot smoke).
  `check.py` (the pre-commit hook, ~50 s) includes `tools/verify_build.py`: build, write log against the original,
  every text and picture read back, box gate on the built rows, leftover-Japanese scan (`script/jp_known.tsv`).
  The box gate wants the phase-5 shots in `work/qa/marker/` (in a fresh clone: `tools/marker.py`).
  Each build needs ~1.2 GB free and two run at once; C: was down to 0.5 GB once and the identity test failed.
- **Phase 7 review** (`.harness/reviews/fox-junction-en-phase7.md`): all five Important and the Minor fixed. Also
  found and fixed while testing: the copy and delete questions and the file screens' play-time row were missing
  (blank buffer rows dropped, `docs/re/text.md`). Seen in game now: file screens, copy and delete confirmations,
  the overwrite prompt (`work/qa/card_delete`, `work/qa/save_over`).
- **Second phase 7 review** (`.harness/reviews/fox-junction-en-phase7-r2.md`): fixed. TIM.PAK may change only in
  the wall copies' size, header copy and picture bytes; lint and the disc check count rows as the printers do
  (`messages.screen`); the build checks each hook site's original bytes and interior jumps (`tools/sites.py`, add new
  hooks there). No English line needed a change. Name typing and backspace re-run in game on this build.
- **Seen in game** (`work/states_en/`, `work/qa/en/`, both rebuildable): all 53 scenes boot on the English disc; menus,
  talk box pages, memory-card screens and prompts, rankings, title, intro scroll, the three title cards, name entry
  (typing and backspace), the first 90 seconds of the opening movie's subtitles, the credits roll up to the special
  thanks.
- **Next (phase 8):**
  1. `work/qa/manifest.tsv` and contact sheets for read-only visual-QA verdicts (review agent codex, D8).
  2. Not yet seen in game: drum and battle messages, item descriptions, assembly, transfer prompts and compass,
     destination screen, options in a stage, talk messages other than the first few (use the viewer scenes, which read
     the ORIGINAL files: pass English bytes with `VIEW_HEX`), movie 2 and 3 subtitles, the last credit cards, game
     over, karaoke / sound player labels (`build/gfx/sound_test.png`), the signboards (entry 627).
  3. Rename a save: backspace and retype (the position is recounted from the old name, never yet exercised).
     Save and load with a 10-letter name.
  4. Rename: the confirmation after typing the new name is not yet seen.
  5. `1430_00154` "atack" debug label: look for it. 1429_6261c "You triggered a timer!": look at the trap.
  6. Optional wording (review Minors): 1425_074dc "Cage! You gotta find them both!", 1425_07f8f / 080fa.
- **Note:** `tools/routes/boot.txt` ends on the intro scroll, not the main menu; it is only a smoke check. Use the
  `main_menu` scene to reach the menu.
- **Not checked:** real hardware (the movie drawing costs CPU during fades and strip wipes), keyboard input in the
  PCSX-Redux window (unattended run), sound-test label widths in code. The Japanese of the movies comes from speech
  recognition corrected by hand, not from a published script. Old saves with Japanese names.
- **Open bugs:** none.
- **Waiting on the user** (nothing here stops the work):
  - Twenty staff names in the credits have no published reading; the most usual one was used (list in
    `docs/polish.md`). The rest follow the game's MobyGames listing. A staff list with readings would settle them.
  - The lyrics of the credits song are not subtitled (D11). Say so if you want them.
