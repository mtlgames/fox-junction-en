# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- emulator-qa.md: when patching data during a PS1 overlay load, wait for the actual data word. An earlier code word matched before the later sectors loaded and the next CD read replaced the test glyphs.

- pipeline.md: prefix the header in **both** TSVs with `#`. Otherwise boxes.py treats the header as a group called group.
- platform-ps1.md: libkanji may call Krom2RawAdd only for a range base and add its own offset. Hook the public lookup too or the menu never passes a Latin pair to the BIOS stub.

- emulator-qa.md: a PS1 warp can patch code from Lua through `getMemPtr` before it first runs (no `--debugger`); rewriting code that already ran needs `PCSX.invalidateCache()`.
- emulator-qa.md: `emu.py` rejects `--var KEYS=...` (driver global); name route variables something else.

- emulator-qa.md: a PCSX-Redux savestate is uncompressed protobuf; VRAM (1 MB) is field 3 of field 5, so `tools/vram_png.py` renders it without any emulator support.
- platform-ps1.md: a dumpsxiso STR file that is not a multiple of 2336 may be a dummy of zeros (here `ENDING.STR`); `tools/str_frames.py` reads sectors from the raw .bin instead, and one file can hold several movies of different sizes (parse the 0x0160 sector headers).
- graphics.md: a `10 00 00 00` TIM header does not mean raw pixels; if a TIM sweep finds almost nothing, log the upload routine's source pointer (`tools/debug/ctimlog.lua`) before assuming a custom archive.
- pipeline.md §Extract: a NUL scan joined 16 blank cells to a separately addressed prompt and took colour bytes as an ASCII prefix on another message. Verify both ends against pointer words and MIPS references.
