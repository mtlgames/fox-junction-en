# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [disc.md](disc.md) | disc files, DATAFILE.DAT index, overlay load addresses, free space, prior work | verified except free space |
| [text.md](text.md) | encoding, controls, font and printers, text ranges, records, message tables and pointers | verified |
| [markers.md](markers.md) | Latin renderer, substitution sizes, window measurements and marker routes | phase 5 |
| [movie.md](movie.md) | movie player hooks, run-time subtitles and credits, name entry code | verified |
| [flow.md](flow.md) | boot and main loop, state bytes, warps, menu and stage text renderers | verified |
| [graphics.md](graphics.md) | compressed TIM format, graphics-text survey, movies, English redraws | decoder and encoder verified; redraws not yet seen in game |
