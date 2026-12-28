# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build: next to start (phase 2 passed 2026-12-29: `tools/debug/`, 53/53 scenes from cold boot). Last build: none yet.
- **Done:** repo wired, emulator and disc tools, disc unpacked. Recon in `docs/re/` (disc.md, text.md, graphics.md): overlay load addresses, BIOS-font printers, text ranges and record sizes, pointer forms, the compressed TIM format (decoder `tools/ctim.py`), graphics-text survey, movies, free-space candidates.
- **Debug tool:** `tools/debug/warp.lua` + `scenes.tsv` (RE in `docs/re/flow.md`): title, every menu, memory-card screens (makes its own save), movies, karaoke, ending and credits, title cards, all 13 area types, status screen, string viewer (two boxes; add `BOXES` entries as text groups are measured). `work/states/` holds a state and shot per scene (1.2 GB, gitignored, rebuildable).
- **Next:** phase 3, identity build: `tools/build.py` that rebuilds the disc from `work/disc/` with mkpsxiso, byte-identical to the original, as a test run by `tools/check.py`. `ENDING.STR` and the XA/STR files need their sector modes preserved (`work/disc/layout.xml`).
- **Note:** `tools/routes/boot.txt` ends on the intro scroll, not the main menu; it is only a smoke check. Use the `main_menu` scene to reach the menu.
- **Not checked:** keyboard input in the PCSX-Redux window (unattended run). Free space is not trap-tested. Kanji-only names outside the listed text ranges wait for the phase-5 marker build.
- **Open bugs:** none.
- **Waiting on the user:** nothing. Note, not blocking: the ending credits are burned into video (`TIM.PAK`), so English credits (D3) mean the patch carries re-encoded footage of that movie; phase 6-7 will prefer drawing over it at runtime if that works, and otherwise re-encode only the changed blocks.
