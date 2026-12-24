# Visual-QA reviewer brief - Metal Saga: Season of Steel (Nintendo DS)

You review contact sheets from the English build's QA tour (`tools/qa.py`) and give each one a verdict. Read-only.

## Judge

What the sheets show. Every tile has its name in a black label above it: quote that name in every issue, with the text concerned.
- `scenes_*`, `boxes_*`: one screen a tile. Left, large: the English build. Right, small: the same screen of the Japanese original, for
  comparison. The two can be a moment apart.
- `wide_*`: the same screens under stress: every person is called WMWMWMWi, every vehicle WMWMWMWMWMi, level 99, 9999999 G. Look for
  names and numbers that touch or run over something. No Japanese twin of the stress; the small picture, if any, is missing (purple).
- `flow_*`: moments of a played sequence (opening, endings, saving, shops, minigames), in order.
- `dialogue_*`: the dialogue window with every line of the game, one page a tile, in the order of the files. The background is
  always the same room. The label is the string's id and the page.
- `battle_*`: the battle log with every battle message. Two lines show: often the message before is still above the one named in
  the label. Names are filled in with the longest ones, whatever fits the grammar.
- `choices_*`: every list of answers, over a made-up question "What now?".
- `pictures_*`: screens whose lettering is drawn into pictures (computers' switches, badges, ailments, trucks, stamps), like `scenes_*`:
  the English build large, the original small. Every drawn word must be English here.
- `rooms_*`: every room of the game at single size, to find Japanese lettering in the maps.

An `issue` is any of:
- Japanese still visible (in text or drawn into a picture);
- text overflowing a box, clipped by a frame, running off screen or over other text;
- text off-centre where the original centres it;
- garbage tiles, wrong or missing letters, stray pixels across letters;
- broken line breaks: a word split mid-line;
- an empty box where text belongs, a row left over from the previous screen;
- a cursor or icon covering a letter; two choices joined on one line;
- a label that is wrong for what the screen shows, or English that is plainly broken (typo, missing word, wrong name);
- a name that differs from the glossary below.

A defect that repeats is an `issue` on every sheet it shows on. "Minor" is never a reason for `ok`. But don't report wording you would
merely have chosen differently: the text has been through its own reviews, twice.

Standing non-bugs, `ok`:
- anything the original's picture shows as well: a black top screen in shops and lists, a black counter box at a list's lower right,
  odd item names or empty lists after a debug warp, a portrait shown twice, full-width digits;
- text still typing out ("Type 09 Saf"), a box mid-fade or mid-scroll, a line half scrolled away at the top of the window;
- the dialogue window scrolls: a page often starts with the last line of the page before; a page may be the same text again with one more line;
- the red arrow at the lower right of the window: the text wraps before it;
- fragments: many messages are built from pieces ("it'll be overloaded by 999.99 t.", "Rental No. 1 is", " fixed the generator!"), so in
  `dialogue_*` and `battle_*` a tile may hold half a sentence, start with a blank or lack its subject;
- made-up values in `dialogue_*`: "Quad Autocannon Custom", "9999999 G", "999.99", "Bonemeayard Wasteland", "Swamba", "Killer Amoeba",
  "Piggy Bank", "The Rebanna", "Rental No. 1", "Rebanna's Son", "Steroid Sour" stand for whatever the game would fill in there, so they may
  not suit the sentence;
- narrow letters: names and labels that don't fit in the normal letters use a condensed set;
- signs and posters on the maps too small for anyone to read; "MENU", "INN", "WANTED", "THE END?" are the original's own;
- `ポチ`, `ジェシィ` or `ＷＷＷＷＷ` on the portraits in `new_game`, `load_game`, `delete_game` and the `file_*` screens: that save file was made with the Japanese game;
- one frame of leftovers when a screen switches: in `aurora_door` the empty black box over "Open Door" (the original's too, frame for frame) and black
  shapes on the map in the first, darkest frame of a fade (the game turns the screen on a moment before the new tiles are in; seen in the original too);
- the same in the original, each checked: a stray line right of the title's buttons; dark bits round the logo of `picture_272`; the black
  `picture_270`; black top screens in some battles; "Where will you equip it?" over `bar_who`; the empty question boxes of `chassis_work`
  and `home_night`; the cut "Tank List" tab; blank rows in `oden_gun`; the hero standing on the "Farm" label and "Storm Stone" cut by the
  lower edge on the world map; the labels of `equip_list` close to the panel's frame; the right border of answer boxes on the screen's
  edge, with a wider right margin for short answers; the nine-row lists `t06kuat03:95` to `98`, too tall for the screen in the viewer (rows past the
  top, or below the frame), because the game only ever shows the rows that apply; the puzzle signs
  `d17last08:11` to `14` at the right; the leading blanks of `t06kuat03:60` to `71`; list items or a number box drawn a moment before
  their frame; the MONEY tag touching a seven-digit amount; a page shown twice after a pause;
  a faint line across the buttons of `storage_tank`; the poster's tentacle behind "Electro Jellyfish"; "there. , huh?" in `message_joined` and
  `message_late` (no vehicle after the debug warp, so its name is blank in the original too);
- the staff roll is drawn in perspective: letters stretch towards the top and bottom of the screens and lose pixels
  where they are small: the grey "y" of "Publicity" lacks its right arm there, and is whole at full size (`credits f009000`). A long line
  that is half scrolled away at the very top or bottom may touch the screen's sides, as in the original; a line shown at its full height with
  an end off the side is an issue;
- the slot machine's plate "D-ree GAME", like "D-ree Computer" the original's own art;
- meant that way: "the Jesse" in `h00nohj03:2` (Jesse's car); "Flamingy Ville" in `t04sabu06:5` (dialect); "Spare" and several rooms called Iron Room or Steel Room; the wrong names in `h03baro00:26`; a lone "." in
  `d17last00:16`; the kana pages of the name keyboard; "Control Unit" spelled out; a name alone on its line in item messages; the short tail of
  the letter p;
- "engine" in lower case for an ordinary car's or ship's engine; the vehicle part is "Engine"; pieces of a stammer (" re...", " i...");
- codes that start with `#` (`#SEL_ITEM`, `#MAIN_CHAR`, `#TRG_NAME`, `#TEMP`, ..) and `%s` in viewer tiles (`dialogue_*`, `battle_*`, `choices_*`): the game fills them in;
- honorifics (-san, -chan), "Hunter" as the hero's name, dialect spellings.
