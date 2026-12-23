# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator (phases 0 to 7 done 2026-12-24).
- **Done:** repo set up; byte-exact rebuild; recon in `docs/re/`; debug tool (573 scenes from a cold boot, string viewer, save editor); English text engine (`docs/re/engine.md`) with all 58 boxes measured (`docs/boxes.tsv`) and a second, narrow alphabet for tight labels (D17). The whole script is in English in `script/` (12,155 strings), reviewed batch by batch and then chapter by chapter. All 176 pictures with text are redrawn in `gfx/en/` and in the build. The name keyboard has English pages and takes names in the English letters (D18; `tools/keyboard.py` tests it). `docs/polish.md` is all ticked. `tools/romcheck.py` compares the build with the dump: only text, pictures, font and the engine's patches differ.
- **Next (phase 8):**
  1. A QA tour of the scenes on the build with contact sheets, and visual-QA verdicts through `qa_gate.py` (skill `references/emulator-qa.md`). Put the phase's real check in `docs/status.json`.
  2. Stress saves (longest names, full lists), `inkbox.py` for choices and centred boxes, `textcover.py`.
  3. Every picture row of `docs/re/graphics.md` in a zoomed shot. Seen so far: menus, title, name entry, the event pictures (`picture_*` scenes); the opening and staff roll only in samples.
- **Look at these in the game:**
  - `arm9:0E9BD8` to `0E9C38`: digits at fixed positions, so the byte layout must stay.
  - The hologram switches (OFF / ON / ALL and the animal icons); the other five ailment labels (`sts_obj02`, `sts_obj03`): Acid, Numb and Dead were seen (`COND=1`).
  - The request rows with `$m` and `$n` (`d15furi02:332` to `343`); the centred texts of `d17last08`; "(To be continued)" in `t03fura04:63`.
  - Texts joined from pieces: the item messages with "On X, / the Y was used." (item scripts 16, 17, 21 to 28, 41 to 46, 83 to 98), item scripts 61 to 63, the inn's room names, the gun shop.
  - Lines built from several strings: the width gate measures each alone. The file list's play time ran off the screen that way (fixed: `file_time`).
- **Tools for text:** a change to the script goes in a TSV (`id<TAB>English`) through `tools/batches.py fix FILE`, which checks it and fills the copies. `tools/samejp.py` finds the same Japanese with different English. `tools/reviews.py` runs the reviewer; its verdict is recorded with the skill's `qa_gate.py verdict REPORT OUT`, never by hand. `tools/translated.py` (phase 6) goes red when a chapter changes after its verdict: run `batches.py chapters`, then `reviews.py story FILE.. --force` on the chapters it names. Collect text fixes and do that once.
- **Not checked yet:** meanings of the rarer `$` codes (`$A`); the 166 battle messages the viewer can't draw; the world map's encounter roll (NOENC only works in rooms). Two boxes (`price`, `vending`) were measured with another group's text in them. Scene strings no statement names (806) get their box from the same text elsewhere, else from a guess by punctuation. `itemguid:1102` names a part that doesn't exist (サンダースラッガー); the English says Sunburn XX, the only part that fits its description.
- **Open bugs:** none known.
- **Waiting on the user:** nothing that stops the work. For information:
  - The name keyboard has no kanji page any more (D18).
  - The staff roll's names are romanized by the usual reading, and these could be wrong: Yoshinori Koiwa 小岩美憲, Takashi Fujita 藤田敬, Hiroshi Hirano 平野央, Toshihisa Katsuki 甲木稔久, Fumi Takaoka 高岡冊, Sukeo Nakamura 中村介乙, Yatoku Shimojima 下島野得, Koji Higuchi 樋口浩路. Correct any you know.
