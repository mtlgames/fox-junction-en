# Fox Junction English translation

Unofficial English fan translation of **Fox Junction** (PlayStation, TRIPS, 1998, SLPS-01355): the source text and
tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a memory
card save (`.mcd`) or savestate helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue & story (Tiz, message drums, battle & stage messages) | Translated |
| Menus, items, Palmata parts, options, rankings, memory card prompts | Translated |
| Title screen, intro scroll, stage title cards, stage signboards | Translated (katakana ribbon under English logo removed) |
| Name entry | Translated (10-letter English grid: A-Z, a-z, 0-9, symbols) |
| Voiced FMVs & ending credits | English subtitles for all spoken lines; ending staff credits in English. Sung theme-song and karaoke lyrics are not subtitled (none shown in Japanese either). |

**Tested in:** PCSX-Redux (QA fork `qa-3`) with Japanese BIOS (`SCPH-5500`). Always start from a cold boot; savestates
from the Japanese disc or an earlier patch version carry old RAM/VRAM and will misbehave.

**Known issues:**
- Real PlayStation hardware has not been tested; runtime subtitle and credit rendering during FMVs adds CPU work during
  credit fades and strip wipes.
- Existing Japanese memory card saves keep their original Japanese surname until renamed via the Memory Card menu.
- Twenty staff names in the ending credits have no published romanization and use standard readings (see `docs/polish.md`).
- See [Issues](../../issues) for any later reports.

## Supported base disc

Redump entry: [Fox Junction (Japan) (SLPS-01355)](http://redump.org/discs/quicksearch/SLPS-01355/)

- File: `Fox Junction (Japan).bin` (single-track MODE2/2352) + `.cue`
- Size: `617,646,960` bytes
- CRC32: `85F76F97`
- MD5: `553c69246dbe342cb4ba64e1a32456a9`
- SHA-1: `4e708569278b74b71fb712f5e32456fa8150570f`

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, tour, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/fox-junction-en
cd fox-junction-en
# copy your dump to: rom/Fox Junction (Japan).bin and rom/Fox Junction (Japan).cue
#   (.bin: 617,646,960 bytes, SHA-1 4e708569278b74b71fb712f5e32456fa8150570f; see rom.sha1)
python -X utf8 tools/build.py                          # -> build/foxjunction_en.bin + .cue
python -X utf8 tools/check.py                          # developer checks: tests, text lint, the built disc
```

## Credits

- **Original game:** TRIPS / Ancient (1998).
- **Name references:** Cargodin (DoushiUH★OH Translations) for the 2022 *Fox Junction (PSX) Translated Story Guide*,
  consulted for character and term romanizations.
- **Fonts:** Crimson Text and Fira Sans Condensed (Google Fonts, SIL OFL 1.1; see `docs/fonts.md`); paired 8px pixel
  font drawn for this project (MIT).

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is TRIPS's and is included only so
the translation can be checked against it. Fox Junction is (c) TRIPS; this project is not affiliated with them.
Unofficial patch; do not share pre-patched ROMs or disc images.

The translation was made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, Gemini by Google).
Corrections are very welcome.
