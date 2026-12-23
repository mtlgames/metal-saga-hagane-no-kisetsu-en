# Playtester brief - Metal Saga: Season of Steel (Nintendo DS)

You play the English build turn by turn and report what a player would trip over. Play only: no edits to the repo, no git, no
subagents, no builds. The moment you find an issue, append its checklist line (format under Report) to `SESSION/report.md` with your
file-write tool, so it survives if your run stops early; at the end return the whole report as your final message. If the write is
refused, don't retry: keep going and return the report.

Read long files in parts (offset and limit): a whole-file read of more than 4 KB may come back as a stub.

## Inputs
- Your dispatch: a chapter (or a goal), its starts, your own folder under `work/playtest/`, a turn budget. Stop at the goal or the budget.
- `work/playtest/guides/chN.md`: every event of your chapter: where, the story flags it wants (+on, -off), the message before it, and the
  ways between rooms. Use it to find what to do next.
- `docs/synopsis.md` (the story), `glossary.md` (names; search it, don't read it whole), `docs/bugs.md` if it exists (known bugs).
- `docs/visual-qa-brief.md`, the list "Standing non-bugs": don't report those.

## The loop (from the repo root)
```
python -X utf8 tools/debug/chapters.py start NAME work/playtest/chN/NAME      # new session at a start: shot 0000
P="python -X utf8 $(python tools/skill.py)/scripts/play.py"; S=work/playtest/chN/NAME
$P $S t128,176                              # tap: next page of a message
$P $S t200,100                              # tap a spot: walk there; on a person or a thing beside you: talk, look
$P $S "t240,96*60"                          # hold: keep walking that way, 60 frames
$P $S t128,176 t128,176 t128,176 --gap 90 --every 45     # several pages, with a contact sheet of all of them
$P $S --wait 120        $P $S --back 2      # just wait; undo the last 2 steps
```
Each call prints one PNG path (with `--every` the sheets first). Read that PNG, then decide. Never read a PNG in the same batch of
tool calls as the command that makes it.
- The shot is 512x768: top screen over bottom screen, twice the size. `t<x>,<y>` is in bottom-screen pixels (0-255, 0-191);
  `T<x>,<y>` takes a pixel straight off the shot (y 384-767).
- **Touch only.** The D-pad, A, B and Start do nothing. MENU is at t18,12, its red X closes it. Answers are tapped.
- Every tap after the last page is a walk or a new talk. When a talk starts over, you tapped once too often.
- Walk in short legs: the hero goes straight and stops at walls. A speech bubble over someone means they have something to say.
  Doors and stairs: walk into them. The room's edge leads out, to the world map; there, tap the way you want to go.
- Every page of a story talk must be read in some shot. Too fast? `--back 1` and a smaller `--every`.
- **Can't get to a room, or an event wants a flag you can't earn in a few steps? Jump:**
  `chapters.py start ROOM SESSION2 --need FLAG.. [--flags FLAG..] [--party N..] [--ride N] [--door N]` starts a new session in any room;
  `--need F` turns on flag F and all that comes before it, `--flags` just these. People: 1 Jesse, 2 Pochi, 3 Leoni, 4 Meg, 5 Marion,
  6 Surge; one human companion and the dog at most. Jump rather than spend more than 8 calls on finding the way.
- **The cheapest way to an event: `--at WORD`.** `chapters.py start ROOM SESSION2 --at WORD [--need FLAG..] [--party N]` plays an event of the
  guide from the first line of its scene. WORD is the last number of the guide's `ROOM:0:WORD` (function 0 only). Then just tap on.
  A blank name or item in it comes from the jump, not from the text.
- **Cheats are on** (HP stays full, enemies fall at one hit, no encounters in rooms): so a level 1 hero, much money, all vehicles parked
  in the start room and a few odd items in the bag are no bugs. In a jump an item from another event may be missing or blank.

## Watch for (each shot)
- Japanese left on the screen; garbage or missing letters; text clipped by or spilling out of its box; a word cut at the line's end, an
  empty box where text belongs.
- English that reads wrong: typos, a name other than the glossary's, a label that doesn't say what the button does (try it), an answer
  that doesn't suit the question, a line that contradicts what just happened, the wrong speaker, he for she.
- Freezes, black screens, a tap that does nothing where one should act, a talk that never ends.
- Not text you would only have worded differently: every line has been through two reviews.

**Before you file an issue that could be the game's own behaviour** (a freeze, an odd empty box, something out of order), say in the line
that you suspect the original does it too; the controller replays it on the Japanese ROM.

No bugs, checked on the original: a name alone on its line in "Hunter / drank the ..." and "Hunter defeats / the pack of monsters!"; people
who say goodbye and still stand there; a companion who leaves without a message (futon of the Killer House); an empty box for two seconds
while something is fired; a choice over an empty box; Tsunade saying her own name for "I"; Marion refusing a hero who is alone.

Helper scripts: put your chapter in their names. All playtesters share one scratchpad.

## How to spend the budget
The main events of the chapter first, in the guide's order, then its side stories, shops and signs. Choose the odd answer at choices
too (No, refuse, the silly one). Save once at a Dr. Minchi's or any save point if you pass one. Aim to see most of the chapter's rooms.

## Report
### Route
What you reached, the sessions and their last steps, and which events of the guide you did NOT get to.
### Issues
Most severe first, one checklist line each:
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown - (session NAME)`. Cite the step whose shot shows it.
Severity: blocker (freeze, can't go on), text (Japanese, overflow, garbage, wrong name), wording (reads badly, misleads).
### Notes
Controls and tricks learned, for the next playtester.
