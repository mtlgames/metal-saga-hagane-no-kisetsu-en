# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `platform-nds.md`: `ndsrom.py` isn't byte-exact on every dump: AMSJ (Metal Saga) pads gaps and the cart tail with 0x00 instead of 0xFF and stores files out of FAT id order. A writer that keeps the dump's own offset order and padding (`tools/ndsimage.py`) is.
- `setup.md`: `emu.py --selfcheck` fails on a touch-only title menu with the default Start press; pass `--mash-key t<x>,<y>` on a button.
- `platform-nds.md`: NSCR maps wider than 256 px are stored in 32x32-tile blocks, narrower at the right and bottom edges; read as plain rows, the map comes out scrambled.
- `platform-nds.md`: OBJ mapping 0 in an NCGR/NCBR header means 2D (32 tiles a row), not 1D; sprites cut as 1D come out scrambled.
- `platform-nds.md`: battle text can be a token stream with NULs inside (AMSJ 0x0209EEB4): a C-string extractor cuts it short and reports the tails as strings without pointers.
- `graphics.md`: an NCGR and NCBR of the same name are usually one picture, but one can be a stub (AMSJ `eff01`): render the bigger one.
- `graphics.md`: a flattened map render hides lettering under opaque layers: draw layer 1 last, and have reviewers check covered layers too.
- `graphics.md`: parallel survey reviewers overwrote each other's scripts in the shared scratch folder: name a subfolder per agent in the dispatch.
- `emulator-qa.md`: the DeSmuME QA fork without `--debugger` missed one `L.on_exec` hook (AMSJ 0x0207AE90) while another in the same run fired; pass `--debugger` when a hook's silence matters.
