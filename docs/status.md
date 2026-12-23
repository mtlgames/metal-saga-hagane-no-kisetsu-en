# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate (phases 0 to 5 done 2026-12-24).
- **Done:** repo set up; byte-exact rebuild; recon in `docs/re/`; debug tool (547 scenes from a cold boot, string viewer, save editor); all text in `script/` (12,155 strings, 444 files). The English engine works (`docs/re/engine.md`): proportional font, word wrap, page stops, strings of nearly any length. Every string has a box, and all 57 boxes are measured in game (`docs/boxes.tsv`).
- **Next:** phase 6: glossary first (names, items, monsters, places), then the script in batches. The graphics-text rows in `docs/re/graphics.md` are redrawn beside it.
- **For the translators:**
  - Fill `en` in `script/*.json`. Write plain text: line breaks and page stops for length come by themselves, so only put a line break or `$k` where one is meant. Lines of item and skill scripts are the exception: one line each, 222 px.
  - `python -X utf8 tools/textfit.py ID..` says whether a string fits. `check.py` runs it on everything.
  - Keep every `$` code and `%` format. In battle messages the arguments come in a fixed order, so two names can't be swapped. A literal dollar sign can't be shown.
  - Item names have 106 px (about 21 letters), monsters 104, tank parts 118, people 62 px and 10 bytes. The tightest labels have 34 to 47 px.
  - Only 1,174 of the 2,127 ARM9 strings differ (`の攻撃！` is there 111 times): translate repeats once.
  - 56 strings stay as they are (`textgroups.py`): computer passwords, the name keyboard, the title's copyright line.
- **For phase 7:** the name keyboard opens on kana. It needs an English page by default.
- **Not checked yet:** meanings of the rarer `$` codes; the 166 battle messages the viewer can't draw; the world map's encounter roll (NOENC only works in rooms). Two boxes (`price`, `vending`) were measured with another group's text in them, because their own couldn't be brought up. Scene strings no statement names (806) get their box from the same text elsewhere, else from a guess by punctuation.
- **Open bugs:** none known.
- **Waiting on the user:** nothing.
