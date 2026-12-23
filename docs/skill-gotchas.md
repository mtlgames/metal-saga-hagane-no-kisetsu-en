# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `platform-nds.md`: `ndsrom.py` isn't byte-exact on every dump: AMSJ (Metal Saga) pads gaps and the cart tail with 0x00 instead of 0xFF and stores files out of FAT id order. A writer that keeps the dump's own offset order and padding (`tools/ndsimage.py`) is.
- `setup.md`: `emu.py --selfcheck` fails on a touch-only title menu with the default Start press; pass `--mash-key t<x>,<y>` on a button.
- `platform-nds.md`: NSCR maps wider than 256 px are stored in 32x32-tile blocks, narrower at the right and bottom edges; read as plain rows, the map comes out scrambled.
- `platform-nds.md`: OBJ mapping 0 in an NCGR/NCBR header means 2D (32 tiles a row), not 1D; sprites cut as 1D come out scrambled.
- `platform-nds.md`: battle text can be a token stream with NULs inside (AMSJ 0x0209EEB4): a C-string extractor cuts it short and reports the tails as strings without pointers.
- `pipeline.md` §Extract: a "kana share" filter on EXE strings dropped 622 of AMSJ's 2,127 (kanji-only labels, `の攻撃！`, messages starting with a code), and a test pinned the wrong count. Cut the string area at every pointer target instead and make every piece text, ASCII or data, then scan the data for leftovers.
- `pipeline.md` §Extract: a save signature with no NUL (`SDSm`) can sit right before a name; read as one string, translating the name overwrites the signature.
- `pipeline.md` §Extract: a roundtrip with no edits passes even if the writer copies its input. Also change one string per container and read it back.
- `graphics.md`: an NCGR and NCBR of the same name are usually one picture, but one can be a stub (AMSJ `eff01`): render the bigger one.
- `graphics.md`: a flattened map render hides lettering under opaque layers: draw layer 1 last, and have reviewers check covered layers too.
- `graphics.md`: parallel survey reviewers overwrote each other's scripts in the shared scratch folder: name a subfolder per agent in the dispatch.
- `emulator-qa.md`: the DeSmuME QA fork without `--debugger` missed one `L.on_exec` hook (AMSJ 0x0207AE90) while another in the same run fired; pass `--debugger` when a hook's silence matters.
- `emulator-qa.md`: `emu.py` joins the driver and all `--script` files into one: a global or `--var` named like one of the driver's (`KEYS`, `SHOTS`) collides, and each script's top-level locals are visible to the next. Pick other names.
- `emulator-qa.md`: a string viewer that really touches the screen moves the party once the box closes, and the event it walks into gets logged as the string shown. Do what the box does on a touch in RAM instead, and check that the script on screen is your own.
- `emulator-qa.md`: a warp's proof flag can pass on the wrong picture (AMSJ: two Megs in an edited save): look at a sheet of all proof shots once, and feed the check one broken save to see it fail.
- `emulator-qa.md`: compare the scene list with the game's own scene files in a test: that found the world map's story talk and the elevator, which no menu tour would have.
- `emulator-qa.md`: god mode that refills HP every frame doesn't survive one hit above max HP; hold HP far above it.
- `emulator-qa.md`: `--debugger` breaks RAM warps on the DeSmuME fork (AMSJ: 0 scenes reached, also on the original ROM), while exec hooks for draw logs work without it. Never combine the two.
- `platform-nds.md`: before letting ARM9 strings grow, look for fixed copies: `char s[] = ".."` loops, small stack buffers filled by sprintf, and work-area slots. All three crashed or hung only on some screens; a marker build at twice the Japanese width finds them.
- `platform-nds.md`: a canvas declared higher than its memory only shows as damage elsewhere (AMSJ: a fourth help line garbled the portraits).
- `pipeline.md` §Marker: a box counts as seen only if the draw log shows one of its group's own strings on that screen. By eye, 8 of 56 groups looked covered and weren't.
- `setup.md`: the template's `.gitignore` has `tools/*/`; a new package folder under `tools/` stays out of the commit without a warning. Check `git status --ignored tools/` before the first commit of a new folder.
- `emulator-qa.md`: a tour that taps faster than the text types ends early and looks like a crash or lost text; wait for the page before the next touch.
- `platform-nds.md`: a message window can append text without clearing (AMSJ 0x0207AE3C), so page stops placed per string at build time miss joined messages. Let the typewriter count unread lines and stop itself; test text that arrives while the window waits.
