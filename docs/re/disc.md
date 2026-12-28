# Disc and archives

Early findings from the setup session; phase 1 continues from here. Reproduce with `python -X utf8 tools/re_scan.py --split work/datafile`.

## Files (dumpsxiso 2.30 -> `work/disc/tree/`)
| File | Size | What |
|---|---|---|
| `SLPS_013.55` | 430080 | PS-X EXE, loads at 0x80010000, size 0x68800, entry 0x8001DE30, so RAM = file offset + 0x8000F800 (**verified**: header) |
| `DATAFILE.DAT` | 49358848 | main archive, 1433 entries (below) |
| `TIM.PAK` | 203456256 | XA-interleaved (disc type `mixed`); starts with an STR sector header and MDEC frame data (**verified** for the first sector only). **Guess:** still pictures, from the name |
| `M1.STR`, `M2.STR`, `GEARS.STR`, `ENDING.STR` | - | **guess:** movies; not viewed yet, check for text and voices |
| `VOICE.DAT`, `BGMALL.XA` | - | XA audio headers at the start (**verified** for the first sector only) |

## DATAFILE.DAT index
**Verified:** the EXE has u16 pairs (start sector, sector count) right after the string `\DATAFILE.DAT;1`; sectors are
2048 bytes. The 1433 pairs are contiguous and cover all 24101 sectors of the file. The table ends at EXE offset 0x3C00.
No compression seen on the text-bearing entries: Shift-JIS is readable in place.

## Where the text is
From a Shift-JIS run scan (4+ characters, a third or more kana). It misses kanji-only names, short strings and drawn text.

| Source | Runs | Notes |
|---|---|---|
| EXE | 26 | names from 0x5E360, 12-byte records padded with fullwidth spaces (マックス, キット, リキ...); メモリーカード at 0x5E3E0 |
| entry 1425 | 147 | menu overlay: ストーリーモード 0x85C4, どれにする 0x7A88, advice lines from 0x6FB4 as fixed 33-byte rows (16 characters + 1 byte), `%s` formats from 0x8C |
| entry 1429 | 723 | main overlay: item messages from 0x6E4, item texts from about 0x5B820, last run 0x62A54 |
| entry 1432 | 12 | code overlay; the first hit decodes as nonsense, **guess:** false positives |

Entries 1424-1432 look like code overlays (MIPS code or 0x8014xxxx pointers at the start). Their load addresses are not
worked out yet.

## Open for phase 1
- The scrolling music-box intro (忘れてはいませんか？...) is **not** Shift-JIS in the EXE or any DATAFILE entry (searched for
  its first line). **Guess:** drawn as an image. Find its source; it needs an English redraw.
- Story dialogue: how much of it is in entry 1429, and whether voiced movies carry more.
- Font: the menu text looks like a 16-pixel kanji font. **Guess:** the BIOS font (look for `Krom2RawAdd`, B0:51) or a copy in DATAFILE.
- Earlier patches and tools: no search done yet.
