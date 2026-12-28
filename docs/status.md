# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract is next. Phase 3 passed on 2026-12-29.
- **Last build:** 2026-12-29 04:04:36 Sydney, `build/foxjunction_en.cue` + BIN, still Japanese. SHA-1 `4e708569278b74b71fb712f5e32456fa8150570f`. PCSX-Redux smoke passed. `python -X utf8 tools/build.py --identity` matched all 617,646,960 bytes from a fresh unpack and repack. `tools/check.py` runs this via pytest.
- **Done:** repo wired, emulator and disc tools, disc unpacked. Recon in `docs/re/` (disc.md, text.md, graphics.md): overlay load addresses, BIOS-font printers, text ranges and record sizes, pointer forms, the compressed TIM format (decoder `tools/ctim.py`), graphics-text survey, movies, free-space candidates.
- **Debug tool:** `tools/debug/warp.lua` + `scenes.tsv` (RE in `docs/re/flow.md`): title, every menu, memory-card screens (makes its own save), movies, karaoke, ending and credits, title cards, all 13 area types, status screen, string viewer (two boxes; add `BOXES` entries as text groups are measured). `work/states/` holds a state and shot per scene (1.2 GB, gitignored, rebuildable).
- **Next:** phase 4, extract the ranges in `docs/re/text.md` into `script/` JSON. Test full range coverage and byte-exact decode/encode round trips. See `docs/re/disc.md` for the build's temporary staging tree.
- **Note:** `tools/routes/boot.txt` ends on the intro scroll, not the main menu; it is only a smoke check. Use the `main_menu` scene to reach the menu.
- **Not checked:** keyboard input in the PCSX-Redux window (unattended run). Free space is not trap-tested. Kanji-only names outside the listed text ranges wait for the phase-5 marker build.
- **Open bugs:** none.
- **Waiting on the user:** nothing. Note, not blocking: the ending credits are burned into video (`TIM.PAK`), so English credits (D3) mean the patch carries re-encoded footage of that movie; phase 6-7 will prefer drawing over it at runtime if that works, and otherwise re-encode only the changed blocks.
