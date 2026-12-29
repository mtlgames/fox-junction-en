# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- graphics.md: this game's TIM decompressor reads stale memory, not zeros, before the image start; an encoder that copies from there looks right offline and shows noise in game.
- platform-ps1.md: a PS1 STR player needs only a slice-upload hook (before LoadImage) plus the sector-header frame number for run-time subtitles; hand-written MIPS and a glyph set fit in the oversized bitstream buffers. Burned-in cards over a still background: copy an empty frame's bitstream into a black frame and capture it at run time, nothing re-encoded.
- emulator-qa.md: a longer English line can add a dialogue page and desync a warp's timed presses; detect the English build in the warp script.
- emulator-qa.md: when patching data during a PS1 overlay load, wait for the actual data word. An earlier code word matched before the later sectors loaded and the next CD read replaced the test glyphs.

- pipeline.md: prefix the header in **both** TSVs with `#`. Otherwise boxes.py treats the header as a group called group.
- platform-ps1.md: libkanji may call Krom2RawAdd only for a range base and add its own offset. Hook the public lookup too or the menu never passes a Latin pair to the BIOS stub.

- emulator-qa.md: a PS1 warp can patch code from Lua through `getMemPtr` before it first runs (no `--debugger`); rewriting code that already ran needs `PCSX.invalidateCache()`.
- emulator-qa.md: `emu.py` rejects `--var KEYS=...` (driver global); name route variables something else.

- emulator-qa.md: a PCSX-Redux savestate is uncompressed protobuf; VRAM (1 MB) is field 3 of field 5, so `tools/vram_png.py` renders it without any emulator support.
- platform-ps1.md: a dumpsxiso STR file that is not a multiple of 2336 may be a dummy of zeros (here `ENDING.STR`); `tools/str_frames.py` reads sectors from the raw .bin instead, and one file can hold several movies of different sizes (parse the 0x0160 sector headers).
- graphics.md: a `10 00 00 00` TIM header does not mean raw pixels; if a TIM sweep finds almost nothing, log the upload routine's source pointer (`tools/debug/ctimlog.lua`) before assuming a custom archive.
- pipeline.md §Extract: a NUL scan joined 16 blank cells to a separately addressed prompt and took colour bytes as an ASCII prefix on another message. Verify both ends against pointer words and MIPS references.
- translation.md §Voiced FMV: whisper merges several spoken lines into one long segment and drops quiet ones; transcribing short clips again gave usable timings. faster-whisper needed `av<17`.
- graphics.md: in a column-chained compressed TIM the cheapest code per cell is an exact shortest-path problem per column, so an optimal encoder is short and never came out larger than the original.
- translation.md: `batches.py` merge must not touch the status of blank rows inside a message, and lint must not take a message for padding because its first row is blank (one line went untranslated that way; the story reviewer found it).
- translation.md: story reviewers keep reporting fixed-width printf rows as run-on text. Name those ids in the story brief.
- SKILL.md §Ground rules: the Edit tool also drops the tab that ends an edit string, so a TSV row loses its empty last column.
- translation.md §Review: lines fixed after a batch review were never read for accuracy again (118 of 909 here); compare the reviewed English (`pairs` .hashes) with the shipped English, as `tools/review.py check` does.
- translation.md: a message the game draws over keeps its blank rows, so count the rows the build will insert, not the rows the English wraps to.
- pipeline.md §Extract: blank rows at the end of a message can be run-time buffers (here the file-screen and delete/copy questions). Dropping them passed every text check and hid those prompts; only playing the screen next to the original showed it.
- graphics.md §Survey: render every palette of a picture, not just the first. A poster in Japanese was unreadable in palette 0 and passed the survey, and a sign redrawn in palette 0 came out in wrong colours in the game.
- graphics.md §Survey: walk through the areas whose textures hold signs; the walk found the poster that contact sheets had missed.
- emulator-qa.md §Hooks: PCSX-Redux with -debugger kills a Lua coroutine that yields from a JIT-compiled loop ("cannot resume dead coroutine"); `jit.off()` at the top of the script fixes it.
- emulator-qa.md §Hooks: a code hook in an overlay is lost when the overlay is loaded again; put it back whenever its site holds the original instruction.
- emulator-qa.md §Text coverage: print calls carry their own row count; a string that wraps in English can lose its second row in one caller and not in another, so show a message from every place that prints it.
- SKILL.md §Ground rules: stopping a tour script leaves its emu.py children running with the disc image open; stop the whole process tree by PID before building.
- pipeline.md §Checks: a yes/no test must simulate the printer's cell wrap; joining wrapped lines and `rstrip()` silently dropped an explicit blank row.
- emulator-qa.md §Visual QA: reviewers pass a sheet whose shot missed its screen (a menu instead of the delete prompt); list named shots that are blank or equal to another shot of their case, and look at the last shots of long routes yourself.
- emulator-qa.md §Visual QA: codex reports 320x240 frames at 1:1 as "unreadable at sheet scale"; make sheets of full screens with --zoom 2 --cols 2 --max 2 from the start.
- pipeline.md §Release: xdelta3 rounds `-B <617 MB>` up to a 1 GiB source window/blksize, which silently exits 1 (OOM) on 16 GB shared hosts; for in-place disc rebuilds (no moved files), capping `-B` at 64 MiB (`-W 16 MiB -I 0`) finishes in ~8 s, produces a 0.2 MB clean patch, and applies with stock xdelta3/Delta Patcher without `-B`.
