# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `/system/1212.bin` | the game's own font, read from the player's ROM | part of the game | not shipped: the patch holds only the changes | all text | letters made proportional: same shapes, side columns trimmed |
| `tools/engine/latin.txt` | drawn for this project | same as the repo | yes | letters that need other shapes when proportional, curly quotes, dashes, é | - |
