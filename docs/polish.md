# Polish

Minor points left from the reviews. Tick each one, fixed or ruled.

## Phase 6 reviews

- [x] Short stat and part labels (Life, Armor, Aim, Dodge, Type, Manly, Battered, Gun, Quad Autocannon Mod, Superflow Nata, Secret Chimaki, Ultrapure Rocks): full names since the narrow letters (D17).
- [x] arm9:0E8050 - "[item] or [item] is required!" fits its two lines.
- [x] arm9:109EA0 - まひ stays "Numb" on the status screen (`docs/style-reference.md`): its badge is 24 px wide and the two must match. The battle log, the gas and the cure say paralysis.
- [x] Keyboard labels - replaced by D18: the tabs are ABC / abc / Hira / Kata; "sm" (small kana) stays short (D17).
- [x] d12ohro00:36 - the Japanese has two mistyped page stops (full-width `＄ｋ`); the English has real ones, so the joke gets its pause. Lint reads `＄ｋ` as `$k`.
- [x] arm9:0ED240, 0ED264, 105270 - "Durability/Ammo" and "Badly Damaged" fit: seen in the scenes `ammo_worn` and `repair_broken`.
- [x] t01deki04:29, :37 - Tsunade's spacing and her own name for "I".
- [x] t02toro09:26, :29 - Fang says "kid", as elsewhere.
- [x] t02toro00:108 - the letter to Ikura without the repeated words.
- [x] t02toro06:1 - one "huh?".
- [x] t03fura00:78, :79 - Leoni's refusal has one wording.
- [x] t03fura01:31 - the perfume seller keeps her "ye".
- [x] t03fura06:52, :53, :127, :128 - the trade says "bag" and "pouch", as the items do.
- [x] d02redb00:34 - Fang looks for "him", the cook.
- [x] d15furi03:203, t01deki05:63, t03fura01:203, t04sabu03:133, t06kuat01:78 - inn-room lists end in "Cancel".
- [x] d15furi05:3 - "I oughta do somethin' to thank ya."
- [x] item/63:0 - names the Grated Yam Recipe, which this script teaches (a copy-paste slip in the Japanese; reason in `script/term_ok.txt`).
- [x] itemguid:225 - "A canister", as the item is called.
- [x] h02raku00:34 - Cowrie goes "fishing for my dinner".
- [x] arm9:0DD77C - "fires all guns!" everywhere.
- [x] arm9:0E7C68 - "No app could be extracted from [monster]!"
- [x] arm9:0E9550 - "This item can't be handed over."
- [x] skill/24_2_2:0 - the grade 高級 is "High-Class".

## Phase 7 reviews

The changed chapters were reviewed again, in four rounds. About 85 lines were changed for them, among them the monster names that
contradicted their pictures (Grub Vulcan, Bombdelion) and "wrench" for "spanner".

- [x] Ruled: kept as they are. Each new review of the same text finds other wording it would change, so the text now changes only for
  a Critical or Important finding, or for something the tour shows. The last round's Minor points, all of them wording: t00suto09:39, :47;
  h00nohj01:18; t01deki02:51, :95; h13teik00:43, :61; t03fura03:8; t06kuat04:6, :21; d10ibun02:4 ("Do Nothing" with a capital, the
  same in six scenes); d00made00:9, :39; h03baro00:2; d11mute04:2; d11mute05:3; d17last02:15, :21; world00:26, :27; skill/32_0_0:2;
  itemguid:258, :459, :1334.
