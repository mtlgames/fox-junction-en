# Translator brief - Fox Junction (PS1, 1998)

You translate part of the Japanese script of Fox Junction into English for a fan patch: a clockwork-world dungeon RPG
about a boy hunter, told through a friend's menus, message drums found in the field and three voiced movies.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself; do not dispatch subagents. Read files over ~4 KB in parts (offset/limit).

## Read first
1. `docs/style-reference.md` - voices and approved example pairs.
2. `build/terms_<batch>.txt` - binding glossary rows for this batch (full table in `glossary.md`).
3. `docs/synopsis.md` - plot, who is who, the late reveal about Silka. Never give it away early.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`. The limit reads `ROWSxCOLUMNS` for a message (talk, drum) and
`BYTES (ROWSxCOLUMNS)` for a field; one letter is one byte and one column, a fullwidth symbol two. A speaker ending in
`?` was not certain from the movie: word the line so it fits either official.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool
`id<TAB>English`, every input id once, same order. ASCII letters, straight quotes, `...`; keep the fullwidth symbols the
Japanese uses as layout (`：｜．－`).

## Controls
- `[n]` is a line break. Write it only where the Japanese starts a new thought: the build wraps at 26 columns (drums)
  or 32 (talk).
- `%s`, `[yesno]`, `＠`, `＄`, `＄１`, `＄２` are filled in by the game. Keep every one, in the Japanese order.
- The messages of a kind share a fixed number of rows, and both pools are nearly full (`batches.py check` prints them).
  Never take more rows than the Japanese; use fewer where the line allows.
- Six memory-card prompts are finished by the game: `encode.OVERDRAWN` has the rows their English may use.

## Validate
`python -X utf8 tools/batches.py check <batch>` until it prints OK. Dry-run one line with
`python -X utf8 tools/batches.py fit "text[n]more" --id <id>`.

## Style
- Faithful: keep the information and the order of ideas; adapt idiom, not meaning; add nothing, skip nothing.
- Keep the speaker audible (style reference). A line any speaker could have said is a mistake.
- Names and terms exactly as in the glossary, never abbreviated. If a line can't fit without losing meaning, keep the
  meaning and report `LONG: id`.
- Honorifics kept (Cage-kun), Western name order. 「」 -> "...", 『』 -> '...', ・・・ -> `...`, ！？ -> `!?`.
- Subtitles: two lines of 40 letters, at most about 15 letters a second.
- From earlier reviews: を入手 is getting an item, not finding it; name a trap's effect only if the Japanese does;
  a condition or a button's hold/release must stay exact in tutorials; no count noun after a number the game fills in.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
Never edit `glossary.md`.
