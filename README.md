# Metal Saga: Season of Steel English translation

Unofficial English fan translation of **Metal Saga: Hagane no Kisetsu** (Nintendo DS, Success, 2006): the source text and tools
that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching your save or a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Story and dialogue | Translated |
| Menus, items, skills, monsters, battle messages, help | Translated |
| Title logo, signs, buttons and other lettering in pictures | Translated (176 pictures redrawn) |
| Name keyboard | English pages (capitals and small letters); hiragana and katakana pages kept |
| Staff roll | Translated; names romanized by their usual reading |

Known issues: see [Issues](../../issues). Tested in DeSmuME; not yet tried on a real DS.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `gfx/en/` | The redrawn pictures. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, test in an emulator, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/patch/README.md` | The README that goes with the patch. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game, No-Intro name `Metal Saga - Hagane no Kisetsu (Japan)`:

| Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|
| 67,108,864 bytes | `09D9E5F1` | `f35e83a96ea7a4214b624da30bf33ea6` | `fb491cc901f0ece32fe3dcc47d18b24ad50b2908` |

```sh
git clone https://github.com/mtlgames/metal-saga-hagane-no-kisetsu-en
cd metal-saga-hagane-no-kisetsu-en
pip install ndspy pytest numpy pillow keystone-engine capstone
# copy your dump to: rom/Metal Saga - Hagane no Kisetsu (Japan).nds
#   (the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/metalsaga_en.nds
python -X utf8 tools/check.py                          # tests + text lint
```

The emulator checks and `tools/release.py` also need the [translate-retro-game](https://github.com/mtlgames/translate-retro-game) skill (`tools/skill.py`).

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Success's and is included only so
the translation can be checked against it. Metal Saga is (c) Success and Crea-Tech; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
