# Graphics text

## Compressed TIM (verified: `tools/ctim.py` decodes all 1413 on the disc; written from EXE 0x800182e8)
Normal TIM header (`10 00 00 00`, flags), CLUT block as usual; the image block has no length word after a CLUT:
`x, y, w, h` (u16, w in 16-bit words), u32 mask length, u32 literal length, mask bits, literal bytes, literal words.
Each row has w/2 code bytes: the row above's, XORed with the next literal byte where the mask bit is set. Each nibble
is one output word: 0 = next literal word, 1-15 = copy the word 1, 2, 4, w, w+1, 2w, 2w+1, 2w+2, 4w, 4w+1, 4w+2, 8w,
8w+1, 8w+2 or 16w back. A 256-colour CLUT with flags 8 means the image is really 8-bit.

Redraws need an **encoder** (not written yet): same format, and the result must fit the space the original used (or the
entry grows and the DATAFILE index in the EXE moves).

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
| Stage signboards (signboard town) | entry 627 (two 256x256 and one more texture page) | 動画的広告, 射的 | redraw |
| Ending credits movie | `TIM.PAK` sectors 41930-87094, 320x240, 3011 frames | every role and name | English credits (D3): burn into the video, or draw over it |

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
