# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool: next to start (phase 1 passed 2026-12-29, `tools/check_recon.py`). Last build: none yet.
- **Done:** repo wired, emulator and disc tools, disc unpacked. Recon in `docs/re/` (disc.md, text.md, graphics.md): overlay load addresses, BIOS-font printers, text ranges and record sizes, pointer forms, the compressed TIM format (decoder `tools/ctim.py`), graphics-text survey, movies, free-space candidates.
- **Next:** phase 2, a debug tool that reaches any stage, menu and the ending from a cold boot. Starting points: cold boot to stage 1 is `tools/routes/boot.txt`'s idea plus the steps below; stage code is DATAFILE entry 1430 at 0x801BA4A8 and 1429 at 0x80141418; find the stage number and story flags in RAM (dump with `tools/debug/dumps.lua`). A sound test (entry 1408) and movie list (entry 1431) exist: warp to them too.
  - Reaching stage 1: title appears about frame 2400 after `1200 -, start, 114 -, start` (logos and intro skipped); start on the title, circle for story mode, start then circle on the name grid to accept a name, start to skip the movie, mash circle.
- **Open tooling note:** `tools/routes/boot.txt` says it ends on the main menu; on this run its last frame was still the intro scroll. It is only used as a smoke check; fix the route in phase 2.
- **Not checked:** keyboard input in the PCSX-Redux window (unattended run). Free space is not trap-tested. Kanji-only names outside the listed text ranges wait for the phase-5 marker build.
- **Open bugs:** none.
- **Waiting on the user:** nothing. Note, not blocking: the ending credits are burned into video (`TIM.PAK`), so English credits (D3) mean the patch carries re-encoded footage of that movie; phase 6-7 will prefer drawing over it at runtime if that works, and otherwise re-encode only the changed blocks.
