# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build are next. Phase 4 passed on 2026-12-29.
- **Last build:** 2026-12-29 04:04:36 Sydney, `build/foxjunction_en.cue` + BIN, still Japanese. SHA-1 `4e708569278b74b71fb712f5e32456fa8150570f`. PCSX-Redux smoke passed. `python -X utf8 tools/build.py --identity` matched all 617,646,960 bytes from a fresh unpack and repack. `tools/check.py` runs this via pytest.
- **Done:** repo wired, emulator and disc tools, disc unpacked. Recon in `docs/re/` (disc.md, text.md, graphics.md): overlay load addresses, BIOS-font printers, text ranges and record sizes, pointer forms, the compressed TIM format (decoder `tools/ctim.py`), graphics-text survey, movies, free-space candidates.
- **Debug tool:** `tools/debug/warp.lua` + `scenes.tsv` (RE in `docs/re/flow.md`): title, every menu, memory-card screens (makes its own save), movies, karaoke, ending and credits, title cards, all 13 area types, status screen, string viewer (two boxes; add `BOXES` entries as text groups are measured). `work/states/` holds a state and shot per scene (1.2 GB, gitignored, rebuildable).
- **Extracted:** 1,197 records in 13 JSON banks under `script/`. The six tests in `tests/test_extract.py` pass against the original BIN, including exact round trips for 30,771 payload bytes, range coverage and 168 pointer words. See `docs/re/text.md` for field types, gaps, fixed layouts and `tools/text_refs.py`.
- **Next:** phase 5, choose the Latin font and width strategy, build and cold-boot markers, measure every box with shots and pass `boxes.py`. Keep `max` as the original byte count. Inspect lookup fields separately, especially the name grid, card title, compass pairs and transfer prompt at 1429:0x61DA0. The build still needs the insertion step in its temporary staging tree (`docs/re/disc.md`).
- **Note:** `tools/routes/boot.txt` ends on the intro scroll, not the main menu; it is only a smoke check. Use the `main_menu` scene to reach the menu.
- **Not checked:** keyboard input in the PCSX-Redux window (unattended run). Free space is not trap-tested. Kanji-only names outside the listed ranges and code-built text can evade the archive scan. Check for remaining Japanese in the marker build.
- **Open bugs:** none.
- **Waiting on the user:** nothing. Note, not blocking: the ending credits are burned into video (`TIM.PAK`), so English credits (D3) mean the patch carries re-encoded footage of that movie; phase 6-7 will prefer drawing over it at runtime if that works, and otherwise re-encode only the changed blocks.
