# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check (phases 0 to 6 done 2026-12-24).
- **Done:** repo set up; byte-exact rebuild; recon in `docs/re/`; debug tool (547 scenes from a cold boot, string viewer, save editor); English text engine (`docs/re/engine.md`) with all 57 boxes measured (`docs/boxes.tsv`). The whole script is in English in `script/` (12,155 strings), reviewed batch by batch and then chapter by chapter. All 163 pictures with text are redrawn in `gfx/en/`. The build has the English text in it and passes smoke; it does **not** take in the pictures yet.
- **Next (phase 7):**
  1. Put `gfx/en/` into the ROM through `tools/build.py` (`tools/gfx.py`; survey in `docs/re/graphics.md`). `bst_264` to `bst_267` get a larger NCGR (`own_tiles()`), because their sprite parts shared tiles: look at them in the game.
  2. The name keyboard opens on kana. It must open on the ABC page (tabs: Hira / Kata / ABC / Kanji).
  3. Work through `docs/polish.md` until every line is ticked.
  4. One check for the phase: `check.py`, `romdiff.py` and the polish list. Put it in `docs/status.json`.
- **Look at these in the game:**
  - `arm9:0E96D4` "Weapon %s": may overlap by up to 6 px if the digit is full-width.
  - `arm9:0E9BD8` to `0E9C38`: digits at fixed positions, so the byte layout must stay. `arm9:1020F8` and `102104`: hours and minutes.
  - The hologram switches (OFF / ON / ALL and the animal icons); the small ailment labels (`sts_obj02`, `sts_obj03`).
  - The request rows with `$m` and `$n` (`d15furi02:332` to `343`); the centred texts of `d17last08`; "(To be continued)" in `t03fura04:63`.
  - Texts joined from pieces: item scripts 61 to 63, the inn's room names, the gun shop.
- **Tools for text:** a change to the script goes in a TSV (`id<TAB>English`) through `tools/batches.py fix FILE`, which checks it and fills the copies. `tools/samejp.py` finds the same Japanese with different English. `tools/reviews.py` runs the reviewer. `tools/translated.py` is the phase-6 check; it goes red when a chapter changes after its verdict.
- **Not checked yet:** meanings of the rarer `$` codes (`$A`); the 166 battle messages the viewer can't draw; the world map's encounter roll (NOENC only works in rooms). Two boxes (`price`, `vending`) were measured with another group's text in them. Scene strings no statement names (806) get their box from the same text elsewhere, else from a guess by punctuation.
- **Open bugs:** none known.
- **Waiting on the user:** nothing that stops the work. For information: the staff roll's names are romanized by the usual reading, and these could be wrong: Yoshinori Koiwa 小岩美憲, Takashi Fujita 藤田敬, Hiroshi Hirano 平野央, Toshihisa Katsuki 甲木稔久, Fumi Takaoka 高岡冊, Sukeo Nakamura 中村介乙, Yatoku Shimojima 下島野得, Koji Higuchi 樋口浩路. Correct any you know.
