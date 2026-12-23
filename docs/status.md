# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract (phases 0 to 3 done 2026-12-24).
- **Done:** repo set up; `tools/ndsimage.py` rebuilds the ROM byte for byte (`build.py --identity` proves it; there are no inner archives or compression to repack); recon in `docs/re/` (text, font, graphics survey); debug tool in `tools/debug/` (538 scenes from a cold boot, string viewer, save editor; how to use it: `docs/re/debug-tool.md`).
- **Next:** phase 4: extract every container `tools/textfiles.py` reads to `script/`, with a roundtrip test (each container rebuilt from `script/` with no edits gives the original bytes) and a coverage test. Mind these: the three pointerless ARM9 labels at 0x020E9364, the banner titles, battle messages as token streams, scene files with strings out of table order. The phase's check must fail, not skip, when the dump is missing.
- **Tools:** `textfiles.py` (every text container), `pys.py` (scene script disassembler), `armfn.py` (ARM9 code), `nitro.py` + `gfxsheets.py` + `nitrotex.py` (graphics), `sjscan.py`, `probes/drawlog.lua` + `drawlog.py` (strings drawn at run time; run with `--debugger`).
- **Risks for later phases** (`docs/re/text.md`):
  - Dialogue goes through a 0x400-byte buffer and the longest Japanese string already uses 848: long English needs splitting or a bigger buffer.
  - Battle messages take their arguments in a fixed order, and the battle log cuts lines every 40 bytes.
  - Item help is fixed 128-byte records.
  - The dialogue box wraps by character, so the build must place line breaks.
- **Not checked yet:** meanings of the rarer `$` codes; spare heap in play; the picture rows on their real screens (the scenes reach them now); the 161 battle messages the viewer can't draw; the world map's encounter roll (NOENC only works in rooms).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
