# Graphics text

## Compressed TIM (verified: `tools/ctim.py` decodes all 1413 on the disc; written from EXE 0x800182e8)
Normal TIM header (`10 00 00 00`, flags), CLUT block as usual; the image block has no length word after a CLUT:
`x, y, w, h` (u16, w in 16-bit words), u32 mask length, u32 literal length, mask bits, literal bytes, literal words.
Each row has w/2 code bytes: the row above's, XORed with the next literal byte where the mask bit is set. Each nibble
is one output word: 0 = next literal word, 1-15 = copy the word 1, 2, 4, w, w+1, 2w, 2w+1, 2w+2, 4w, 4w+1, 4w+2, 8w,
8w+1, 8w+2 or 16w back. A 256-colour CLUT with flags 8 means the image is really 8-bit.

**Encoder** (verified: `ctim.encode` round-trips 44 images from 40 files, none larger than the original): the code bytes
of a column form a chain down the rows, so the smallest result is found exactly. `ctim.replace` keeps the header and
palette and fails if the new image is longer than the old one. The game masks the literal length to 16 bits.
Stone or noise packs badly; a patch that repeats the 16 rows beside it packs to almost nothing (code 15).

## Redraws (`tools/gfx.py`, phase 6)
`python -X utf8 tools/gfx.py` draws every row of the survey below into `build/gfx/` from `script/intro.tsv` and
`script/credits.tsv`: `NAME.ctim` is the block to put back at the same place, `credits/crNN.png` a transparent text layer
per credit card. `--check` does it in memory (part of `tools/check.py`). Nothing with the game's art in it is committed.
All eight pictures and 45 cards were looked at zoomed in, offline. Not yet seen in the game: that is phase 7.
- The title's katakana ribbon only spells the English logo above it, so its ornament closes into a plain bar.
- The sound-test labels keep the original's blank alternate lines and stay inside the old labels' widths. **Never shown
  in the game, not seen on screen**: the sound test is a leftover at `0x8014149c` of overlay 1424, no `jal` or pointer
  leads to it (the karaoke choice calls `0x80141a4c`), and forcing the call gives a black screen on the original disc
  too. Checked offline against its sprite table (u, v, w, h at 1424:0x6cc): it draws 0,0 208x38 ("Choose a song") and
  0,80 214x32 ("Play", "Stop"), and the labels are inside; nothing draws "Playing".
- Credits: frame numbers per card are in `credits.tsv`. Every card lies on the same wall (frame 1702 is empty), shown
  whole between start and end; between cards the picture changes in vertical strips, which phase 7 must rebuild.
- Movie subtitles: `script/fmv.tsv`, seconds from the start of each movie, two lines of 40 at most. The Japanese was
  transcribed by `tools/fmv_transcribe.py` and corrected against the plot; the speakers were checked on the frame at
  the middle of every line (15 frames a second). Four lines by one of the two officials are marked `Announcer?`: the
  picture shows J.B. (m1_30) or both men with J.B. and then the staff man (m1_33, m1_35, m1_36). Pitch and timbre
  against their sure lines lean to the announcer for m1_33 and m1_35 and settle nothing for m1_30 and m1_36. The
  English fits both. `batches.py check` fails a cue under 1 second or over 15.5 letters a second.
- The karaoke scene shows only the music box: no lyrics on screen.

## Survey (phase 1)
Method: `tools/ctim.py` (212 distinct images, every sheet looked at), `tools/tim_sweep.py` (20 raw TIMs),
`tools/str_frames.py` (every movie), a tour from cold boot into stage 1. Images inside some other compression would be
missed: none has shown up on screen or in VRAM.

| Screen | Source | Japanese | Action |
|---|---|---|---|
| Stage title cards (3) | EXE 0x48DB0, 0x494F8, 0x49BF8; 160x40, 4bpp | 旅立ちの旋律, 過去への旋律, 時を刻む旋律 | redraw |
| Intro scroll over the music box | entry 1426 at 0x13B8; 832x512, 4bpp | the whole monologue | redraw |
| Title screen | entry 1427 at 0x0; 640x509, 8bpp | ribbon フォックスジャンクション under the English logo | redraw (D5: the logo is already English; the katakana ribbon is the only Japanese) |
| Sound test / music player | entry 1408 at 0x0; 320x248, 8bpp | 選曲できます, 演奏中, 再生○, 停止× | redraw |
| Stage signboards (signboard town, area type 6) | entry 627: 0x7218 (palette 4), 0xED10 (palette 1), 0x18 (palette 10) | 動画的広告, 射的, 大怪獣 | redraw |
| Ending credits movie | `TIM.PAK` sectors 41930-87094, 320x240, 3011 frames | every role and name | English credits (D3): burn into the video, or draw over it |

Phase 8 found the third signboard (大怪獣) by walking through the town: the survey sheets showed every picture in its
first palette only, and 84 of the 212 have more. All 84 were looked at again with each tile in its best palette: nothing
else to redraw (the marks on the boss texture in entry 1399 are scribbles). The signs are drawn in the palette the game
uses for them (`Picture.use`); in palette 0 the shooting gallery came out with bright blue pixels.

Already English, no work: HUD (1406, 1407, 1416), results screen (1432), TRIPS logo (1428), DIRECTION/NSEW tiles,
START/GOAL, robot-part status tags, `PUSH START`. The katakana fonts in 1406 and 1416 are glyph sheets: find what they
draw (phase 5) before leaving them.

## Movies (verified: decoded; sheets looked at)
| File | Size | Japanese on screen | Speech |
|---|---|---|---|
| `M1.STR` | 320x192, 2644 frames | none | XA audio; voiced (guess: from the fan story guide) |
| `M2.STR` | 320x192, 1014 frames | none | same |
| `TIM.PAK` sectors 0-41929 | 320x192, 4193 frames | none | same |
| `TIM.PAK` sectors 41930- | 320x240, 3011 frames | credits | theme song |
| `GEARS.STR` | 320x240, 105 frames | none | none |
| `ENDING.STR` | 20 MB of zeros, named by no code | - | - |

Voiced movies get English subtitles (skill default, `references/translation.md` §Voiced FMV).
