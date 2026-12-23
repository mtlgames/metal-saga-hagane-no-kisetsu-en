# Text: encoding, containers, pointers, codes

Readers for every container: `tools/textfiles.py` (`tests/test_recon.py` runs them over the whole ROM).

## script/

`tools/script.py dump` writes every string of these containers to `script/*.json` (`scenes/`, `item_scripts/`,
`skill_scripts/`, `arm9.json` and one file per table); `build.py` writes them back, English where there is any. A later
dump keeps the English and any other field. Ids are in the script's docstring. How each container takes longer text:

| Container | Longer English |
|---|---|
| scenes, name tables | grows freely (tables: 64 KB in all) |
| place names | move to the end of `fld.bin`, zone data stays put |
| item and skill scripts | grows freely; a line can't be empty or start with `$` or `\` |
| item and skill help | grows freely (a table of offsets replaces the records) |
| ARM9 | moves to a new RAM block; only the strings in `script.SAVED` and `textfiles.FIXED` have a most (engine.md) |

Battle messages show their codes as `[target]`, `[nl]`, `[shots:FF]`; the names are in `CODES`.

## Encoding

**verified** (marker test, below; strings on screen match `drawlog.lua`): plain Shift-JIS (cp932), NUL-terminated, no
compression anywhere. ASCII 0x20-0x7E is drawn half-width (6 px); every other character is 12 px.

## Containers and text ranges

**verified** (`tests/test_recon.py`: every file parses, and no other file holds Japanese). Loaded by name from ARM9.

| Container | Files | Strings | With Japanese | Bytes of those | Pointer format |
|---|---|---|---|---|---|
| `/map/dungeon/*.pys` scene scripts | 291 | 12658 | 7183 | 498612 | absolute u32 file offsets |
| ARM9 0xD4000-0x10AA00 | 1 | 2127 | 2127 | 33568 | absolute u32 RAM addresses |
| `/itemdata/itemguid.bin` item help | 1 | 1456 | 982 | 65890 | none: fixed 128-byte records |
| `/itemdata/skill/techguid.bin` skill help | 1 | 46 | 46 | 3478 | none: fixed 128-byte records |
| `/itemdata/human/H_ITEM_NAME.BIN` | 1 | 550 | 550 | 7308 | u16 offsets from the file start |
| `/itemdata/tank/T_ITEM_NAME.BIN` | 1 | 432 | 432 | 6150 | u16 offsets |
| `/monster/MON_NAME.bin` | 1 | 272 | 272 | 3270 | u16 offsets, some shared |
| `/itemdata/skill/APPLINAME.bin` | 1 | 44 | 43 | 572 | u16 offsets |
| `/itemdata/area/ATTACKAREA.bin` | 1 | 22 | 21 | 161 | u16 offsets |
| `/itemdata/tank/CHASSISSKILLS.bin` | 1 | 6 | 5 | 48 | u16 offsets |
| `/map/world/fld.bin` place names | 1 | 89 | 89 | 948 | u32 file offsets, some shared |
| `/itemdata/script/*.bin` | 151 | 987 lines | 423 | 7524 | none: CRLF text lines |
| `/itemdata/skill/script/*.bin` | 33 | 142 lines | 58 | 1179 | none: CRLF text lines |
| ROM header banner, 6 titles | - | 6 | 6 | - | fixed 0x100-byte UTF-16 slots |

- `/combat/text/Txcommand.bin` (873 bytes) holds Japanese but no ARM9 string names it, and it has placeholders
  (MonMame, ItemName). **guess**: unused leftover; leave it alone.
- Item, skill and battle scripts: `$Command args` lines, `\ comment` lines (Japanese there is never shown), other lines are
  text with `#v` (wait), `#SEL_ITEM`, `#TRG_NAME`, `#TRG_NUM`, `#TEMP`, `#MAIN_CHAR`. **guess** for each code's
  meaning (from the names); the format itself is plain to read.

### Scene script (`.pys`)

Header, seven u32: 0, function count, function table (0x1C), 0, a code offset or 0, string count, string table. Both tables
hold absolute file offsets; code is 32-bit words; strings follow the string table.

- **verified**: string N (from 1) is fetched as `table[N-1]` by 0x02057278. A string moved to the end of its file and
  made longer shows in full, so strings can grow and move freely; the code never moves.
- `t01deki04`, `t01deki05`, `t02toro13` store strings out of table order; `t03fura12`, `t03fura14`, `t04sabu02`, `t08sant09` have
  none. 5,468 strings are empty.
- Script VM: loop 0x02055FEC, statements 0x020518F4 (98 cases, 0 = message), values 0x0205312C, commands 0x0204FFFC.

### ARM9 strings

- **verified**: `最初からはじめる` drawn from another address after only its pointer (0x02102080) changed.
- **verified** (`script.py --check`): the area is cut at every pointer target, and each piece is text, a battle message, ASCII
  or data; no Japanese is left in the data. The equipment labels are one table of eight
  16-byte slots at 0x020E9314 (ぶき１ to ぶき４, あたま：, からだ：, う で ：, あ し ：), read as base + 16 x n; only some have a pointer.
- 0x020D4834 holds the save file's signature `SDSm` with no NUL, right before the string ポチ. Never write over it.
- Some numbers look like pointers into the middle of a string (0x020E0000, 0x020E0214, 0x02102001): don't relocate them.
- Name-entry keyboard of the original (the English one: `engine.md`): key codes at 0x020D90E4 (data), four pages of characters at 0x020D91FC, 0x020D9264, 0x020D92CC,
  0x020D9334 (reached through 0x020D9144), 5 name slots on screen.
- ASCII the player may see is not in `script/`, being English already: `HP`, `EXP`, ` [ON]`, ` [OFF]`, `COIN:%d`, `REPLAY`,
  `GET %d`, `NO GET`, `LV.%2d`, `Lv %d`, `Get It !`, `No Track`, `(EMPTY)`, `The Season of Steel`.

## Control codes

**Window text** (scene scripts and most messages), expanded by 0x0207AE90. Verified in the emulator: `\n`, `$k`, `$p`;
the rest **guess** from the code that handles them.

| Code | Meaning | Uses in scenes |
|---|---|---|
| `\n` | next line | |
| `$k` | wait for a touch, then go on where the text stopped (no page clear) | 7652 |
| `$d` | clear the page | 2359 |
| `$p` / `$P` / `$h` | current character / party member N / character by state | 227 / 95 / 132 |
| `$i` | item name | 541 |
| `$n` / `$N` | number / number as n.nn | 384 / 38 |
| `$S` | string argument | 62 |
| `$t` `$T` `$a` `$A` `$R` `$w` `$m` `$I` `$D` `$s` | other names and values | 49 26 24 13 24 22 14 4 1 0 |

One string has `$dSS`: `$d`, then literal text.

**Draw codes** (0x020309AC, at draw time): `$$` a dollar sign, `$c<x>` colour, `$r` end or return, `$n`/`$N` number. The
window's expander knows no `$$` and drops both, so English text can't show a dollar sign (`tools/textfit.py` refuses it).

**Battle messages** (ARM9, expanded by 0x0209EEB4; decoded from its code): a stream of tokens. A token is a code below
or a text run ending in NUL; a NUL where a token should start ends the message. Never read these as one C string.

| Code | Meaning |
|---|---|
| 01 | monster name |
| 02 | party member's name |
| 03 | target or actor: party member, vehicle or monster |
| 04 | weapon or item used |
| 05, 06 | nothing |
| 07 | item name |
| 08 n / 09 n / 0B n | equipped weapon n: name / shots left / a second count (FF = the current one) |
| 0A | next line |
| 0C n | skill name (FF = from the argument) |
| FF 01 | number |

Arguments are taken from one list in the order the codes appear, so **English can't reorder two arguments** without a code
patch.

## Boxes and limits

These are the original game's limits. The English build's are in [engine.md](engine.md) and `docs/boxes.tsv`.

- **Dialogue window**: 240 px a line = 40 half-width characters (verified: 40 fit exactly), 3 lines a page as written in Japanese. The typewriter
  0x0207D218 wraps by character, not by word, so the build must place line breaks.
- **Dialogue buffer**: the expanded message goes to a fixed 0x400-byte buffer (window+0x28). The longest Japanese string is
  already 848 bytes, so long English messages need splitting or a bigger buffer. **guess** (from code, no overflow
  tried).
- **Messages join**: a message goes on where the last one stopped, on the same line, until the box closes (statement 1), the event ends (statement 6)
  or a text starts with `$d`. Japanese needs nothing between two sentences, English does: the first messages of such pairs stand in
  `script/seams.txt` and must end with a line break (lint). `python -X utf8 tools/joins.py --write` makes the list from the scripts' paths.
- **Choice and centred boxes** (0x0207CDB4): 0x400-byte heap buffer, 256 px wide, about 6-7 lines (guess).
- **Battle log** (0x0209F52C): a hard cut every 40 bytes, 0x30 line slots of 0x50 bytes; one message expands into a 0x100-byte
  stack buffer (guess: overflow untested).
- **Item and skill help**: 127 bytes a record, 3 lines of 20 full-width characters; the longest are 108 and 122 bytes.
  English needs bigger records (the reader's `<< 7` must change) or a relocated table.

## Free space

- **ROM**: 0x3B09028 of 0x4000000 used; 5,205,976 bytes free at the cart's end. `tools/ndsimage.py` lets any file and
  ARM9 grow (`tests/test_build.py`).
- **ARM9**: ends 0x0210AD98, autoload table at the end, BSS 0x0210AA00-0x02188320, so appended code or text would
  land in BSS. **guess**: relocated strings go in a new file loaded to the heap, or over strings that shrank.
- **RAM**: heap from 0x02188320 to 0x023E0000 (about 2.3 MB); how much is spare in play is unmeasured.
- Scene files, tables and guides load whole by file size, so their free space is the heap.

## How it was proven

`work/qa/ptrtest.nds` (throwaway): string 19 of `t00suto00.pys` moved to the file's end as English, plus the ARM9 pointer above.
Cold boot, new game: file screen reads "New game", the first dialogue shows the new text over two `$k` stops. Runs log every
drawn and expanded string through `tools/probes/drawlog.lua` (print with `tools/drawlog.py`).
