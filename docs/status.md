# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (phases 0 and 1 done 2026-12-24).
- **Done:** repo set up; `tools/ndsimage.py` rebuilds the ROM byte for byte (`tests/test_build.py`, also phase 3's check); recon in `docs/re/` (text, font, graphics survey), checked by `tests/test_recon.py`.
- **Next:** the debug tool: warp to any scene, menu or ending from a cold boot, a string viewer in the game's own box, and `tools/debug/scenes.tsv`. Starting points: script VM at 0x02055FEC and scene files `/map/dungeon/*.pys` (`docs/re/text.md`). `work/states/intro_end.dst` stands in the field just after the opening.
- **Reaching the field by hand:** route used for the opening: `620 -;6 t128,54;300 -;6 t128,40;200 -;6 t20,103;30 -;6 t20,120;30 -;6 t227,54;120 -;6 t90,110;1000 -`, then mash `t128,170` every 24 frames to about frame 6900.
- **Tools:** `textfiles.py` (every text container), `armfn.py` (ARM9 code), `nitro.py` + `gfxsheets.py` + `nitrotex.py` (graphics), `sjscan.py`, `probes/drawlog.lua` + `drawlog.py` (strings drawn at run time; run with `--debugger`).
- **Risks for later phases** (`docs/re/text.md`):
  - Dialogue goes through a 0x400-byte buffer and the longest Japanese string already uses 848: long English needs splitting or a bigger buffer.
  - Battle messages take their arguments in a fixed order, and the battle log cuts lines every 40 bytes.
  - Item help is fixed 128-byte records.
  - The dialogue box wraps by character, so the build must place line breaks.
- **Not checked yet:** meanings of the rarer `$` codes, spare heap in play, and the picture rows on their real screens (the survey read files, it didn't tour the game).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
