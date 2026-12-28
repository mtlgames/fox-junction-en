# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Putting the English into the build is next. Phase 6 passed on 2026-12-29.
- **Last build:** 2026-12-29 04:49:19 Sydney, `build/foxjunction_en.cue` + BIN, still the phase 5 marker text (SHA-1 `e32d1c0f64e32c3460c905ba03a76157f7879e3c`). No build with the English text exists yet, and none of the English has been seen in the game.
- **Done:** repo wired, emulator and disc tools, disc unpacked. Recon in `docs/re/` (index in its README): overlays, printers, text ranges, message tables, compressed TIM format with decoder and encoder (`tools/ctim.py`), graphics survey, movies, free-space candidates.
- **Debug tool:** `tools/debug/warp.lua` + `scenes.tsv` (RE in `docs/re/flow.md`): title, every menu, memory-card screens (makes its own save), movies, karaoke, ending and credits, title cards, all 13 area types, status screen, string viewer. `work/states/` holds a state and shot per scene (1.2 GB, gitignored, rebuildable).
- **Text:** every line in `script/*.json` has English; a talk or drum message has its English on its first row (`msg`). Movie subtitles are in `script/fmv.tsv` (103), the intro in `script/intro.tsv`, the credits in `script/credits.tsv` (45 cards). Names in `glossary.md`, voices in `docs/style-reference.md`. codex reviewed every batch and every chapter: no Critical or Important left, Minors in `docs/polish.md`.
- **Graphics:** `python -X utf8 tools/gfx.py` draws every row of the survey in English into `build/gfx/` (`docs/re/graphics.md` §Redraws). Looked at zoomed in, offline only.
- **Check for phase 6:** `python -X utf8 tools/check_translation.py` (text, graphics, story verdicts). An edited line makes its chapter fail until it is reviewed again: `batches.py chapters`, `qa_gate.py init`, `tools/review.py story <chapter>`, `qa_gate.py verdict`.
- **Next (phase 7):**
  1. Production insertion in `tools/build.py`, apart from `--markers`: `tools/encode.py` turns an entry into the bytes the check measured. Re-lay the talk and drum rows and rewrite their tables; keep the row count of the prompts in `encode.OVERDRAWN` (`docs/re/text.md` §Message tables). Pools: talk 160 of 169 rows, drums 506 of 510.
  2. The compass table 1429_010b0 has no English in `script/`; `tools/markers.py` has the mapping to N, E, S, W.
  3. Put the `build/gfx/*.ctim` blocks back at their offsets.
  4. Movie subtitles, and the credits text layers over the clean wall (frame 1702) with the strip transitions rebuilt. Try drawing at run time first; otherwise re-encode only the changed frames.
  5. Check name entry and save/load with the final text. Typed names currently take five keys, with one key per cell.
- **Note:** `tools/routes/boot.txt` ends on the intro scroll, not the main menu; it is only a smoke check. Use the `main_menu` scene to reach the menu.
- **Not checked:** keyboard input in the PCSX-Redux window (unattended run), unused RAM candidates, text beyond the survey. The sound-test label widths were not traced in the code. The Japanese of the movies comes from speech recognition corrected by hand, not from a published script. Retest live battle composition, scrolling, transfer, save menus and assembly in phase 8, and the rows of 1429_0078c, 1429_62794 and 1429_627cc.
- **Open bugs:** none.
- **Waiting on the user** (nothing here stops the work):
  - Most staff names in the credits have no published reading; the most usual one was used (list in `docs/polish.md`). A staff list with readings would settle them.
  - The lyrics of the credits song are not subtitled (D11). Say so if you want them.
  - The credits are burned into video, so English credits (D3) may mean the patch carries re-encoded footage of that movie.
