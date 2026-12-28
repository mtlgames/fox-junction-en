# Text: encoding, drawing, records, pointers

Addresses are RAM addresses for the dump in `rom.sha1`. `python -X utf8 tools/sjis_dump.py` lists every string.

## Encoding (verified: decoded strings match the screen; printer disassembly)
- Shift-JIS (cp932), two bytes a character, NUL-terminated, stored uncompressed. No ASCII: menu letters and digits are
  fullwidth. `.tbl` needed: none, cp932.
- Printers read two bytes, little-endian, so code 0x0A0D = bytes `0D 0A` = newline, and 0 ends the string.
- A line holds 16 cells; the printer also breaks after the 16th (`sltiu x, 0x10` in 0x8014e81c and 0x8001a1b0).
- Controls found: CR LF (EXE memory-card messages), `%s` (`printf`-style formats in 1425/1429), `＠` (81 97) and `＄`
  (81 90) in 1429 prompts: 0x8014e78c stores the pen position when it meets them (the two cursor spots). `｜` in 1425
  formats has no special case in any printer (drawn as a glyph). Trailing fullwidth spaces (81 40) pad every
  fixed-width record.

## Drawing (verified: disassembly; glyphs on screen are the BIOS font)
- BIOS kanji font through `Krom2RawAdd` (B0:51, stub 0x80055120). 16x15 1bpp glyphs, no half-width.
- EXE 0x80019700 expands one glyph to a 16x16 4bpp cell (0x800195d0 adds the edge when byte 0x8006d402 is set).
  Callers, each a printer: 0x80019cdc (one cell; the game overlay's 23 call sites use it), 0x8001a1b0 (typewriter),
  0x8001a510, 0x8001a788 (whole string). Cells go to the VRAM page at x 896, y 128, 4 words wide each.
- 0x800196d4 (pointer to a glyph) and libkanji 0x80052ce0 (callers 0x80011c2c, 0x80020750) also reach the BIOS font:
  check what they print before calling the VWF done.
- The 1429 overlay has about 28 printer loops, each with its own `0x0A0D` compare: a half-width/VWF hook goes in the
  shared glyph routine, but pen advance and line breaking live in every loop.
- A Latin bitmap font (A-Z, 0-9) sits in the HUD textures (DATAFILE entries 1406 and 1416, see graphics.md).

Menu and stage UI strings do not go through 0x80019700: they use the renderers 0x80011bf0 and 0x80020718, which
read glyphs through libkanji 0x80052ce0 (**verified**: breakpoints, and the string viewer; see flow.md).

## Where the text is (verified: NUL-terminated cp932 scan; ranges hold 1117 strings)
| File | File offsets | Load base | Content |
|---|---|---|---|
| `SLPS_013.55` | 0x5E338-0x5E6CA | 0x8000F800 | name list (12-byte records), memory-card messages |
| entry 1425 | 0x8C-0x1FC | 0x80141418 | save/menu `%s` formats |
| entry 1425 | 0x6FB4-0x89EC | 0x80141418 | Tiz's menu talk (33-byte rows: 16 cells), menu items, name-entry grid, ranking |
| entry 1429 | 0x6A8-0x812 | 0x80141418 | build/assembly messages |
| entry 1429 | 0x5BBC0-0x5D2CC | 0x80141418 | item names (17-byte records: 8 cells) and descriptions (53: 26 cells, 2 lines of 13) |
| entry 1429 | 0x5D5A8-0x611CA | 0x80141418 | tutorial and message-drum text (27-byte rows: 13 cells), then part lists and options |
| entry 1429 | 0x61D20-0x62A62 | 0x80141418 | battle and status messages |

Name entry is katakana only and builds the name from the grid in 1425: English needs a new grid and checks that the
name's byte length still fits saves.

## Pointers (verified: word and lui/addiu scan)
- Plain 32-bit RAM addresses: tables in 1429 at 0x61994-0x61D1C, in the EXE at 0x5E6CC-0x5E6E8.
- `lui` + `addiu` pairs in the overlay that owns the string (most UI strings).
- Everything else is a fixed-stride record array indexed by code: only the first record is referenced. Longer English
  in these needs a wider record (patch the stride in code) or a pointer table (new code).

## Open
- Whether kanji-only strings exist outside the files above (name data inside stage entries): the phase-5 marker build
  answers it.
- Where the player's name is stored in the save and how many bytes it gets.
