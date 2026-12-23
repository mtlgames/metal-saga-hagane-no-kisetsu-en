# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check (phases 0 to 6 done 2026-12-24; phase 6 again the same day, after its review found faults: all of them are fixed).
- **Done:** repo set up; byte-exact rebuild; recon in `docs/re/`; debug tool (547 scenes from a cold boot, string viewer, save editor); English text engine (`docs/re/engine.md`) with all 58 boxes measured (`docs/boxes.tsv`) and a second, narrow alphabet for tight labels (D17). The whole script is in English in `script/` (12,155 strings), reviewed batch by batch and then chapter by chapter. All 174 pictures with text are redrawn in `gfx/en/`. The build has the English text in it and passes smoke; it does **not** take in the pictures yet.
- **Next (phase 7):**
  1. Put `gfx/en/` into the ROM through `tools/build.py` (`tools/gfx.py`, `apply()`; survey in `docs/re/graphics.md`). `bst_264` to `bst_267` get a larger NCGR (`own_tiles()`), because their sprite parts shared tiles: look at them in the game.
  2. The name keyboard opens on kana. It must open on the ABC page (tabs: Hira / Kata / ABC / Kanji).
  3. Work through `docs/polish.md` until every line is ticked (24 of the 26 open lines are Minor wording points from the second story review, most with a ready line). A chapter whose text changes needs its review again: do them all first, then `reviews.py story --force` once.
  4. One check for the phase: `check.py`, `romdiff.py` and the polish list. Put it in `docs/status.json`.
- **Look at these in the game:**
  - The repair list's "Durability/Ammo" and "Badly Damaged" (narrow letters, right-aligned at x 216).
  - `arm9:0E9BD8` to `0E9C38`: digits at fixed positions, so the byte layout must stay.
  - The hologram switches (OFF / ON / ALL and the animal icons); the other five ailment labels (`sts_obj02`, `sts_obj03`): Acid, Numb and Dead were seen (`COND=1`).
  - The request rows with `$m` and `$n` (`d15furi02:332` to `343`); the centred texts of `d17last08`; "(To be continued)" in `t03fura04:63`.
  - Texts joined from pieces: the item messages with "On X, / the Y was used." (item scripts 16, 17, 21 to 28, 41 to 46, 83 to 98), item scripts 61 to 63, the inn's room names, the gun shop.
  - Lines built from several strings: the width gate measures each alone. The file list's play time ran off the screen that way (fixed: `file_time`).
- **Tools for text:** a change to the script goes in a TSV (`id<TAB>English`) through `tools/batches.py fix FILE`, which checks it and fills the copies. `tools/samejp.py` finds the same Japanese with different English. `tools/reviews.py` runs the reviewer; its verdict is recorded with the skill's `qa_gate.py verdict REPORT OUT`, never by hand. `tools/translated.py` is the phase-6 check; it goes red when a chapter changes after its verdict.
- **Not checked yet:** meanings of the rarer `$` codes (`$A`); the 166 battle messages the viewer can't draw; the world map's encounter roll (NOENC only works in rooms). Two boxes (`price`, `vending`) were measured with another group's text in them. Scene strings no statement names (806) get their box from the same text elsewhere, else from a guess by punctuation. `itemguid:1102` names a part that doesn't exist (サンダースラッガー); the English says Sunburn XX, the only part that fits its description.
- **Open bugs:** none known.
- **Waiting on the user:** nothing that stops the work. For information: the staff roll's names are romanized by the usual reading, and these could be wrong: Yoshinori Koiwa 小岩美憲, Takashi Fujita 藤田敬, Hiroshi Hirano 平野央, Toshihisa Katsuki 甲木稔久, Fumi Takaoka 高岡冊, Sukeo Nakamura 中村介乙, Yatoku Shimojima 下島野得, Koji Higuchi 樋口浩路. Correct any you know.
