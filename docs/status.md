# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Putting the English into the build is next. Phase 6 passed on 2026-12-29, and again the same day after the fixes its review asked for.
- **Last build:** 2026-12-29 04:49:19 Sydney, `build/foxjunction_en.cue` + BIN, still the phase 5 marker text (SHA-1 `e32d1c0f64e32c3460c905ba03a76157f7879e3c`). No build with the English text exists yet, and none of the English has been seen in the game.
- **Done:** repo wired, emulator and disc tools, disc unpacked. Recon in `docs/re/` (index in its README): overlays, printers, text ranges, message tables, compressed TIM format with decoder and encoder (`tools/ctim.py`), graphics survey, movies, free-space candidates.
- **Debug tool:** `tools/debug/warp.lua` + `scenes.tsv` (RE in `docs/re/flow.md`): title, every menu, memory-card screens (makes its own save), movies, karaoke, ending and credits, title cards, all 13 area types, status screen, string viewer. `work/states/` holds a state and shot per scene (1.2 GB, gitignored, rebuildable).
- **Text:** every line in `script/*.json` has English; a talk or drum message has its English on its first row (`msg`). Movie subtitles are in `script/fmv.tsv` (103), the intro in `script/intro.tsv`, the credits in `script/credits.tsv` (45 cards). Names in `glossary.md`, voices in `docs/style-reference.md`. codex reviewed every batch and every chapter: no Critical or Important left, Minors in `docs/polish.md`.
- **Graphics:** `python -X utf8 tools/gfx.py` draws every row of the survey in English into `build/gfx/` (`docs/re/graphics.md` §Redraws). Looked at zoomed in, offline only.
- **Check for phase 6:** `python -X utf8 tools/check_translation.py` (text, batch reviews, graphics, story verdicts). An edited line fails it until both reviews have seen the new English: `tools/review.py todo sNN` then `batch work/review/sNN.txt`, and `batches.py chapters`, `qa_gate.py init`, `tools/review.py story <chapter>`, `qa_gate.py verdict`. A finding we reject needs a row in `docs/review_rulings.tsv`.
- **Next (phase 7):**
  1. Pilot first: no English has been in the game yet. Insert one small slice (a talk message, one `encode.OVERDRAWN` prompt, a drum with fewer rows than the Japanese, the blank message 1425_082e9), boot it and look at every box before inserting the rest.
  2. Production insertion in `tools/build.py`, apart from `--markers`: `tools/encode.py` turns an entry into the bytes the check measured. Re-lay the talk and drum rows with `encode.message` and rewrite their tables (`docs/re/text.md` §Message tables). Pools: talk 169 of 169 rows, drums 508 of 510. The talk pool is full and counts 1425_082e9 as one row instead of three: check that the game accepts it. Three rows no table shows (07a67, 07aa9, 07aca) are the reserve.
  3. The compass table 1429_010b0 has no English in `script/`; `tools/markers.py` has the mapping to N, E, S, W.
  4. Put the `build/gfx/*.ctim` blocks back at their offsets.
  5. Movie subtitles, and the credits text layers over the clean wall (frame 1702) with the strip transitions rebuilt. Try drawing at run time first; otherwise re-encode only the changed frames.
  6. Check name entry and save/load with the final text. Typed names currently take five keys, with one key per cell.
- **Note:** `tools/routes/boot.txt` ends on the intro scroll, not the main menu; it is only a smoke check. Use the `main_menu` scene to reach the menu.
- **Not checked:** keyboard input in the PCSX-Redux window (unattended run), unused RAM candidates, text beyond the survey. The sound-test label widths were not traced in the code. The Japanese of the movies comes from speech recognition corrected by hand, not from a published script. Retest live battle composition, scrolling, transfer, save menus and assembly in phase 8, and the rows of 1429_0078c, 1429_62794 and 1429_627cc.
- **Open bugs:** none.
- **Waiting on the user** (nothing here stops the work):
  - Twenty staff names in the credits have no published reading; the most usual one was used (list in `docs/polish.md`). The rest follow the game's MobyGames listing. A staff list with readings would settle them.
  - The lyrics of the credits song are not subtitled (D11). Say so if you want them.
  - The credits are burned into video, so English credits (D3) may mean the patch carries re-encoded footage of that movie.
