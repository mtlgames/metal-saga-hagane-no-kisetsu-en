# Polish

Minor points left from the reviews. Tick each one in phase 7, fixed or ruled.

- [ ] arm9:0E96E8..0E9944 - the compare and equipment screens have 34 px for a stat name, so they say Life / Armor / Aim / Dodge / Type / Manly where the rest of the game says Durability / Defense / Accuracy / Evasion / Element / Manliness (D14). Try to widen that column in the engine; if it can't be done, the short labels stay.
- [ ] arm9:0ED240 - "Life/Ammo" (56 px) heads the column that 0ED248 calls "Durability": the two should use one word.
- [ ] arm9:0ED264, 105270 - "Battered" (56 px) is "Badly Damaged" in the shop texts.
- [ ] arm9:105238 - "Gun" beside "Cannon"; "Machine Gun" is 61 px and the box holds 58.
- [ ] arm9:0ED2CC - "Machine Gun" without "Type", unlike its neighbours; 91 px and the box holds 84.
- [ ] t_item_name:363 - "Quad Autocannon Mod" is "Custom" on every other `改` part; "Quad Autocannon Custom" is 126 px and the part box holds 118.
- [ ] h_item_name:456, 464 - "Superflow Nata" and "Secret Chimaki" drop "de Doco" and "South Sea", which their plain versions have (118 and over 111 px; the item box holds 106).
- [ ] arm9:0EA63C, h_item_name:297 - "Ultrapure Rocks" is a drink on the rocks; "Ultrapure on the Rocks" is 115 px and the item box holds 106.
- [ ] arm9:0E8050 - "[item]/[item]: one of them is needed!" is stiff; "[item] or [item] is needed!" takes three lines in a two-line box.
- [ ] d12ohro00:36 - the Japanese has two mistyped page stops (full-width `＄ｋ`), so the joke prints on one page. Real `$k` codes there would restore the pause.
