# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| fonts/CrimsonText/ (SemiBoldItalic, Bold) | github.com/google/fonts `ofl/crimsontext`, main on 2026-12-29 | SIL OFL 1.1 (`OFL.txt` beside it) | yes | Credits, sound test, wall sign (`tools/gfx.py`) | none |
| fonts/FiraSansCondensed/ (Medium, MediumItalic, SemiBold) | github.com/google/fonts `ofl/firasanscondensed`, main on 2026-12-29 | SIL OFL 1.1 (`OFL.txt` beside it) | yes | Title cards, intro scroll, gallery sign (`tools/gfx.py`) | none |
| tools/latin.py | Original pixel designs for this project, v1 | MIT, same as repo | yes | Paired 8px English letters | Six columns of ink. Stretch the seven design rows to ten or twelve, leaving space for descenders. |
