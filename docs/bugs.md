# Bugs

What playtesters and players reported. `[x]` lines end with what was done: fixed, or ruled no bug and why. An open line stops a release
(`tools/release.py`). "Same in the original" means the step was replayed on the Japanese ROM (`tools/debug/chapters.py original`).

## Agent playtest of the release candidate, 2026-12-24 (ROM c34a3d3e, sessions in `work/playtest/chN/`)

Fixed (`work/fix_pt1.tsv`, `work/fix_pt2.tsv`):

- [x] ch5/beko_n3 step 0006, d07umin03:2 - Beko's gifts: pages of garbage instead of three item names. The script loads no item for `$i` there; the Japanese has the names typed in after it and the English had dropped them - fixed: names written out. `tests/test_story.py` now fails on any line that prints an item nobody loaded (this was the only one)
- [x] ch11/m13 step 0004, arm9:0DFE90 - "Super TanakaTanaka Chooooop!" - fixed: "Super Tanaka: Tanaka Chooooop!", and the other 10 battle cries
- [x] ch12/e_exit step 0001, arm9:0D553C - "Downer Floor" - fixed: "Lower Floor"
- [x] ch6/office step 0004, t03fura01:16 - "Wanna come?" answered with "Leave / Stay", the wrong way round - fixed: "Go / Stay here". All 462 answer lists were then read against their questions (`tools/answers.py`)
- [x] t00suto05:57 (from that reading) - fixed: "I'll butt out / You butt out"
- [x] ch1/newgame steps 0146-0148, h00nohj01:53 - "I'll go get it" hands the ring over - fixed: "I'll give it to you"
- [x] ch1/newgame step 0148, h00nohj01:89 - Kiki's lisp drops out in the middle of a line - fixed
- [x] ch8/jesse6 step 0002, t04sabu03:2 and :10 - a little girl calls Satoru's sister "dear" - fixed: "miss"
- [x] ch7/tank3 step 0009, t06kuat03:78 - "the tank you have in mind, sonny:" announces a name that never comes - fixed: a question
- [x] ch2/e_wrench 0001, ch3b/zlater 0001, ch6/at_garage 0001, ch6/at_marion 0001, ch8b/satoru 0002 - "the Hubby's Feelings", "the Zaza's Letter", "the Mom's Soup", "received Secret Memo", "the Coughstopper!." - fixed, and every line whose script names one fixed item was read with that item in it: also "the Marilyn's Wreckage", "It was Full-Tank Drink", "a whole heap of Healing Capsule", "10 of our Fake Onion". Lines that take any item keep "the"
- [x] t04sabu01:34 (from that reading) - "received Big Rafflesia Leaf G": the original loads 500 as an item number - fixed: "received 500 G". The script gives neither money nor item; that is the original's fault and stays
- [x] ch13/tank step 0068, arm9:0E77F8 - "Hunter / _uses Dried Jellyfish!" with a stray blank - fixed, with the 15 other lines the battle window starts on a line of their own
- [x] ch3b/queen step 0004, arm9:0E8C88 - a plant leaves "wreckage" - fixed: "The remains of ..."
- [x] ch13/gar step 0032, t00suto09:357 - "Changed your mind?" after a finished deposit - fixed: "Very well. Can I help you with anything else?"
- [x] t04sabu01:31 (seen while checking a fix) - "Repair it?But there was nobody..." - fixed: 86 messages that another one can follow in the same box now end with a line break (`tools/joins.py`, `script/seams.txt`; the lint and `tests/test_story.py` keep it so)
- [x] ch7b/ellie3 step 0001, t06kuat04:17 - "Leave It / Keep It" can be read the wrong way round - fixed: "Hand It Over / Keep It"
- [x] ch7b/scr3 step 0004, t06kuat04:35 - "Clang!Now I only need ..." - fixed with the seams above
- [x] ch7b/scr3 step 0004, scr50 step 0001, t06kuat04:37 - he counts down from 500.00 tons and then says "50 tons" (the original's slip: its script wants 500.00) - fixed: "500 tons"
- [x] **ch10b/key2 step 0001, d13heru05 - the game hung at Hellhole's key slot, in our build only** - fixed: a wait of the original reads memory it never set; the window's constructor now sets it (`docs/re/engine.md`, "A wait on unset memory"; test in `tests/test_engine.py`, route `key_slot`). The same presses reach the fight now, as in the original
- [x] ch10c - Hellhole behind the key slot, the six other item lists, the Rocket Graveyard: no freeze
- [x] ch10c/close step 0001, d13heru05 - "Hunter inserted the Bare Hands." after closing the list by its X - ruled (D22): the original takes that as item 0 too (すで), and the fight follows either way
- [x] ch10c/passr - the tester could not open Aurora Valley's door on either ROM - no bug: move the pointer onto "Open Door", click the **mouse's left button**, then OK. Route `aurora_door` plays it
- [x] seen at that door - hacking shows "HELLO SERGE", but the boy is Surge, so his line about Gramps loses its point - fixed: "HELLO SURGE" (D23)
- [x] route `aurora_door`, frame 2580 - black shapes on the map for one frame, 1/60 s, at the darkest point of the fade after the computer - ruled: the game turns the screen on before the new tiles are in. The Japanese ROM does it too, a little later in the frame, so only its last line shows there; see ch13/gar step 0030
- [x] ch12b/meg step 0001, d17last00:13 - Meg's typed dots stood on a line of their own - fixed: they carry on from her sentence
- [x] newgame step 0183, h00nohj04:1 - Kiki says "this" without her lisp - fixed: "thith"
- [x] newgame step 0245, 15 copies - "Is this save file all right?" sounds as if the file were damaged - fixed: "Save to this file?"
- [x] newgame step 0312, world00 - one sentence cut by Jesse's name - fixed: two sentences
- [x] ch13b/trunk2 step 0003, t00suto09:80 - "Changed your mind?" after something was bought - ruled: the same line answers a declined purchase, as in Japanese (おやめになるんですね); the bought item is not touched
- [x] ch12b/noah1 step 0022 - "Please name your vehicle." after the last battle - no bug: the game asks the first time the hero gets into a car (0x02078BB8 sets bit 0 of its record), and the jump's hero never had one
- [x] ch13b/foot2 step 0001 - a Healing Capsule count of 5, then 1, then 5 - no bug: the tester's start had put a loose capsule beside the stack of five; the build changes no item code (`tools/romcheck.py`)
- [x] story review, second pass - six small points (a missing full stop after a handed-over item, "you lot" from an American guard, two echoes made exact) - fixed
- [x] ch5b - chapters 5 and 6, second round: no issues
- [x] ch7b/marW step 0003, ch8b/medicine4 step 0002 - "the Marilyn's Wreckage", "dear" - fixed, see above

No bugs:

- [x] ch8/siege2 step 0026 - Marion doesn't join a hero who is alone - same in the original: the script wants a living companion
- [x] ch9/kira05 step 0003 - Meg leaves without a message after the futon - same in the original
- [x] ch9/desert402 step 0004 - Pepperman says goodbye and stays - same in the original
- [x] ch2/bang step 0010 - an empty box while Jesse fires at Swamba - same in the original
- [x] ch13/gar step 0030 - garbled tiles for some frames of a dark fade - same in the original
- [x] ch1late - bright green behind the logo at the save after the credits - same in the original
- [x] ch1late/farm_ingrid step 0019 - the hero's crying portrait stays on through a fade, without its box - same in the original
- [x] ch10/at_sun step 0004 - the game stops after Cowrie's line - only after a jump that leaves Sunset out (flag 1114): with him there the scene plays to its end
- [x] ch1/newgame step 0036, ch13 step 0143 - "Help" opens Quick Save and Message Speed - the original's button says ヘルプ too, and the picture stays as reviewed
- [x] ch9/ambush step 0010, ch3/deki03 step 0008, ch3/office4 step 0004 - a name alone on its line ("Hunter / drank the ...", "Hunter defeats / the pack of monsters!") - the original's own line break; long names need it
- [x] ch10/geo_d3 step 0005 - Nadimod's errand breaks after "and" - a list with one item a line, as in the original
- [x] ch10/ingrid step 0003 - "Paralysis Gas" but "freezing gas" - capitals mark the conditions the game names (Sleep, Poison, Paralysis); freezing and tear gas are none
- [x] ch3/jelly step 0002 - Tsunade says both her name and "I" - as the Japanese does (glossary.md)
- [x] ch7/tank3 step 0007 - "Darwin+" reads like "Darwint" in the small font - the font as chosen in phase 5; every "+" item shows it
- [x] ch7/ride3 step 0010 - the page clears before the choices open - the original has the same page break (t06kuat03:27)
- [x] ch3b/feed3 step 0001 - the dog's present isn't named - the original has no such message either
