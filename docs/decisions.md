# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-24 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-24 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-24 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-24 | Abbreviations | engine work first (default), abbreviate | Skill default: full names and terms, engine work first (not asked). |
| D5 | 2026-12-24 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards). The original Japanese logo stays only if it has no official English version. |
| D6 | 2026-12-24 | Specs and plans | need approval, pre-approved | Pre-approved; keep going through checkpoints. Never run `gh release create` or change the repo's visibility: the run ends at a built, verified release zip. |
| D7 | 2026-12-24 | Review agent for independent reviews | claude, codex, opencode, antigravity | `claude:claude-opus-5-6:high`, run with the skill's `review_agent.py` (the harness's setting; it wins over this file). |
| D8 | 2026-12-24 | Emulator window or headless | - | **Agent's default, not asked:** headless only, as the user ruled in a sibling project. The emulator window's own keyboard input was therefore not tried; scripted touch input is proven by `--selfcheck`. |
| D9 | 2026-12-24 | English title | - | **Agent's default, from D2 and D5:** "Metal Saga: Season of Steel", the official title of the remaster announced in 2026 ([Wikipedia](https://en.wikipedia.org/wiki/Metal_Saga:_Season_of_Steel), [RPG Site](https://www.rpgsite.net/news/21035-metal-saga-season-steel-getting-remaster-for-switch-2-playstation-4-5-pc)). So the Japanese parts of the title logo are redrawn too. No earlier fan patch was found (four searches). |
| D10 | 2026-12-24 | Font | keep the 6 px half-width set, proportional | **Agent's default, from D4:** proportional, from the game's own letters (`docs/re/engine.md`). Letters average 5 px, so more text fits without abbreviations. Word wrap, page stops and longer strings came with it. |
| D11 | 2026-12-24 | Names that carry a joke or a riddle | Hepburn (D2), or an English name that does the same job | **Agent's default, from the skill's rule that jokes keep their punch:** English names that work: Shilling / Skilling (look-alike katakana, with decoys Shelling, Skelling, Schilling), Crown / Silvertooth (the safecracker riddle), Sunset, Palmtree, Cowrie, Aubergina, Flippork, Matchiko, Drowntown, Swamba, Wardrobeast. Every other invented name: the English or foreign word it was made from, else Hepburn. |
| D12 | 2026-12-24 | Speaker labels | keep `Name「`, or `Name: ` | **Agent's default:** `Name: ` at each place the Japanese has one, no quotation marks. |
| D13 | 2026-12-24 | Series terms | new wording, or the English *Metal Saga* (PS2, 2006) | **Agent's default, from D2:** the official PS2 wording where the same thing exists (Hunter, Mechanic, Soldier, Chassis, C-Unit and so on; list in `glossary.md`). |
| D14 | 2026-12-24 | Labels with too little room | abbreviate, or a shorter word | **Replaced by D17.** **Agent's default, from the no-abbreviations rule:** a shorter whole word (Life for Durability, Armor for Defense, Battered for Badly Damaged). They are listed in `docs/polish.md`; phase 7 tries to widen the boxes first. |
| D15 | 2026-12-24 | ブラインドタッチ, a skill that blinds | Touch Typing (the real term), or Blind Typing | **Agent's default, from the skill's rule that jokes keep their punch:** Blind Typing. The pun hints at what the skill does. |
| D16 | 2026-12-24 | チビッコハンター, Fang's jab that Meg repeats | Pint-Size, or Itty-Bitty | **Agent's default:** Itty-Bitty in both scenes, so the callback works. |
| D17 | 2026-12-24 | Labels with too little room (again: the phase-6 review counted two names for one stat as a fault) | keep the shorter words, or draw the full word smaller | **Agent's default:** the full word, in a second set of narrow letters (about 4 px each, `docs/re/engine.md`), so every stat, part and state has one name everywhere. Only the keyboard tabs Hira / Kata / sm stay short: "Hiragana" is 28 px in narrow letters and the tab holds 27. |
| D18 | 2026-12-24 | The name keyboard | open the old ABC page first, or make it fit English | **Agent's default, from the no-abbreviations rule:** pages ABC / abc / Hira / Kata (it opens on ABC), names in the English letters. A name is up to 10 letters for a person and 15 for a vehicle (was 5 and 7), as long as it fits its boxes (62 and 84 px). The Kanji page went: English names need its tab more, for small letters. |
