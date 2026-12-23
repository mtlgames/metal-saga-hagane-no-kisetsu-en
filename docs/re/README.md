# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [text.md](text.md) | encoding, text files, pointer formats, control codes, box limits, free space | formats verified; most code meanings, buffer limits and spare RAM are guesses |
| [font.md](font.md) | font file, drawing functions | file and the two main hooks verified; the rest read from code |
| [engine.md](engine.md) | the English build: proportional font, line breaks, relocated strings, box sizes and the tools that check them | verified by the marker build |
| [graphics.md](graphics.md) | picture formats; every picture with Japanese lettering (the redraw list) | verified; limits listed at its end |
| [scene-script.md](scene-script.md) | main loop, save data and save file, scene script machine, message window, battle units, free RAM | verified by the debug tool; guesses marked |
| [debug-tool.md](debug-tool.md) | how to reach any scene, show any string, edit a save | in use |
