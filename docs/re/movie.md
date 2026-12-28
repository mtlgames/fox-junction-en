# Movie player, subtitles, credits and name entry (phase 7)

## Movie player: DATAFILE entry 1431 at 0x80141418 (**verified**: disassembly; subtitles and credits shot in game)
- Sony's STR sample player, 24-bit, 16-pixel slices. `0x801419c4(movie)`: 0 `M1.STR`, 1 `M2.STR`, 2 `TIM.PAK` (both its
  movies as one; the header frame numbers restart at 1 where the 320x240 credits begin). 15 frames a second.
- Sites hooked (`tools/asm/movie.asm`): `0x80141a28` (movie start), `0x80141dac` (`DecDCTin`: the frame now decoding),
  `0x8014166c` (`LoadImage` of a slice), `0x8014187c` (end of the sector-header reader: frame number and height).
- Free memory while a movie plays: the two bitstream buffers at 0x801420B0 and 0x8016A0B0 are 160 KB each and the
  largest frame needs 61 KB. Code and data sit at 0x80154000 (about 60 of 90 KB used). The captured wall is at
  0x801C8000 (147 KB).

## Credits (**verified**: every card shot)
- The cards are burned into video over an empty stone wall, with strip wipes to pictures. Nothing is re-encoded: the
  build copies the bitstream of empty frame 170 over black frames 3-12, the player keeps the box x 32-287, y 24-215 of
  it (all Japanese text lies inside x 42-274, y 29-210), and on later frames restores the wall columns at the frame's
  fade and draws the English card over them.
- `script/credits_frames.tsv` (from `tools/credits_scan.py`, which reads the decoded frames) says per frame: fade,
  text strength, card, wall columns.
- The player stops at total frame 7184, so the last 20 frames of the credits stream are never shown (original too).

## Name entry: overlay 1425 (**verified**: `tools/debug/nametest.lua`)
- Name: 10 bytes at 0x800F5C2A (saves copy 11). Position: 0x80149E88. Grid: 2 bytes a key at 0x80149C90.
- `tools/asm/name.asm` makes the position count letters (10, two a cell). Backspace on a kanji-font cell (a Japanese
  save) removes the whole cell.

## Compressed TIMs
The game's decoder does not read zeros before the start of an image: `ctim.encode` never copies from there (the first
title cards showed noise in game although they decoded fine offline).
