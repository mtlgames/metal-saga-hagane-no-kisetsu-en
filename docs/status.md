# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build (phases 0 to 4 done 2026-12-24).
- **Done:** repo set up; `tools/ndsimage.py` rebuilds the ROM byte for byte; recon in `docs/re/`; debug tool in `tools/debug/` (538 scenes from a cold boot, string viewer, save editor: `docs/re/debug-tool.md`); all text in `script/` (12,155 strings, 444 files), written back by `build.py` through `tools/script.py`. With no English the build equals the dump.
- **Next:** phase 5: decide the font (half-width or VWF), let the ARM9 strings and the item help grow, handle the dialogue buffer, then build the marker ROM and measure a box for every text group.
- **Tools:** `script.py` (dump, write back, coverage), `textfiles.py` (every text container), `pys.py` (scene script disassembler), `armfn.py` (ARM9 code), `nitro.py` + `gfxsheets.py` + `nitrotex.py` (graphics), `sjscan.py`, `probes/drawlog.lua` + `drawlog.py` (strings drawn at run time; run with `--debugger`).
- **Limits the build enforces today** (it stops with the string's id): an ARM9 string can't outgrow its own space, item and skill help stops at 127 bytes. Scenes, name tables, place names and item scripts grow freely.
- **Risks for later phases** (`docs/re/text.md`):
  - Dialogue goes through a 0x400-byte buffer and the longest Japanese string already uses 848: long English needs splitting or a bigger buffer.
  - Battle messages take their arguments in a fixed order, and the battle log cuts lines every 40 bytes.
  - The dialogue box wraps by character, so the build must place line breaks.
  - Only 1,174 of the 2,127 ARM9 strings differ (`の攻撃！` is there 111 times): translate repeats once.
- **Not checked yet:** meanings of the rarer `$` codes; spare heap in play; the picture rows on their real screens (the scenes reach them now); the 166 battle messages the viewer can't draw; the world map's encounter roll (NOENC only works in rooms); which ARM9 strings without codes are read as battle messages; whether an edited string of each container shows in game (only scenes and one ARM9 pointer were booted).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
