# Graphics brief - Metal Saga: Season of Steel (Nintendo DS)

You redraw Japanese lettering in the game's pictures in English for a fan patch. Work only on the group named in your dispatch, all of its rows. Do the drawing yourself; don't
dispatch subagents. Read files over ~4 KB in parts (offset/limit): a whole read comes back cut.

## How it works
- `work/gfx/orig/<name>.png`: every Japanese picture as an indexed PNG (`python -X utf8 tools/gfx.py export STEM..` makes them, STEM as `system/title/title_u`). Sprites are one PNG per cell, `<name>@<cell>.png`; index 0 is see-through.
- Your output: `gfx/en/<name>.png`, same size, same palette, a pixel is a palette index. Only pictures you changed. You make them with one script, `tools/gfx_<group>.py`, run without arguments, so anyone can make them again.
- `tools/gfxdraw.py` has the helpers: `orig(name)`, `palette(name)`, `save(name, px)`, `write()` (hard-edged text on a baseline), `mask()`, `soft()`, `grow()` (outline), `label()`, `put()`, `blend()` (soft letters over a picture, nearest palette
  colours), `nearest()`. `tools/gfx_menus.py` is the pilot: copy its approach. Don't edit `gfxdraw.py`, `gfx.py` or another group's files; tell me what you'd need changed.
- `python -X utf8 tools/gfx.py check` must accept every PNG: sprite cells often share tiles, so two cells that show the same tile must get the same pixels, and ink can't go where the sprite has no part. 4-bit
  sprites: every part has one bank of 16 colours (keep the high nibble of the pixels around).
- Fonts: only those in `fonts/` (all SIL OFL): Jersey10, Jersey15, PixelifySans, Silkscreen, Tiny5 (pixel fonts: Silkscreen 8, Tiny5 8 are crisp), RobotoCondensed, Oswald (variable, `axes=[700]`), NotoSerif (`axes=[700, 80]`: weight, width), BlackOpsOne,
  StardosStencil-Bold, Bangers, Knewave.

## Style
- Match the original's colour, outline, glow, slant and place. Rebuild artwork behind the old letters (copy rows or neighbouring texture, interpolate); never leave a flat patch on a textured plate.
- Full words, no abbreviations: a narrower font or `xscale` first. Names exactly as in `glossary.md`. Western name order.
- Text must be readable on a DS screen: at least 5 px capitals, 1 px gaps between letters.

## Check every picture
- Look at them: `python -X utf8 "$(python tools/skill.py)/scripts/sheet.py" gfx/en/X.png --compare work/gfx/orig/X.png --zoom 3 --out work/gfx/<group>_x.png` and Read the sheet (keep under 2000 px a side): every letter readable, nothing left of the Japanese, nothing cut.
- Only the lettering changed: compare with the original outside your letters.

## You may write only
`tools/gfx_<group>.py`, `gfx/en/<your names>.png`, scratch files under `work/gfx/<group>/`. Edit .py files only with Write/Edit (heredocs and `sed -i` are blocked). Don't run the build or an emulator, don't commit.

## Report (your final message)
Rows done; rows not done and why; the English wording of each row; shared-code changes you need.
