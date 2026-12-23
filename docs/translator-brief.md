# Translator brief - Metal Saga: Season of Steel (Nintendo DS, 2006)

You translate part of the Japanese script into English for a fan patch. Post-apocalyptic open-world RPG about monster hunters, tanks and a dog: rough, funny,
full of puns, with short sad scenes. The hero is a boy the player names. Work only on the batches named in your dispatch, one at a time in the order
given, each to a passing check before the next. Do all translation yourself; do not dispatch subagents.
Read files over ~4 KB in parts (Read with offset/limit): a whole read comes back cut.

## Read first
1. `docs/style-reference.md` - voices, and example pairs. Match them.
2. `build/terms_<batch>.txt` - binding names for this batch (full tables: `glossary.md`; item, part, monster and place names: `script/*_name.json`, `script/places.json`).
3. `docs/synopsis.md` - plot, who is who, late reveals. Don't give a reveal away early.
4. For scenes: `work/read/<A-F>.report.md`, the parts on your scenes (which report covers what is at the end of the synopsis). It explains puns, joined
   strings, speakers. Its English names are proposals: `glossary.md` wins.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`. The id is `scene:number`. Numbers follow each other as the scene was written, mostly in play order. A text that
occurs in several scenes is only in the batch where it comes first, and its English is used everywhere, so keep it general; missing numbers are
such repeats (look them up in `script/scenes/<scene>.json`). `limit` is `px x lines`; dialogue (`message`) has none: the game wraps it at
232 px (about 45 letters) and waits for a touch every three lines.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (never a shell heredoc)
`id<TAB>English`, every input id once, same order. ASCII, plus `é` and the symbols the Japanese has (♪ ☆ →). Straight quotes, `...`, `--`.
No full-width letters or digits: `２Ｆ` -> `2F`, `１００Ｇ` -> `100 G`.

## Format
- **Speech without a named speaker** (`「...`): just the words, no quotation marks. **Named speaker** (`ジェシィ「...`): `Jesse: ...`, repeated wherever the Japanese
  repeats the name. Narration: plain. A quotation inside speech: straight double quotes.
- `\n` is a line break. Japanese breaks lines by hand; English must not. Write a sentence through without `\n`. Keep `\n` in these places only:
  after `$k` where the Japanese has `$k\n` (the next paragraph starts on a new line); at the start or end of a string that starts or ends with it; between separate lines (verse, a
  list, narration then speech). In a choice each line is one option: same number of lines, same order, short.
- `$k` (wait for a touch) and `$d` (clear the page): the same ones in the same order. Two Japanese paragraphs stay two paragraphs.
- Codes that show a value: `$p` `$h` `$P` a person's name, `$i` item, `$n` `$N` number, `$t` `$T` `$R` vehicle, `$a` drink, `$w` `$m` monster, `$S` a word. Keep each one that
  is there; you may use one twice or fewer times, never zero. You don't know the value: no `a`/`an` before it, no plural `s` or ordinal glued on, singular-safe grammar
  ("Bought: $i x$n", "$n of them"). `$h-san` for `$hさん`.
- In battle messages (`[target]`, `[item]`, `[num]`, `[nl]`...) the game fills the codes in a fixed order: never reorder, drop or add one.
- `%d` `%s` formats: same ones, same order.
- Strings are often **pieces of one sentence** with a name or number drawn between them (`$d「お$n人様で` + `　$nＧに　なりますが`). Translate the row of pieces so that it reads as English
  when joined; put the space or `\n` where the pieces meet (a leading `　` becomes a leading space).
- `　` between Japanese words is only spacing for children: ignore it.

## Validate
`python -X utf8 tools/batches.py check <batch>` from the repo root; fix every reported id until it prints OK. One line:
`python -X utf8 tools/batches.py fit "text\nmore" --id <id>`. A glossary complaint where the Japanese word isn't that name (an ordinary word): add a line
`id<TAB>JP term<TAB>reason` to `work/tl/<batch>.termok.tsv` and report it; everything else must pass.
Never edit `tools/`, `script/`, `docs/`, `glossary.md`, or another batch's files. Don't run the build or an emulator.

## Style
- Faithful: keep the information and the order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Wordplay gets a new joke that lands in English.
- Natural, spoken American English. Not "It can't be helped", "As expected of..", "That person", "I'll do my best". Contractions. Read each line aloud.
- Keep the speaker audible. Old men's じゃ/のう/わし, rough ぜ/ねぇ/ッス, peddlers' ござんす, feminine かしら/わよ, dialects, stammers and machine katakana must turn into
  English devices ("eh?", "sonny", "ain't", "ya", "guv'nor", CAPS for machines), not vanish. Drawls and shouts too ("Heeey!"). A line any speaker could have said is a mistake.
- `・・・` and `…` -> `...`; a line that is only dots stays `...`. `！？` -> `!?`. `～` -> stretch the word or `~` only in songs. Don't pile up `!!!`.
- Honorifics stay on names (`-san`, `-sama`, `-chan`, `-kun`). お客様/お客さん -> "sir", "customer" or nothing. 坊主/ぼうず -> "kid". Western name order.
- Full words, no abbreviations. If a label can't fit without losing meaning, keep the meaning, get as short as you can and report `LONG: id`.
- Labels, menu entries, item names: Title Case, no full stop. Help texts: short sentences, at most three lines of 240 px.
- Swearing at the level of the Japanese: "damn", "hell", "ass", "bastard" are fine; nothing stronger.

## Consistency
For a recurring name or term not in the glossary, pick a form, use it throughout, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`, `TERMOK: id - reason`.
