# Text: encoding, drawing, records, pointers

Addresses are RAM addresses for the dump in `rom.sha1` unless marked as file offsets.
`python -X utf8 tools/extract.py --out work/dump` creates a fresh copy of the source script from the verified
BIN. Use an empty destination. The default is `script/` and the dumper refuses to overwrite any bank.
The old `sjis_dump.py` was a recon scan and misses single glyphs and adjacent fields.

## Encoding (verified: decoded strings match the screen; printer disassembly)
- Shift-JIS (cp932), stored uncompressed. Most fields use two bytes per cell, with a NUL and sometimes alignment
  zeros. Menu letters and digits are fullwidth. HUD labels and formats also use ASCII. `extract.japanese_table()`
  builds the codec in memory from cp932 and the control below, using the skill's `tools/tbl.py`.
- Printers read two bytes, little-endian, so code 0x0A0D = bytes `0D 0A` = newline, and 0 ends the string.
- A line holds 16 cells; the printer also breaks after the 16th (`sltiu x, 0x10` in 0x8014e81c and 0x8001a1b0).
- Controls found: CR LF (`[n]` in JSON, EXE memory-card messages and 1429 demo text), `%s` (`printf`-style formats in 1425/1429), `＠` (81 97) and `＄`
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

## Where the text is (verified against the original BIN)

`python -X utf8 -m pytest -q tests/test_extract.py` checks all 1,197 records and 30,771 payload bytes.
Offsets below include terminators and alignment zeros, with end exclusive. The EXE loads at file offset
plus 0x8000F800, 1425 and 1429 at offset plus 0x80141418, 1430 at offset plus 0x801BA4A8.

| Bank | File offsets | Rows | Content |
|---|---|---:|---|
| exe_card | 0x5E338-0x5E6CC | 23 | card title, ten default names (12-byte stride), memory-card messages |
| 1425_formats | 0x8C-0x1FE | 14 | save/menu and ranking formats |
| 1425_menu | 0x6FB4-0x89F0 | 228 | 169 talk rows (33 bytes), digits, menu, area names, name grid, choices, four adjacent 32-byte ranking rows |
| 1425_cursor | 0x8A2C-0x8A32 | 2 | arrow and blank |
| 1429_assembly | 0x668-0x814 | 9 | map and condition HUD, assembly formats |
| 1429_compass | 0x1070-0x1134 | 9 | part codes, ten digits then 128 bytes of compass pairs |
| 1429_life | 0x5B820-0x5B848 | 2 | Life Gear messages |
| 1429_items | 0x5BBC0-0x5D2E8 | 181 | 85 item names (17 bytes), 81 descriptions/effects (52 bytes plus NUL and occasional alignment), nine part names and six suffixes |
| 1429_drums | 0x5D5A8-0x60B74 | 510 | tutorial and message drums (27-byte stride) |
| 1429_options | 0x60B74-0x611CB | 43 | destinations, player name, area HUD, prompts, options, part codes |
| 1429_battle | 0x61D20-0x62A66 | 150 | battle and status messages, transfer prompts, destination variables |
| 1429_hud | 0x70024-0x70063 | 8 | cursor and numeric formats |
| 1430_actions | 0x104-0x184 | 18 | ASCII action labels, visibility unknown |

`BANKS` in `tools/extract.py` names each binary gap. The coverage test independently excludes those intervals
and verifies every other nonzero byte appears exactly once. The colour table before 1429:0x60D3C ends in
bytes that look like ASCII. The first glyph of the message is ゼ, confirmed by the code references.
An unmasked scan of all 1,433 entries and the EXE checks kana runs and known names. The non-text hits are
two MIPS instructions at 1429:0x3ED30 and the compressed TIM at 1432:0x754-0x4C65C (`ctim.scan`).

## JSON for insertion

- IDs are `file_hexoffset`. `offset` and `max` are the source offset and exact original payload length in bytes.
  Keep these for insertion. Measure the display limits separately in phase 5. `box` is a provisional group.
- Keep the 32 `padding` records, 48 `ascii` labels/formats and 29 `lookup` fields out of ordinary translation
  batches. Inspect them in the engine pass, especially the name grid, the card title and the digits. The
  remaining 1,088 records start as `untranslated`. Keep controls, spaces and per-ID context intact.
- Compass pairs require fixed cell positions. In the two destination messages at 0x62794 and 0x627CC,
  preserve the numbered ＄１ and ＄２ variables. The standalone ＄ in the transfer prompts marks a cursor.

Name entry is katakana only and builds the name from the grid in 1425: English needs a new grid and checks that the
name's byte length still fits saves.

## Message tables (verified: code read at the addresses below, and every table row checked against the text)
Tiz's talk and the drums keep a paragraph in fixed rows and find it through a table of row numbers. `tools/messages.py`
holds the tables, and `messages.py mark` writes `msg` (the first row's id) and `speaker` on every row in `script/`; the
English of a message sits on its first row.
- **Talk (1425).** Table at 0x6D84, 70 entries of four halfwords: `face, voice clip, first row, end row` (end
  exclusive), indexed by Tiz's line number (0x80149E9C). Rows are 33 bytes, 32 columns, 3 to a page. The row base
  0x801483CC (0x6FB4) is loaded in four places: 0x801424EC, 0x80143ED8, 0x80144888, 0x801462F8. 169 rows; rows 83, 85
  and 86 (07a67, 07aa9, 07aca) are in no entry.
- **Drums (1429).** Entries of three halfwords `code, first row, last`, shown two rows at a time from first to last+1.
  J.B. 0x5D2E8 (59), Silka 0x5D44C (19), Li-Li 0x5D4C0 (21), recipes 0x5D540 (9), Key 0x5D578 (4); the current entry's
  pointer is in 0x801B14B0. Rows are 27 bytes, 26 columns; the base 0x8019E9C0 (0x5D5A8) is loaded at 0x80161088 and,
  one row on, at 0x80161138. 510 rows, each in exactly one message.
- So a message may take more or fewer rows than the Japanese. Only the pool's total is fixed: `batches.py` counts it.
  The build has to re-lay the rows and rewrite first/end in the tables.
- **Prompts the game finishes itself:** format 1425_00104 (yes/no) is drawn over the row where すか？ sits, and
  1425_0017c (free blocks) over the ます row. `encode.OVERDRAWN` lists these six messages and the rows their English
  may use; they keep their Japanese row count, blank rows included. `encode.message` gives the rows a message takes
  that way: the pool check counts it, and the build must insert exactly it.
- **Rows the game writes into (seen in game and in a RAM dump):** a talk message's trailing blank rows are buffers.
  The file screens put the slot's play time and area in row 3 of their prompt, `これでいいかな？` takes the answers
  there, and 1425_082e9 (three blank rows, table entry 61) is where the delete and copy questions are built. They keep
  their Japanese row count (`encode.buffers`; `tools/verify_build.py` checks it on the built disc). The talk pool is
  full (169 of 169), so an English message that runs longer has to be paid for by another.
- **Rows needed:** talk 169 of 169, drums 508 of 510 (`batches.py check` prints them). The talk total includes all
  three buffer rows of 1425_082e9.
- **Full rows (verified: disassembly, 0x8014E89C in 1429 and 0x8001A228 in the EXE):** the printer moves to the next
  row once the last cell is taken, and CR LF moves on again, so a full row before `[n]` leaves an empty one. Any code
  past the last row, blank padding included, scrolls the box. `messages.screen` is that model; lint and the disc
  check use it.

## Pointers (verified: word and lui/addiu scan)
- `ptr` lists file offsets of direct 32-bit RAM pointer words. 1429 at 0x61994-0x61D1C has 160 pointers and
  67 sentinel words. The EXE at 0x5E6CC-0x5E6E8 has eight. Both ranges here include the last word.
- `python -X utf8 tools/text_refs.py 1429 0x61da0` also finds candidate LUI pairs near each other in the
  owning file. Verify the code before relocating. 1429:0x308D4 addresses the 32-byte blank field at 0x61D80.
  The pointer at 0x6199C targets the following prompt at 0x61DA0 with two ASCII spaces. No NUL separates
  them. EXE:0xC1C0 writes into the clock at 0x5E352 inside the card title. Keep that layout fixed.
- Fixed-stride arrays can be indexed from a base. An empty `ptr` does not imply unused text. Longer English
  in these needs a wider record (patch the stride in code) or a pointer table (new code).

## Open
- Whether kanji-only strings exist outside the files above (name data inside stage entries): the phase-5 marker build
  answers it.
- Where the player's name is stored in the save and how many bytes it gets.
