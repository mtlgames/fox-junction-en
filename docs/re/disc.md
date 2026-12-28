# Disc, archives, memory map

Reproduce with `python -X utf8 tools/re_scan.py --split work/datafile`; `tools/check_recon.py` re-proves the claims
marked verified here and in text.md / graphics.md.

## Files (dumpsxiso 2.30 -> `work/disc/tree/`)
| File | Size | What |
|---|---|---|
| `SLPS_013.55` | 430080 | PS-X EXE, loads at 0x80010000, size 0x68800, entry 0x8001DE30, so RAM = file offset + 0x8000F800 (**verified**: header) |
| `DATAFILE.DAT` | 49358848 | main archive, 1433 entries (below) |
| `TIM.PAK` | 203456256 | two STR movies, 2336-byte sectors (**verified**: decoded) |
| `M1.STR`, `M2.STR`, `GEARS.STR` | - | STR movies (**verified**) |
| `ENDING.STR` | 20971520 | all zeros, referenced nowhere (**verified**); looks like padding |
| `VOICE.DAT`, `BGMALL.XA` | - | XA audio |

## Disc rebuild (verified)

`python -X utf8 tools/build.py --identity` verifies the BIN against `rom.sha1`, unpacks the single track
in a fresh `work/disc-*/` directory and repacks it with mkpsxiso 2.30. All 262,605 raw sectors match byte
for byte. Keep the generated layout, including the mixed sectors, data-mode `ENDING.STR` and final 150
dummy sectors. The cue points to the new BIN and retains track 01 MODE2/2352 at 00:00:00.

Apply future changes to the staged `tree/` before packing in normal builds only. The persistent
`work/disc/` tree is for analysis. The identity check runs through `tests/test_rom.py` and leaves
`build/` alone.

## DATAFILE.DAT index (verified)
u16 pairs (start sector, sector count) right after the string `\DATAFILE.DAT;1` in the EXE; 2048-byte sectors. The
1433 pairs are contiguous and cover all 24101 sectors. The table ends at EXE offset 0x3C00. A grown entry means
rewriting the table; u16 start sectors limit the file to 65535 sectors.

## Code overlays (verified: RAM dumps at cold boot, menu and stage 1)
| Entry | Base | When |
|---|---|---|
| 1425 | 0x80141418 | main menu (Tiz's room) |
| 1429 | 0x80141418 | in a stage |
| 1427 | 0x80141418 | intro (title-screen image data) |
| 1426 | 0x801BA4A8 | intro and menu code; also holds the intro scroll image |
| 1430 | 0x801BA4A8 | stage code |
| 1428, 1431, 1432 | 0x80141418 / 0x801BA4A8 (1431 seen at boot, partly), 1432 not seen | boot logo, movie list, results screen (**guess** from their strings) |

Entry 1429 is 0x79800 bytes, which ends at 0x801BAC18, past 0x801BA4A8: its zero tail overlaps the second slot.

## Free space (candidates only: trap-test before use)
- RAM never written in 44 dumps (boot to stage 1): 0x801D3800-0x801FFB00 (0x2C300 bytes, check the stack),
  0x800B7F00 and 0x800D7F00 (0x1BC00 each), 0x80083A00 (0xA200), 0x800AA400 (0x9700). A tour this short says little:
  the heap and later stages may use any of it.
- Disc: the EXE has a 0x11000 zero run at file 0x4A390 (**guess**: likely a buffer in use); overlay zero tails 1426
  0x11521 from 0x82DF, 1429 0x9308 from 0x704F8, 1430 0x94B1 from 0x6B4F (**guess**: BSS). Safer: grow a DATAFILE
  entry or add one.

## Prior work (searched 2026-12-29)
- No released English patch, and no tool or format notes, for SLPS-01355.
- Cargodin (DoushiUH★OH Translations) published a fan script translation, "Fox Junction (PSX) Translated Story Guide",
  2022-12-11: https://doushiuhohtranslations.wordpress.com/2022/12/11/fox-junction-psx-translated-story-guide/
  A romhacking.net thread says the patch project was waiting for a hacker (not readable from here: 403). Use the guide
  only for name spellings (D2: earlier fan patch before Hepburn): Cage (ケイジ), Tiz, J.B. Landseeker, Li-Li, Silka
  (シルカ), Pal Mata (パルマータ). Do not copy its translation.
