# Visual-QA reviewer brief - Fox Junction (PS1)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok` (the controller adds the game's own below):
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet.
- the status screen's own English in thin dotted capitals (MAP-STATUS, PALMATA, ITEM, DRUM, OPTION, ACTION, USE, TRASH,
  COMBINE, ATTENTION, FINISH, DISCONTINUE, RETURN, STEREO, MONO, COND./NORMAL, NO-PICTURE, KEY, PAL, NO.J ...): the
  original's art, dim and see-through there too; its menus fade in and out, so a sheet may show them dark;
- a drum or talk message continues over several tiles, two or three rows each: a tile may end mid-sentence when the next
  one goes on (small arrows above and below the box mark more text); the drum portraits' scan lines are the original's;
- letters sit two to a 16-pixel cell, so a name with an odd number of letters has a double space before " gained!";
- sheets named `card_5e...`: the tour puts each message into one and the same prompt, so the red arrow stays where that
  prompt's answer is and can sit on "Yes" or はい; the original's sheet has the same overlap. In real prompts
  (`save_prompt`, `bad_card_*3`) the arrow must stand clear of the word;
- a screen or string a sheet does not show: each sheet tours one thing and `textcover.py` checks that every string is
  shown somewhere. Report only what is wrong in the tiles;
- a subtitle may end with a comma or dash and go on in the next one: it follows the voice;
- a last line of two words, and one word alone where the line above has only two words or the word needs the row;
- symbols on the name-entry keyboard are 8 pixels wide like the letters: check that each is there and whole;
- wide thin digits (ranking times and levels, file numbers, play time, block counts, goal coordinates, clear count) are the
  original's own full-width numerals beside the English font;
- "Strode" is Cage's family name and the default name of a save file; default ranking names are the original's;
- file screens show dashes for an empty file and grey for what can't be chosen;
- stress sheets hold a name of ten W on purpose;
- two tiles that show the same screen: the button did nothing there;
- movie subtitles: song lyrics are not subtitled; the subtitle bars are plain outlined text on purpose.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
