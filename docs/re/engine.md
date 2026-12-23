# The English text engine

`tools/engine/`: `engine.s` (ARM patches, assembled by `tools/asm.py`), `latin.txt` (glyphs), `__init__.py` (font, string
relocation, stack frames). `tools/script.py insert` applies all of it to every build that isn't `--identity`.
Everything here is **verified** in the emulator unless marked guess: marker build, `tools/boxcheck.py`, `tests/test_engine.py`.

## Font

Decision: proportional, in the game's own 12 x 12 font file (`/system/1212.bin`). Letters are 3 to 7 px and average about 5,
digits 6. Japanese keeps its 12 px cells, so an untranslated string still reads.

- Glyph of a single byte = byte - 0x20; its advance sits in the second byte of the glyph's first row (unused filler before).
- 0x20 stays 6 px, because the game pads numbers with it. English text uses byte **0xA0**, 3 px; `engine.text()` swaps it in.
  Python's cp932 shows 0xA0 as U+F8F0.
- `“ ” ’ — … é` sit on half-width kana cells the game never uses (0xA1..0xA6).
- **Narrow letters** (`tools/engine/narrow.txt`, about 4 px each): A-Z, a-z, `/` and `→` a second time, on the kana cells 0xA7..0xDC. The
  script never contains them: `textlayout.layout()` puts them into a one-line box when the normal letters don't fit and these do, and
  always on the compare panels. In logs `engine.plain()` turns them back. Half-width kana can't be drawn any more.

## Text that wraps

| Where | Breaks lines | The build adds (`tools/textlayout.py`) |
|---|---|---|
| dialogue window (0x0207D218) | the engine, between words, at 232 px (222 beside the page arrow) | nothing |
| battle log (0x0209F52C) | the engine, between words, 244 px, 78 bytes a line | nothing |
| menus' message box (0x02091280) | nobody: runs on at the edge, mid-word | line breaks at 222 px |
| a line of an item or skill script (0x020CA000) | nobody | nothing: one line each, `textfit.py` refuses longer ones (222 px, 127 bytes filled in) |
| arcade machines (0x020A3920, 0x020A8440, 0x020A8908, 0x020A9E18, 0x020AA0D0) | nobody | line breaks at 240 px |
| item and skill help (0x020B55E0) | nobody | line breaks at 240 px, 3 lines |
| choices (0x0207CDB4) | the box grows with its text | nothing |

**The window stops by itself.** The original scrolled a fourth line in without a pause. Now `page_check` counts how far the
text may scroll before a line leaves that the player hasn't been asked to read; then it puts a `$k` (byte 2) before the next
character. `$k`, `$d` and a touch start the count again. This also covers messages the game joins in one window
(0x0207AE3C appends without clearing). So English needs no `$k` for length, only where the drama wants one.

**Buffer:** 0x1000 bytes (was 0x400) at the end of the window's struct. `append_text` drops what is typed already before it
adds more, and the expander stops at the window's end instead of after 0x400 bytes read. Tried: 3,700 bytes in one message,
every letter typed, never more than 3 lines a page; 5,300 bytes joined are cut, nothing breaks. `boxcheck.py` runs two scenes
that join messages (`message_joined`, `message_late`, text in `tools/routes/stops.json`) and compares every letter typed.
The dialogue types two letters a frame.

**Battle messages** end in two NULs: `encode_battle` writes one after each text run, a message without codes needs both
from `english_arm9`. Their codes take values from a list in order, so English must keep the Japanese order (`textfit.py`).

## Where strings live

- ARM9 strings with English move to a new autoload block at 0x02188320, below the heap, at most 0x20000 bytes. Every word in
  the ARM9 that points at the old string is changed. The game ran with the whole 0x20000 taken (`build.py --reserve 0x20000`:
  world map, computer, tank shop, battle items); the marker build uses 0x12220.
- 19 loops copied a string by a fixed length; they copy to the NUL now (`_copy_loops`).
- 20 functions build a line in a small stack buffer: their frames are 0x40 bytes bigger (`FRAMES`).
- Help files: a table of offsets, then the strings, any length (was 128-byte records).
- **Still fixed:** `script.SAVED` lists the strings copied into save data or work areas, with their most bytes. The build and
  `tools/textfit.py` refuse longer ones. Eight equipment labels (`textfiles.FIXED`: Weapon 1 to 4, Head to Feet) are 16-byte slots
  that the game reaches as base + 16 x n (0x0208A590), so they never move. The item's name starts where the label ends: the
  labels are padded with spaces to one width.
- The compare panels' label, old and new value columns stand further apart than in the original (`COLUMNS` in `__init__.py`).
- The item help's canvas is declared 44 rows high (was 192, past the end of its memory: a fourth line garbled the portraits).

## Boxes

`tools/textgroups.py` gives every string its box: scene strings by the statement that shows them, tables by file, ARM9
strings by the function or table that points at them. `docs/boxes.tsv` has each box's room in px and lines, with a shot of the
marker build in `docs/boxes/`. Room was measured from the Japanese layout (x of the text, x of what comes after it).

- `python -X utf8 tools/boxcheck.py`: builds the marker ROM, visits the screens in `tools/routes/boxes.tsv` and checks that
  each group's strings show up on the screen its shot is of. `--shots` renews the pictures.
- `python -X utf8 tools/textfit.py [ID..]`: does each English string fit: px, lines, bytes, `%` formats. Variables count at
  their widest (name 62 px, vehicle 84, item 118, number 48).
- `python -X utf8 tools/build.py --marker`: every string shows its tag and a ruler of 6 px digits. `tools/marker.py TAG` names it.
- `python -X utf8 tools/tour.py REGEX`: visits scenes and lists what they drew, with positions. `--sheet` makes contact sheets.
- `tools/bisect_text.py`: finds the string that breaks a scene.

Two boxes are measured with another group's string in them, because their own couldn't be brought up: `price` (damage words in
the repair list) and `vending` (the prize line).

**Columns.** Digits are 6 px with their free pixel column at the right. Blanks: 0xA0 is 3 px, 0x20 6 px (U+2007 in `latin` text, for number
columns), 0x7F 1 px and 0xDD 4 px, which `textlayout.column()` uses to start the second column of a line at one place whatever
the label's width (`COLUMN`: equipment slots, tank stats, drill holes). An amount keeps its unit: `engine.text()` puts 3 px of 0x7F between a
number and G, t or tons, where no line breaks. `drink_pad` lines up the prices of the bar's drinks.

**Answer boxes** (0x0207CDB4) are as wide as their longest line in tiles. A box 18 to 20 tiles wide hung over by a sliver of the next screen
block, so `choice_width` makes it 21. `tools/qa.py ink` measures every answer box and centred text.

**Titles that were English already** (three in the jukebox) aren't in `script/`; `script.JUKEBOX` stores them again, so they get the narrow space too.

## Touch

`vram_copy` (0x02007E58) replaces the SDK's DMA copy to video memory. It sends 4 KB at a time and starts none on lines 259 to 262, 0 and 1.

- **Why:** in the first English build no computer on a map took a touch in DeSmuME, so no password could be typed and the game couldn't be finished. The ARM7
  reads the pen by a timer that it sets for line 0 of the next frame. DeSmuME stops both processors while a DMA runs. The text layer of a
  computer is one copy of 48 KB; the English text is drawn faster than the Japanese, so that copy ran from line 253 to line 13. The timer
  passed its moment, was never set again, and the pen was dead until the screen closed.
- Measured in DeSmuME only. A real console stops only the processor that started the copy, so it probably never had the fault; the smaller
  copies do no harm there. The piece size alone doesn't cure it, keeping off line 0 does.
- `tools/probes/drawlog.lua` logs `PEN DEAD` when the ARM7 writes no pen reading for 60 frames, and `tools/tour.py` fails that scene.

## A wait on unset memory (Hellhole's key slot)

`win_answer` (0x0207DCA8, in the window's constructor) sets the answer of a list (+0x478) to 0 in a new window; the original leaves it unset.

- **Why:** d13heru05 opens the item list (statement 0x1F) and then waits with `yield 0x9`, "a list was answered", which passes when the
  window has been open (+0xE >= 15) and +0x478 isn't -1. No other script pairs the two (the rest use `yield 0x5`). In the Japanese ROM that memory happened to
  hold 0x11FFFFFF, in ours, where the heap starts elsewhere, 0xFFFFFFFF: the game waited for good and couldn't be finished.
- Moving the heap can wake other reads of unset memory. A freeze that only our build has: compare the memory the wait reads in both ROMs.
- Suite "flow" plays it (`key_slot`). It must start at the question (word 521): from word 563 no window has been open and both ROMs stall.

## For the translation

- Tight boxes: `file_time` 33 px, `compare` 34, `arcade_choice` 42, `status_label` and `tank_stat` 46, `equip_slot` 58. Item names 106 px,
  tank parts 118, monsters 104, people 62 px and 10 bytes, vehicles 84 px and 15 bytes, songs 35 bytes.
- 56 strings stay as they are: the computer's keys and passwords (the game compares them with what the player types), the name
  keyboard and the title's copyright line. Those with Japanese letters are listed with a reason in `script/keep_jp.txt`; lint fails on
  any other.

## Name keyboard (0x02057A94(name, slots, vehicle?, prompt, ..), callers 0x02058CE8 vehicle, 0x02058DA4 hero)

- Pages come from the table at 0x020D9144: ABC, abc (both in the new RAM block), hiragana, katakana. The tab pictures are
  `nme_obj01` cells 6 to 13, in the same order. The kanji page is still in the ROM, but no tab opens it.
- The original stored two bytes a letter. `kb_type` turns letters, digits and most symbols into single bytes, `_` and the empty
  keys into the English space. A slot is one byte, 8 px wide; kana and ☆ take two.
- A key that doesn't fit replaces the end of the name. The limits are the slots (10 or 15 bytes) and the width (62 or 84 px), the same
  numbers `textfit.py` counts for a name.
- `$` and `%` have no key: in a message they would start a code.
- `python -X utf8 tools/keyboard.py` types names in the emulator and checks what the game shows.

## What the build may change

`tools/romcheck.py` (part of `check.py`) builds the ROM and compares it with the dump: file by file, and the ARM9 word by word
against the engine's own list of patches. A new patch outside `engine.s` needs a rule there.
