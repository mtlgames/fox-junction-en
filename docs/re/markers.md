# Latin engine and width probes

Run `python -X utf8 tools/marker.py` from the repository root. This builds with
`tools/build.py --markers`, verifies the font and every replaced field in the **packed** disc,
runs the boot route and the measurement scenes, then invokes the skill's boxes.py.
Files under `work/qa/marker` are rebuildable. Each route's proof.json pins the disc,
debug script, route inputs and image digests. Remove a proof to force a cold boot.
The check for an unchanged scene can reuse the original cold-boot shots. No savestate input.
The last step before boxes.py checks for the actual strokes of the IDs at the measured
coordinates, all printable glyphs in the stress grid, and all entry keys. The BS and END
labels have a 16px pitch within each word, compared with 20px between ordinary keys.

## Encoding

Use `latin.pair` on printable English spans only. Both bytes are printable ASCII
except that a literal percent sign uses 7F to stay out of printf. Each 16px cell holds
two letters. A final odd character gets a space. Use a space already needed before
a variable as that pad. Preserve %s on a cell boundary and feed it whole cells.
Do not encode CR LF, cursor controls or destination placeholders as Latin text.
Keep fullwidth digits and symbols in the game's lookup tables. BIOS fallback handles
them and existing Japanese save names. The card browser title is already fullwidth
English, with its clock starting at +26. Never put paired cells in that system field.

`tools/asm/latin.asm` replaces 80052CE0 and its private index converter through
800532B7, and redirects 80055120. Verified by disassembly and cold boots. Both UI blitters
and 80019700 consume their glyph synchronously, so the patch reuses one 32-byte buffer
inside the replaced code. No heap, BSS or overlay growth. Ordinary SJIS takes the original
B0:51 service directly. The 800196D4 pointer helper had no direct JAL callers in the surveyed
game code. This is fixed pitch. A variable-width pen would require changing the menu texture
layout as well as two dozen separate in-stage loops and their cursor arithmetic.

Probe labels are zero-based base 36 in sorted JSON bank order, including skipped records.
`work/qa/marker/text.tsv` maps the short codes to script IDs. The shortest printf fields
have a bare two-character code. The 32 padding records, 48 ASCII formats/labels and
28 unchanged lookups are outside the marker text. The remaining lookup is the name grid.
It keeps 85 selectable keys and five cells for BS and END. Each key currently produces one
letter in a 2-byte field, so interactive names still have five keypresses. Typed names
need a packing pass if they are to have the same density as the ten-letter defaults.
The live name is at 800F5C2A, with five cells at the name entry upload (80145B4C).
The 1429 status upload is also five cells (8015E2B0), despite seven in the source.
Check actual save/load, including old saves, again with final names.

## Layout and expansion

Use [boxes.tsv](../boxes.tsv) for the shots. Widths are half cells. A kanji counts as two.
`max` in JSON is still an independent storage limit. `tools/widths.py` expands the
arguments before measuring. Its hard splits are for the test pattern. English needs
manual word boundaries, including across adjacent 33-byte talk rows and 27-byte drum rows.

- Menu 80011BF0 reads (a3 & 15) + 1 cells per row. Upload flags at 8014252C are 1F,
  at 80145270 they are 17, and at 80147544 they are 4F. The latter uploads all four
  adjacent ranking strings at once. At 80146B50 the file detail uses a nine-byte stride
  for the area. Its 8 bytes expand one %s between the two separators. The full row
  occupies exactly 32 bytes, just like the confirmation with two cursor/answer pairs.
- Status 80020718 reads a3 & 15 directly. Detail uploads at 8015F0FC, 8015F270,
  8015F76C and 8015FCF0 have the same buffer, position and 2D flags. One-row messages
  use 1D. In particular 801610B0 and 80161160 read adjacent drum rows at y96 and 112
  in VRAM. The choice at 80168F8C uses the second row. The 38-byte format at 1429:6A8
  expands to 52 with a 16-byte part name and two SJIS suffixes. Item uploads at
  801635C0 and 80165FCC use 18, a different field. The status viewer tests representative
  detail strings with the same two-row upload, including paired single lines.
- 801996F8 copies the 128-byte compass table, then the 80199194 loop finds 81 90
  slots in the two destination messages. Use two cells per direction and per replacement.
  The 1429:61DA0 transfer field starts with **two ASCII spaces**, a single cell.
  The blank field before it is independent. 8014E78C records the two cursor positions,
  and 8014E904 skips the ink but advances the cell.
- 8001A788 draws three rows at VRAM (896,128), 16 cells each. 8014E81C uses the
  same glyphs and pen at 8008E4F0, wraps at 16 and scrolls at row 3. The messages
  probe exercises that atlas through the card renderer with the control cells blanked.
  The shot establishes width. It does not exercise the scrolling loop or prove
  every dynamic battle composition.

These are measurement scenes. They do not prove that every individual entry is reachable,
that unseen stage data contains no additional text, or that the graphics or movies are
translated. The normal viewer's file:offset inputs still read original extracted files.
Use VIEW_HEX for packed strings. For the final build retest all composed phrases in their
native flows, especially slot copy/delete, assembly, battle pickups and transfers.
