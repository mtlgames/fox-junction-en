# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-29 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western name order (given name first). Owner's standing answer for harness runs. |
| D2 | 2026-12-29 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. Owner's standing answer. |
| D3 | 2026-12-29 | Credits | stay Japanese, translate | English. Owner's standing answer. |
| D4 | 2026-12-29 | Abbreviations | engine work first (default), abbreviate | Engine work first; full names and terms (skill default, no other ruling given). |
| D5 | 2026-12-29 | Graphics text left in Japanese | none (default), list | None: translate titles, menus, banners and cards. The original Japanese logo stays only if it has no official English version. Owner's standing answer. |
| D6 | 2026-12-29 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through every checkpoint without asking. Never run `gh release create` or change the repo's visibility; the run ends at a built and verified release zip. (Publishing part replaced by D14.) |
| D7 | 2026-12-29 | Saves or savestates from the user | - | None provided; build the debug tool as usual. |
| D8 | 2026-12-29 | Review agent for independent reviews | claude, codex, opencode, antigravity | `codex`, run through the skill's `review_agent.py` / `vqa.py`. Set by the harness; it wins over this file. |
| D9 | 2026-12-29 | Spelling of the cast and terms | Keiji / Cage; Palmata, Pal Mata; Evil Mata | Agent's default under D2, not asked: the game's own art gives Palmata, Evil Mata, Li-Li, Silka and J.B.; Cage, Tiz, Mystina and Landseeker follow the fan story guide. Item and weapon names are read as the German, musical and medical words they come from. All in `glossary.md`. |
| D10 | 2026-12-29 | Katakana ribbon under the title logo | redraw as "Fox Junction" again, remove | Agent's default under D5: removed, and the ornament closed into a bar. It only gives the reading of the English logo right above it. |
| D11 | 2026-12-29 | Lyrics of the credits song and of the karaoke scene | subtitle, leave | Agent's default: sung lyrics are not subtitled (the game shows none in Japanese either); all spoken movie lines are. |
| D12 | 2026-12-29 | Monster poster 大怪獣 in signboard town | "Kaiju", "Giant Monster" | Agent's default: "KAIJU", one letter a line like the original's title. "Giant Monster" would be unreadable in the 18 px beside the monster. |
| D13 | 2026-12-29 | Bold printing in the message window and memory-card box | keep, turn off | Agent's default: off. The game thickens every glyph by a pixel there, which closed up m and w in the English font. |
| D14 | 2026-12-29 | Publishing v1.0 | - | The user asked to publish v1.0 and then clean up: repo made public, release `v1.0` created. Covers this release only; later ones need the user's word again. |
