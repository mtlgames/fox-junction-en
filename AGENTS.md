# Fox Junction (PS1, SLPS-01355) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `SKILL.md` in the directory `python tools/skill.py` prints; `python tools/skill.py NAME.py ...` runs one of its scripts). Read it before ROM, text or QA work.

## Commands (run from repo root)
- Setup:    `git config core.hooksPath tools/hooks` (once per clone)
- Build:    `python -X utf8 tools/build.py`        -> build/foxjunction_en.bin + .cue (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (tests + lint, run in parallel; the pre-commit hook runs this)
- Phase 7:  `python -X utf8 tools/check_build.py` (builds, checks every changed byte and reads the text back off the disc)
- Smoke:    `python -X utf8 tools/skill.py emu.py build/foxjunction_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Warp:     `python -X utf8 tools/skill.py emu.py build/foxjunction_en.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='<name>'" --frames 900 --sheet` (scenes: `tools/debug/scenes.tsv`; never ask the user to play to a scene)
- States:   `python -X utf8 tools/skill.py scene_states.py regen tools/debug/scenes.tsv --rom build/foxjunction_en.cue --warp tools/debug/warp.lua --out work/states --jobs 4` (all scenes from cold boot, ~6 min)
- Viewer:   warp to `viewer_talk` or `viewer_status` with `--var "VIEW='1425.bin:0x6fb4,...'"` (any string in the game's box)
- Text:     `python -X utf8 tools/check_translation.py` (lint, graphics, story verdicts); edit lines with `tools/batches.py fix FILE.tsv --since none`; codex reviews with `tools/review.py batch|story FILE...`
- QA tour:  `python -X utf8 tools/tour.py [CASE..] [--en|--jp]` (background; changed cases only), then `python -X utf8 tools/check_qa.py` (phase 8 gate)
- Graphics: `python -X utf8 tools/gfx.py` (draws the English graphics into build/gfx/)
- Release:  `python -X utf8 tools/release.py --version X.Y` (patch + verify; never publish without the user)
- Clean:    `python -X utf8 tools/skill.py clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original disc: `rom/Fox Junction (Japan).bin` + `.cue` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Unpacked: `work/disc/tree/`, `work/disc/layout.xml` (dumpsxiso).
- Emulator: this repo's own PCSX-Redux QA fork in `tools/pcsx/` (version and URL in its `SOURCE.txt`; restore with `fetch_emu.py pcsx` and `psx-bios`). Also `tools/mkpsxiso/`, `tools/armips/`, `tools/xdelta3/`. All gitignored.
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/` (JSON). Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose.
- Independent reviews: review agent `codex` through the skill's `review_agent.py` / `vqa.py` (D8).
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- The machine is shared: `emu.py` queues for an emulator slot; leave `EMU_SLOTS` alone and stop only PIDs you started.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
