# Font and text drawing

## `/system/1212.bin`

**verified** (glyph sheet rendered from it matches the screen):

- Header, four u16: width 12, height 12, bits per pixel 1, code count 0. Then 8,120 glyphs of 24 bytes: 12 rows of 2 bytes,
  most significant bit first.
- ASCII 0x20-0x7E = glyphs 0-0x5E, 6 px wide (the second byte of each row is 0xCD filler). Half-width katakana follow.
- Shift-JIS index = (lead - 0x81, or lead - 0xC1 from 0xE0) * 0xBC + trail position + 0xE0.
- 0x5C is drawn as ¥. 371 full-width cells are blank (candidates for new glyphs).
- 0xFE is `$`; 0xFD n = a 24 px icon from RAM 0x0211425C (guess).

The font already has a clean half-width Latin set, so English shows without any patch (seen in the marker test). A
proportional font is a choice for phase 5, not a need.

## Font struct in RAM (0x18 bytes)

u8 bpp, width, height, transparent colour; s16 glyph bytes, advance, line advance, code count; u32 code table, glyphs (+0x10), colour
(+0x14). Loaded by 0x020A0C5C; pointer at 0x0216FB44; the global 0x020ED4CC points at that block. Canvases are linear 8bpp.

## Functions

`draw_string` and `expand_string` are **verified** by exec hooks (`tools/probes/drawlog.lua`); the others are read from code.

| Address | Function |
|---|---|
| 0x02030BFC | `draw_string(font, canvas, text, align)`; align 0 left, 1 centre, 2 right; canvas s16 x +8, y +10. 540 calls |
| 0x020309AC | draw a run with `$` codes and newlines |
| 0x02030850 | draw one character (12 callers) |
| 0x020307CC | character width (2 callers) |
| 0x02030498 | glyph blit |
| 0x02030D3C | font struct init |
| 0x0207AE90 | `expand_string(window, out, text)`; 0x0207AE3C (72 callers) appends into the window's buffer |
| 0x0207D218 | dialogue typewriter; 0x0207B30C its touch handling |
| 0x0207CDB4 | choice and centred message |
| 0x0209EEB4 / 0x0209F52C | battle message expand / line output; 0x0207E5CC shows the log |

Centring measures characters x advance / 2 itself in `draw_string`. A proportional font needs patches at 0x02030850, 0x020307CC,
0x02030BFC and 0x02030498, plus the typewriter's wrap (guess).
