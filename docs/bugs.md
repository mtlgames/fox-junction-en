# Bugs

Tick `- [x] (fixed in <build>)` once re-checked from the cited state.

## Playtest coverage (2026-12-29, release candidate)
- `pt_opening` (55 steps, cold boot): Title, Intro Scroll, Main Menu, Options (Sound/Vibration), Story Mode, Save Creation, Name Entry (`Alex`), Opening Movie M1 subtitles, Stage 1 Title Card (`Melody of Departure`), Stage 1 exploration & Gear Drive Status Screen. 1 wording issue found and fixed below.
- `pt_stage2` (50 steps, Stage 2 `Melody of the Past`): All 5 Gear Drive Status Screen tabs, 7 Desert City tiles, Evil Mata combat, red ground trap (`You hit a trap. No effect!`), Return to Lobby prompt. 0 issues.
- `pt_trial` (53 steps, Trial Mode, Rankings, Extras): Clear Time & Skill Level Rankings, Trial Stage (`Melody That Keeps Time`), Trial Gear Drive Option restrictions, Game Over & Tiz retry dialogue, Extras (`Movie 2`, `Movie 3`, `Karaoke`), Options. 1 paging issue found and fixed below.
- `pt_card` (47 steps, Memory Card & Continue): Change Name (10-letter `Swiftwheel`), Copy File, Delete File, Story Continue into Stage 1, Status Screen, in-stage `DISCONTINUE` save overwrite round-trip. 0 issues.

## 2026-12-29 playtest - foxjunction_en.cue sha1 ccde5e6f2f4d
Evidence: `work/playtest/pt_opening-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in 2c39ac65d682) step 0015 - wording - Memory Card save creation prompt - Mismatched Yes/No choice pair ("Yes" paired with "Don't" instead of "Yes" / "No" or "Create" / "Don't") - "This will create a save file. (Needs 1 block, 15 free) =>Yes Don't" — Changed `1425_08960` (`作らない`) to `"No"` so the prompt shows `=>Yes  No`; verified on `work/qa/run/en/story_check/b.png`.

## 2026-12-29 playtest - foxjunction_en.cue sha1 ccde5e6f2f4d
Evidence: `work/playtest/pt_trial-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in 2c39ac65d682) step 0018-0019 - text - Trial Mode intro (Tiz explanation) - page 1 ends mid-sentence ("How much time") before continuing on page 2 ("can you shave off?") - "Trial Mode is a race against the clock. Visit two towers, then get to the goal. How much time" / "can you shave off? You've got to make it through first, of course. Okay, good luck!" — Added explicit page boundary `[n]` in `1425_0813c` and tightened closing `"Okay, good luck!"` to `"Good luck!"` so page 1 ends cleanly on `"get to the goal."` and page 2 starts cleanly on `"How much time can you shave off?"` in the same 6-row budget; verified on `work/qa/tour/talk_4/sheet.png`.
