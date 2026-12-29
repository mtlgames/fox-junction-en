Fox Junction (PlayStation, SLPS-01355) - English Translation Patch v{VERSION}
===========================================================================

Unofficial English fan translation of Fox Junction (TRIPS / Ancient, 1998,
PlayStation, Japan, SLPS-01355). This archive contains only an xdelta3 patch
and this README; no game data or pre-patched disc images are included.


TRANSLATION STATUS
------------------
- Dialogue & story (Tiz, message drums, battle & stage messages): Translated
- Menus, items, Palmata parts, options, rankings, memory card:    Translated
- Title screen, intro scroll, stage title cards, signboards:      Translated
- Name entry (10-letter English grid: A-Z, a-z, 0-9, symbols):    Translated
- Voiced FMVs (M1, M2, M3):                                       English subtitles
- Ending staff credits:                                           English
- Sung theme-song & karaoke lyrics:                               Not subtitled
                                                                  (none shown in JP)


REQUIRED BASE DISC
------------------
Redump: Fox Junction (Japan) (SLPS-01355)
        http://redump.org/discs/quicksearch/SLPS-01355/

Single-track MODE2/2352 binary image (Fox Junction (Japan).bin):
  Base:    {BASE}
           MD5 553c69246dbe342cb4ba64e1a32456a9
  Patched: {PATCHED}


HOW TO APPLY THE PATCH
----------------------
Use xdelta3 (https://github.com/jmacd/xdelta/releases) or Delta Patcher
(https://github.com/marco-calautti/DeltaPatcher) against your clean Japanese
.bin image:

  xdelta3 -d -B 617646960 -s "Fox Junction (Japan).bin" FoxJunction_EN_v{VERSION}.xdelta foxjunction_en.bin

Then create a .cue file beside foxjunction_en.bin with these three lines:

  FILE "foxjunction_en.bin" BINARY
    TRACK 01 MODE2/2352
      INDEX 01 00:00:00

Boot the .cue file from a COLD BOOT (do not load savestates created on the
Japanese disc or older patch versions).


TESTED EMULATOR
---------------
Tested in PCSX-Redux (QA fork qa-3) with a Japanese PS1 BIOS (SCPH-5500).


KNOWN ISSUES
------------
- Real PlayStation hardware has not been tested; runtime subtitle and credit
  overlay rendering adds CPU work during credit fades and strip wipes.
- Existing Japanese memory card saves keep their original Japanese surname
  until renamed on the Memory Card screen.
- Twenty staff names in the ending credits have no published reading and use
  standard readings (listed in docs/polish.md in the source repository).
- The original game's unused sound test and demo leftover strings are
  unreachable in normal play.


CREDITS & LICENCE
-----------------
- Original game: (c) TRIPS / Ancient (1998). Unofficial fan translation; not
  affiliated with TRIPS. Do not distribute pre-patched ROMs or disc images.
- Name references: Cargodin (DoushiUH*OH Translations), 2022 story guide.
- Fonts: Crimson Text & Fira Sans Condensed (SIL OFL 1.1); paired 8px pixel
  font (MIT).
- Source & bug reports: https://github.com/mtlgames/fox-junction-en
- Translation and tooling: MIT Licence. Made with extensive AI assistance
  (Claude by Anthropic, Codex by OpenAI, Gemini by Google). Corrections are
  very welcome.
