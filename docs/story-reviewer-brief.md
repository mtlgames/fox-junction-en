# Story reviewer brief - Fox Junction (PS1)

You read one chapter of a Japanese->English fan translation straight through, in story order, the way a player meets
it, judging what per-batch review (single lines, +-2 context) can't see. Read-only: no edits, no git, no commands.
Everything you need is in this prompt: this brief, the glossary, the style reference, the synopsis and the chapter.
Return the report as your final message.

## How to read the chapter
- `>> id | speaker | JP` then the English. Read all of it to its last line, `## END - N entries`; state N.
- `[n]` is a line break; `%s`, `＄１`, `＠`, `[yesno]` are filled in by the game, at fixed widths. In `1429_0078c`,
  `1429_62794` and `1429_627cc` the row ends right after the filled-in name or numbers, so the next word starts a new
  row: that is correct, don't report it.
- A speaker ending in `?` (movie 1, the officials) could not be settled from the voice or the picture: the line must fit
  either one.
- An entry with symbols, digits, Latin letters or a format only, and no English under it, is drawn as it is.
- Menus, item names and system messages sit in small fixed fields. Drum messages share a fixed number of rows, so a
  suggested wording must not be longer than the present one by more than a few letters. Subtitles: two lines of 40, 15 letters a
  second, so some are condensed; suggest nothing longer.
- The drums are found in an order the player chooses, and Tiz's talk lines are picked by progress: neither is one
  continuous scene.

## Judge, across the whole chapter
- Continuity: setups, callbacks and references back are kept; who knows what stays coherent; nothing gives a later
  reveal away early (the hints the Japanese gives are meant to be there).
- Voice: each character sounds like the same person all chapter and matches their style-reference row. Name the line
  where a voice drifts or goes neutral.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese.
- Terms: the same thing is called the same name all chapter.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each: `id - JP gist - problem - suggested EN`.
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
