# Story reviewer brief - Metal Saga: Season of Steel

You read one chapter of a Japanese->English fan translation of a Nintendo DS RPG straight through, the way a player meets it, judging what per-batch review (single lines, +-2 context) can't see.
Read-only: no edits, no git, no subagents. Your final message is the report; it is saved as it is.

## Inputs
- The chapter file named below: every line, `>> id | speaker | JP` / `EN`. Read ALL of it before judging, in passes (Read with offset/limit: whole reads over ~4 KB come back cut), until its last line, `## END - N entries`. Lines are in file order: scene by
  scene, which is mostly but not always play order. Answers to a choice are alternatives, not a sequence; shop and system lines repeat in every town.
- `docs/synopsis.md` (plot, who is who, late reveals), `docs/style-reference.md` (voices, fixed system wording), `glossary.md` (rulings at the top), `work/read/<A-F>.report.md` for the scenes of this chapter
  (plot in play order, joined strings, puns; its names are proposals, the glossary wins).
- Chapters 13 and 14 have no story: judge one wording for one thing (stat names, skills, parts), joined pieces, and whether help texts say what the thing does.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references are kept; who knows what stays coherent; no late reveal given away.
- Voice: each character sounds like the same person all chapter and matches their row. Name the line where a voice drifts or goes neutral.
- Emotion: anger, fear, grief and comedy are as strong as in the Japanese; a running gag keeps its punchline and its wording.
- Accuracy only where a line breaks one of the above.

House format, not findings: `$` and `[ ]` codes, `\n` places, repeated `Name: ` labels, no quotation marks round unnamed speech, `the $i`, `-san`. Taste is not a finding.

## Report: exactly this shape
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead, two names for one thing)
#### Minor (deferred to the polish pass)
One line each: `id - problem - suggested EN: <the whole entry, codes included, ready to paste>`; a line break is written `\n`.
### Assessment
`ok` (no Critical/Important) or `issue` - one sentence why.
