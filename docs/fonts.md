# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `/system/1212.bin` | the game's own font, read from the player's ROM | part of the game | not shipped: the patch holds only the changes | all text | letters made proportional: same shapes, side columns trimmed |
| `tools/engine/latin.txt` | drawn for this project | same as the repo | yes | letters that need other shapes when proportional, curly quotes, dashes, é | - |

## Fonts for redrawn pictures (`fonts/`, used by `tools/gfx_*.py`)

The patch holds pictures drawn with these fonts, never the font files. All come from the Google Fonts repository
(`https://github.com/google/fonts`, folder `ofl/<name>`, fetched 2026-12-24) under the SIL Open Font License 1.1, which allows
that; each licence is beside its font as `<name>.OFL.txt`. No changes made.

| File | Source folder |
|---|---|
| `Bangers-Regular.ttf` | `ofl/bangers` |
| `BlackOpsOne-Regular.ttf` | `ofl/blackopsone` |
| `Jersey10-Regular.ttf`, `Jersey15-Regular.ttf` | `ofl/jersey10`, `ofl/jersey15` |
| `Knewave-Regular.ttf` | `ofl/knewave` |
| `NotoSerif.ttf` | `ofl/notoserif` |
| `Oswald.ttf` | `ofl/oswald` |
| `PixelifySans.ttf` | `ofl/pixelifysans` |
| `RobotoCondensed.ttf` | `ofl/robotocondensed` |
| `Silkscreen-Regular.ttf` | `ofl/silkscreen` |
| `StardosStencil-Bold.ttf` | `ofl/stardosstencil` |
| `Tiny5.ttf` | `ofl/tiny5` |
