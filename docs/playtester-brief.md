# Playtester brief - Fox Junction (PS1, SLPS-01355)

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test), a session dir of your own, and a goal ("play until the first battle ends"). Optional:
  `--sav` (a stage save; preferred, it survives rebuilds) or `--state` to start near the scene. A savestate from an
  older build can show stale or garbled text: when the first screens of a `--state` start look wrong, say so
  instead of filing them.
- Turn budget (default 60 calls). Stop at the goal or the budget, whichever comes first.
- Genre notes from this file's last section, and `glossary.md` for names.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 tools/skill.py play.py SESSION --rom build/foxjunction_en.cue --bios tools/bios/scph5500.bin --wait 900
python -X utf8 tools/skill.py play.py SESSION circle                                # press Circle, wait 60 frames
python -X utf8 tools/skill.py play.py SESSION "up*45"                               # hold Up 45 frames (walk)
python -X utf8 tools/skill.py play.py SESSION circle circle --gap 120 --every 60    # dialogue/cutscene sheets
python -X utf8 tools/skill.py play.py SESSION --back 2                              # undo 2 steps (wrong choice, stuck)
```
Each call prints one PNG path. Read that PNG, then decide the next press. Never read a PNG in the same batch of tool
calls as the command that makes it. PS1 buttons: `cross circle square triangle l1 r1 l2 r2 start select up down left right`.
- One to four presses per call. Batch presses only on a screen you understand; on a new screen, press once and look.
- Typed text / fades / loads: if a box is still filling or loading, call again with `--wait 120`.
- Long movies/cutscenes: use `--wait 600 --every 60` (or similar) so subtitles appear on contact sheets and you can read them without accidentally skipping the movie with `start`.
- `--back` then a replay reuses the step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try `cross`, `start`, `select`, then `--back` and take another path. Note it in the report if a real player would get stuck too.

## Watch for (each shot)
- Japanese left on screen; garbage or missing glyphs; text clipped by or spilling out of its box; a line cut
  mid-word, a page ending mid-sentence, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from `glossary.md`, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Genre notes (Fox Junction)
- **Controls (PS1 Japanese layout):**
  - `circle`: Confirm / interact / talk / pick up / advance text
  - `cross`: Cancel / back / close menu
  - `start`: Skip intro / skip movie; **in a stage, opens the Gear Drive Status Screen** (wait ~180 frames for it to load; use `left`/`right` to switch between Map-Status, Item, Palmata, Drum, and Option tabs; `start` or `cross` closes it)
  - `select`: Toggle HUD/map or camera view in a stage
  - `up` / `down` / `left` / `right`: Move cursor in menus; move/turn Cage in 3D stage areas
  - `l1` / `r1`: Rotate camera in a stage (Time vs Level ranking uses `left`/`right`)
- **Name entry:** Up to 10 English letters. Move cursor on grid, `circle` adds a letter, `cross` deletes, `start` (or moving to END/Confirm) confirms.
- **Stage gameplay:** You explore connected square areas (10x10 in Stage 1, 30x30 in Stage 2) looking for towers, Melody Fragments, items, parts, and message drums. Walking into Evil Mata starts a Palmata battle; walking through glowing exits changes areas. Open `select` to inspect every tab of the status screen (items, Palmata assembly, drums, options).
- **Known non-bugs / intentional choices (`docs/decisions.md`):**
  - Credits song lyrics and karaoke scene have no subtitles (D11).
  - Honorifics (`-kun`, `-san`) are kept; Western name order (D1).
  - Monster poster in signboard town reads `KAIJU` vertically (D12).
  - Cast/terms follow `glossary.md`: Cage Strode, Tiz, J.B. Landseeker, Silka Mystina, Li-Li, Palmata, Evil Mata, Gear Drive.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.<state>`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading).
### Notes
Controls and screens learned (which button confirms, how menus behave), for the next playtester.
