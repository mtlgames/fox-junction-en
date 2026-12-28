# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator is next. Phase 7 passed on 2026-12-29.
- **Build:** `python -X utf8 tools/build.py` makes the English disc in `build/` (`tools/insert.py`: text, talk/drum
  tables, name grid, redrawn graphics, `tools/asm/name.asm` for 10-letter name entry, `tools/movie.py` +
  `tools/asm/movie.asm` for movie subtitles and English credits drawn at run time). RE notes: `docs/re/movie.md`.
- **Check for phase 7:** `python -X utf8 tools/check_build.py` (tests, lint, build, only intended bytes changed,
  every line read back off the disc, polish list, boot smoke).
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
  4. The blank talk message 1425_082e9 is now one row instead of three: find where the game shows it.
  5. `1430_00154` "atack" debug label: look for it. 1429_6261c "You triggered a timer!": look at the trap.
- **Note:** `tools/routes/boot.txt` ends on the intro scroll, not the main menu; it is only a smoke check. Use the
  `main_menu` scene to reach the menu. On the English build the card scenes press one extra page (`warp.lua`).
- **Not checked:** real hardware (the movie drawing costs CPU during fades and strip wipes), keyboard input in the
  PCSX-Redux window (unattended run), sound-test label widths in code. The Japanese of the movies comes from speech
  recognition corrected by hand, not from a published script. Old saves with Japanese names.
- **Open bugs:** none.
- **Waiting on the user** (nothing here stops the work):
  - Twenty staff names in the credits have no published reading; the most usual one was used (list in
    `docs/polish.md`). The rest follow the game's MobyGames listing. A staff list with readings would settle them.
  - The lyrics of the credits song are not subtitled (D11). Say so if you want them.
