# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `platform-nds.md`: `ndsrom.py` isn't byte-exact on every dump: AMSJ (Metal Saga) pads gaps and the cart tail with 0x00 instead of 0xFF and stores files out of FAT id order. A writer that keeps the dump's own offset order and padding (`tools/ndsimage.py`) is.
- `setup.md`: `emu.py --selfcheck` fails on a touch-only title menu with the default Start press; pass `--mash-key t<x>,<y>` on a button.
