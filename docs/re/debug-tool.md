# Debug tool (tools/debug/)

Reaches any scene from a cold boot. It writes code to RAM at boot, so the ROM never changes and nothing has to be switched
off for a release. How the game works underneath: [scene-script.md](scene-script.md).

| To | Run |
|---|---|
| prove everything (about 4 minutes) | `python -X utf8 tools/debug/regen.py` |
| see one scene | `emu.py ROM --out work/qa/x --script tools/debug/warp.lua --var "SCENE='shop_list'" --frames 1200 --sheet` |
| see any room, or start its script at a word | `SCENE='t00suto09'`, `SCENE='t00suto09:3409'` (words from `tools/pys.py`) |
| see many scenes, and what each drew where | `python -X utf8 tools/tour.py "shop_.*" --sheet ".*"`, or `--routes FILE` for touches after a scene |
| look at all proof shots | `python -X utf8 tools/debug/proofs.py [REGEX]` -> `work/qa/proofs/` |
| see any string in the dialogue box | `python -X utf8 tools/debug/viewer.py --match t00suto05` (or ids; `--sample N`) |
| see a string as an answer, or in the battle log | the same with `--box choice` or `--box battle` |
| see every string and screen of the build, for a review | `python -X utf8 tools/qa.py` (its header lists the steps) |
| read or edit a save | `python -X utf8 tools/debug/save.py show FILE`, `.. set IN OUT gold=5 hero.name=ABC item.5=9 flag.10=1` |

`warp.lua` options (`--var`): GOD, WIN, LOSE, NOENC, RICH, FULL, COND (three ailments), RIDE=N, PRESS="route", WAIT=N, LOGFILES, AUTO (plays the script on by itself), WIDE (longest
names, highest numbers), FLAGS={n,..}, AILMENTS={a,b,c}, PARTY={n,..}, LOOK=N (every enemy looks like monster N; its header says what
each does). There is no fast mode: the emulator already runs headless at several times real speed.

## Human QA: the user plays

`python -X utf8 tools/playtext.py` writes `build/strings.tsv`; then, as a background task (skill `references/human-qa.md`):

```
python -X utf8 "$(python tools/skill.py)/scripts/humanqa.py" serve --orca --rom build/metalsaga_en.nds --strings build/strings.tsv \
    --play-arg=--strings=build/strings.tsv --play-arg=--hook=tools/probes/playtext.lua --play-arg=--text-convert=tools/playtext.py:convert
```

`tools/probes/playtext.lua` logs the text the game shows and `tools/playtext.py` names its ids. Lists built from names (who drinks at the
bar) have none. The hook works under the JIT and the interpreter; `warp.lua` scenes fail with `--debugger`, so test hooks there without it.

## Playtests: chapters with their story flags

`docs/playtester-brief.md` tells a playtester how; these are for whoever runs the round.

| To | Run |
|---|---|
| start a session in a chapter (40 starts), or in any room | `python -X utf8 tools/debug/chapters.py start NAME_or_ROOM SESSION [--need FLAG..] [--party N] [--ride N] [--door N]` |
| play one event from its first line | the same with `--at WORD`, the last number of `ROOM:0:WORD` in a guide |
| write a chapter's guide (its events, flags and first lines) | `python -X utf8 tools/debug/chapters.py guide N` |
| prove that every start works | `python -X utf8 tools/debug/chapters.py check` (copies the build to `work/playtest/rc.nds` first) |
| see a reported step on the Japanese ROM | `python -X utf8 tools/debug/chapters.py original SESSION STEP` -> `pair.png` (English left) and 50 pictures of the step |
| ask which flags an event needs, or who uses a flag | `python -X utf8 tools/debug/story.py need FLAG`, `uses FLAG`, `events REGEX` |
| read every answer list with its question | `python -X utf8 tools/answers.py OUTDIR --parts 6` |
| find messages that run into each other | `python -X utf8 tools/joins.py` |

The game is played on from a start with the skill's `play.py`. `cheat.lua` holds GOD, WIN and NOENC for a whole session. A jump that
freezes usually lacks a person the scene moves: the flags that place people are at the top of the room's script. Marion joins only a hero
with a living companion. Baby Noah can't be beaten with WIN on: every hit heals him, in the original too.

## Files

- `scenes.py`: the scene list and the only place to edit it. It writes `scene_list.lua` and `scenes.tsv`; `tests/test_debug.py`
  fails when they are stale or a scene file has no scene.
- `stub.py` -> `stub.lua`: the RAM code (hooks on the title call, the script step, the mode dispatch and the file opener).
- `warp.lua`: sets up the save data, starts the scene, and holds a proof byte (0x023F9420) at 1 while the scene is really there:
  right mode, right room, and the screen's own file opened, or the script waiting for the right kind of input, or a menu
  on top of a paused room.
- `viewer.py` + `viewer.lua` (dialogue window, answers) + `battleview.lua` (battle log), `save.py` (its case `case_clear` is a finished game) + `save_layout.json`, `proofs.py`, `regen.py`.

## What the 573 scenes cover

Title, file select, name entry (4 keyboards), naming a vehicle, the 23 pictures with text (`picture_103` is `bst_103`), opening, save list, world map with its 11 talks, both endings and credits; the field
menu's 7 entries on foot and driving; every vending machine, computer, poster and jukebox the scripts use; shop, bar, inn,
garage, tank design, storage, rental and restaurant screens; both minigames; the 85 scripted battles; battle commands on foot and driving,
escape, win, level up, defeat, revival; each of the 290 rooms.

## Limits

- A room is entered with a new game's story flags, so later events need their flags (`flags = {..}` in a scene) or a start
  word (`at`). The strings themselves all show in the viewer.
- A start word after the choice of an item leaves `$i` unset (item 0): the game then prints whatever lies before its name table, in the
  original too. Set the item first (statement 0x11, see `storage_count`).
- Battle messages show with `--box battle` only, names filled in with the longest ones. In the dialogue window `$` codes for names and
  numbers show whatever the game holds at that moment.
- Random encounter groups (as opposed to scripted battles) have no scenes. NOENC works in rooms, not on the world map.
- The proof byte says the right screen is open, not that it looks right: after a change, look at the sheets `proofs.py` makes.
