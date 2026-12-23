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
