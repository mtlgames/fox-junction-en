# Game flow, state variables and warps

Verified by `scene_states.py regen tools/debug/scenes.tsv` (every scene cold-booted and shot) unless marked guess.

## Boot and main loop (EXE)
- `0x80015188` loop: intro (`jal 0x80141438` at `0x800151a0`, overlay 1427), intro scroll (`jal 0x801bb3b8` at
  `0x800151d4`, overlay 1426), then the main loop `0x80014ec8`. Nopping both jals boots to the menu.
- Main loop: `jal 0x80141618` (menu overlay 1425) at `0x80014f2c` returns the choice: 0 story, 1 trial, 2/3/4 movie
  1/2/3, 5 karaoke (overlay 1424), 0xff back to the title. Replacing the jal with `addiu v0, zero, N` forces it.
- Story (choice 0): byte `+0x572` of the save slot selects part 1 (`0x80014930`, plays the opening movie first) or
  part 2 (`0x80014c98`); `bgtz` at `0x80015068`. Trial is `0x80014800`.
- The stage itself is `0x8017ffc4` (overlays 1429 + 1430). Its result is s16 `0x80059b80` (1 knocked out, 2 cleared,
  3 save prompt, 4 quit); clearing `0x800b3b98` leaves the stage loop.
- Part 1 clear with the clock `0x800f5c10` under 2: rescue movie (beat J.B.), else back to Tiz with `0x800f5c0c` 8.
  Part 2 clear: movie 3, whose last part is the Japanese staff credits.

## State bytes
| Address | What |
|---|---|
| `0x80141418` | first byte of the loaded overlay: 0x10 intro scroll, 0x20 title, 0x40 menu, 0x50 stage, 0x5c movie, 0x80 karaoke |
| `0x800f5c08` | mode: 0 story, 1 story part 2, 2 trial (also picks the title card) |
| `0x800f5c0c` | last stage outcome, read by the menu |
| `0x80149e9c` | Tiz's line id (one per menu screen) |
| `0x80149ee4` / `ee0` / `eec` | menu, step, sub-item |
| `0x8012bd32` | area type of the current map cell, 1-13 (14 loads black) |
| `0x8012bd08` | world map: 3 header bytes, then 8-byte cells from +0xd0; area tables indexed by type at `0x8006e224` |
| `0x80059b6e` | 1 while the status screen is open |
| `0x80091ba0` | save slot data, 2352 bytes each: +0x200 flags (0x80 story ending seen: trial mode; 0x08 extras), +0x40c clear count |

## Text renderers (for the string viewer and the VWF work)
- `0x80011bf0(a0 string, a1 buffer, a2 position, a3 flags)`: menu text. Tiz's speech box calls it at `0x8014252c`.
- `0x80020718(...)`, same signature: stage UI (status screen, messages). The status screen's message box calls it at
  `0x8015f0fc`; 1429 has some 20 more call sites.
- Both read through `0x80052ce0` (libkanji), not through the glyph routine `0x80019700` listed in text.md.
- The viewer points one call site at a 3-instruction trampoline that loads `0x801d3800` into a0. `%s` is shown as a
  fullwidth asterisk. A new box is one more entry in `BOXES` in `tools/debug/warp.lua`.

## QA tour
`tools/tour.py` runs `tools/debug/tour.lua` after `warp.lua` in one cold boot per case, on the English build and the
original disc (the addresses are the same). In a stage it replaces the main loop's yield (`jal 0x80015fc0` at
`0x80180538`) with a stub that first calls any routine of the game with up to four arguments.

| Address (1429) | What |
|---|---|
| `0x801a2dac` | table of 227 message pointers; `0x8012b288` is the printer's read pointer |
| `0x80195854(i)` | pickup: message i+4, then " gained!" (1-42 items, 64-115 parts; 0 = can't carry more) |
| `0x801720c4(i)` | trap message 0-18 (16, 17: a lost item, its number in `0x801183a2`) |
| `0x8019a780(ptr)` | any string in the message window |
| `0x80198810(kind, n)` | "Drum No. J05 gained!"; the number is made in code (three copies, `tools/asm/battle.asm`) |
| `0x80198fcc(0 or 1, x, y, n)` | writes the information drums' distance or heading text to `0x800918e4` / `0x80091924` |
| `0x8014e6a4`, `0x8014ece4`, `0x8014f39c` | warp, go up, save-and-warp questions (the last: `0x8012bd08` not 0) |
| `0x8018d9e8(0 or 1)` | demo end, "Not yet!" (left over from a demo; no caller seen in the retail flow) |
| `0x80091872`, `0x8009189a` | inventory: 40 item ids, count. Ids: 1-42 items, 73-90 materials, 91-115 weapons |
| `0x8009189e` | three Palmata bodies (halfwords, 0-8, -1 none) |
| `0x800918aa` / `b6` / `c2` / `ce` / `da` / `dc` | drums owned, one bit each: J.B. 59, Li-Li 21, Silka 19, info 4, key 4, recipes 9 |
| `0x801b14e8` / `ec` / `f0` / `0x801b149c` | status screen: menu level, category, top row of the drum text, page |
| `0x80149e9c`, `0x80149ecc` (1425) | Tiz's line id and top row; her box is drawn again from both every frame |
| `0x80092172` + 2352 a slot | area shown for a save file |

- EXE `0x800195d0` thickens glyphs in the message window and the memory-card box; the build turns it off
  (`tools/asm/latin.asm`), or m and w close up.
- `tools/cards.py` makes a full and an unformatted memory card for the prompts about them.

## Not covered
- The results screen overlay 1432 (**guess**: shown after a trial record).
- No save editor: the memory-card scenes make their own save by entering a name.
