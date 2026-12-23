# Metal Saga: Hagane no Kisetsu (Nintendo DS) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Build:    `python -X utf8 tools/build.py`  -> build/metalsaga_en.nds (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/metalsaga_en.nds --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Setup:    `python -X utf8 tools/setup_check.py`  (build, doctor, smoke)
- Debug tool: `python -X utf8 tools/debug/regen.py` proves all scenes, saves and the string viewer (4 min; states in `work/states/`). One scene, any string, save editing: `docs/re/debug-tool.md`. New scenes go in `tools/debug/scenes.py`.
- Boxes:    `python -X utf8 tools/boxcheck.py` (marker build, every text box); `python -X utf8 tools/textfit.py [ID..]` (does the English fit); `python -X utf8 tools/tour.py REGEX` (scenes and what they drew). Details: `docs/re/engine.md`.
- Text:     `python -X utf8 tools/batches.py fix FILE.tsv` (checked edits: `id<TAB>English`); `python -X utf8 tools/translated.py` (phase-6 check: lint, pictures, story pass); `python -X utf8 tools/inserted.py` (phase-7 check: both checks, the ROM diff, the name keyboard, `docs/polish.md`). Pictures: `tools/gfx.py`, brief in `docs/graphics-brief.md`.
- QA:       `python -X utf8 tools/qa.py check` (phase-8 check). After any change to the build: `qa.py strings`, `tour en`, `sheets`, `gate`, then the reviewers it names (`docs/re/debug-tool.md`).
- Playtest: `python -X utf8 tools/debug/chapters.py start|guide|original ..` (sessions with story flags; `docs/re/debug-tool.md`, brief in `docs/playtester-brief.md`). Findings go in `docs/bugs.md`.
- Release:  `python -X utf8 tools/release.py --version X.Y [--force]` -> `release/` (3 minutes; every gate, patch, zip; never publish without the user)
- Clean:    `python -X utf8 tools/clean.py` (lists rebuildable/downloadable files; `--yes` deletes)
- Fresh clone: `git config core.hooksPath tools/hooks`, `pip install ndspy pytest numpy pillow keystone-engine capstone`, then `fetch_emu.py desmume --version qa-5` and `fetch_emu.py xdelta3 --version v3.1.0` (skill `scripts/`).

## Paths
- Original ROM: `rom/Metal Saga - Hagane no Kisetsu (Japan).nds` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: this repo's own copy in `tools/desmume/` (DeSmuME QA fork qa-5; gitignored; URL in its `SOURCE.txt`; default settings). Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/*.json` (`tools/script.py`; format in `docs/re/text.md`). Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- **Run the emulator headless only** (`emu.py` picks `desmume-headless.exe` by itself).
- Write the ROM only through `tools/ndsimage.py`: ndspy's `save()` and the skill's `ndsrom.py` aren't byte-exact on this dump.
- Menus are touch only: Start does nothing on the title screen. `emu.py --selfcheck` needs `--mash-key t128,54`.
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
