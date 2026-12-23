"""chapters.py: play sessions for the agent playtesters (skill references/emulator-qa.md, docs/playtester-brief.md).

  python -X utf8 tools/debug/chapters.py list                 the starts
  python -X utf8 tools/debug/chapters.py start NAME SESSION   a play.py session at that start, cheats on; prints the first shot
  python -X utf8 tools/debug/chapters.py start ROOM SESSION [--need FLAG..] [--flags FLAG..] [--party N..] [--ride N] [--door N] [--at WORD]
                                                              the same in any room: --need also sets all a flag needs before it
  python -X utf8 tools/debug/chapters.py guide CHAPTER        the chapter's events and ways between rooms, for its playtester
  python -X utf8 tools/debug/chapters.py original SESSION STEP the same start and presses on the Japanese ROM, beside that step's shot
  python -X utf8 tools/debug/chapters.py check               every start gives a room one can act in -> work/playtest/starts/
A start has the story flags the chapter's events want from earlier chapters (tools/debug/story.py), and no flag its own events set.
A session is bound to the ROM it was made with: work/playtest/rc.nds, the copy of the build that `check` makes, so that rebuilding
disturbs nobody's game (--rom for another; the build itself while there is no copy).
"""
import argparse
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

from PIL import Image

HERE =Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[1:1] = [str(HERE), str(ROOT / "tools")]
import pys  # noqa: E402
import story  # noqa: E402
from scenes import AREAS  # noqa: E402
from skill import SKILL  # noqa: E402
from textfiles import ROM  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
BUILD, RC = ROOT / "build/metalsaga_en.nds", ROOT / "work/playtest/rc.nds"
# The opening and the farm are over and the world is open: what the game's own switch "Watch the Storm Stone opening?" (t00suto00, a
# leftover of the makers) sets when the answer is no, but 129, Jesse's lessons in Storm Stone.
OPENED = [1, 2, 5, *range(110, 129)]
JESSIE, POCHI, LEONI, MEG, MARION, SURGE = range(1, 7)
# name: (chapter of docs/synopsis.md, room, people, flags to set with all they need)
STARTS = {
    "farm_seed": (1, "h00nohj01", [], [1208, 1264]),
    "farm_surge": (1, "h00nohj01", [SURGE], [1208, 1213]),
    "farm_ingrid": (1, "h00nohj00", [], [1208, 1216, 1221]),
    "farm_end": (1, "h00nohj00", [], [785]),
    "stormstone": (2, "t00suto00", [JESSIE], []),
    "swamp": (2, "d03osen00", [JESSIE], []),
    "drowntown": (3, "t01deki00", [JESSIE], []),
    "dogs": (3, "d04inun00", [JESSIE], []),
    "killerhills": (3, "d05biru00", [JESSIE, POCHI], []),
    "ambush": (4, "h10tore00", [JESSIE], []),
    "toro": (4, "t02toro00", [], []),
    "cave": (5, "d07umin00", [LEONI], []),
    "ferry": (5, "h13teik00", [LEONI], []),
    "smallgreen": (5, "h04tens00", [LEONI], []),
    "eyeball": (5, "h05tets00", [LEONI], []),
    "flamingo": (6, "t03fura00", [LEONI], []),
    "quattro": (7, "t06kuat00", [MARION], []),
    "redvalley": (7, "d02redb00", [MARION], []),
    "factory": (7, "h08kohj00", [MARION], []),
    "subwai": (8, "t04sabu00", [], []),
    "anthill": (8, "h09ariz00", [MARION], []),
    "chasm": (8, "d10ibun00", [MARION], []),
    "statues": (8, "d09seki00", [MARION], []),
    "desert": (9, "d00made00", [MEG], []),
    "oasis": (9, "h01oasi00", [MEG], []),
    "bridge": (9, "h03baro00", [MEG], []),
    "falls": (9, "h11taki00", [MEG], []),
    "killerhouse": (9, "h12kira00", [MEG], []),
    "cape": (10, "h07ssmi00", [LEONI], []),
    "paradise": (10, "h02raku00", [LEONI], []),
    "phantom": (10, "h06mabo00", [LEONI], []),
    "geoglyph": (10, "d01chij00", [LEONI], []),
    "rockets": (10, "d08roke00", [], []),
    "aurora": (10, "d12ohro00", [MEG], []),
    "hellhole": (10, "d13heru00", [MEG], []),
    "santa": (11, "t08sant00", [SURGE], []),
    "freezer": (11, "d15furi00", [SURGE], []),
    "invincible": (11, "d11mute00", [SURGE], []),
    "fortress": (12, "d17last00", [SURGE, POCHI], []),
    "delta": (12, "d16deru00", [SURGE, POCHI], []),
}


@lru_cache(None)
def scripts(chapter):
    """The scene names' beginnings of a chapter, from docs/synopsis.md."""
    row = re.search(rf"^## {chapter}\. .*\nscripts: (.*)$", (ROOT / "docs/synopsis.md").read_text("utf-8"), re.M)
    return tuple(p[7:].split("*")[0] for p in row[1].split() if p.startswith("scenes/"))


def before(chapter, extra):
    """The story flags on at the start of a chapter: what its events want from outside it, the farm's raid, and `extra`."""
    made, _ = story.places()
    mine = [r for r in made if r[0].startswith(scripts(chapter))]
    own = {r[3] for r in mine if r[4]}
    off = {f for r in mine for f, on in r[5].items() if not on}
    outside = {f for r in mine for f, on in r[5].items() if on} - own
    flags = [] if chapter == 1 else [f for f, _ in story.need(sorted(outside)) if f not in own | off]
    return sorted({*OPENED, *flags, *(f for f, _ in story.need(extra))})


def lua(value):
    if isinstance(value, (list, tuple)):
        return "{" + ",".join(map(lua, value)) + "}"
    return f"'{value}'" if isinstance(value, str) else str(value)


def start(session, rom, room, flags, party, ride, door, cheats=("GOD", "WIN", "NOENC"), at=None):
    """Warp there from a cold boot, keep the state, and open a play.py session on it. -> (exit code, output)"""
    session = Path(session)
    if (session / "rom.txt").exists():
        return 1, f"{session} is a session already: take another folder"
    boot = session / "_boot"
    shutil.rmtree(boot, ignore_errors=True)
    boot.mkdir(parents=True)
    want = {"room": room, "door": door, "flags": flags, "party": party, "full": "true"}
    table = "{" + ",".join(f"{k}={v if k == 'full' else lua(v)}" for k, v in want.items())
    table += (f",ride={ride}" if ride else "") + (f",at={at}" if at is not None else "") + "}"
    state = session / "0000.dst"
    r = subprocess.run([*PY, f"{SKILL}/scripts/emu.py", str(rom), "--out", str(boot), "--frames", "900", "--script", "tools/debug/chapter.lua",
                        "--var", f"CHAPTER={table}", "--var", "RICH=1", "--state-out", str(state)],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    log = (boot / "log.txt").read_text("utf-8") if (boot / "log.txt").exists() else ""
    if r.returncode or not state.exists() or "SCENE_OK" not in log:
        return 1, (r.stdout + r.stderr + log)[-600:]
    # what play.py writes for a new session, without a second emulator run (runs queue for the machine's emulator slots)
    with Image.open(boot / "final.png") as shot:
        shot.resize((shot.width * 2, shot.height * 2), Image.NEAREST).save(session / "0000.png")
    (session / "rom.txt").write_text(str(Path(rom).resolve()), "utf-8")
    cheat = ["--script", str(HERE / "cheat.lua"), *(x for v in cheats for x in ("--var", f"{v}=1"))]
    (session / "script.txt").write_text("\n".join(cheat), "utf-8")
    (session / "log.tsv").write_text("0000\tstart\t1 -\n", "utf-8")
    return 0, str(session / "0000.png")


def scene_start(room, word):
    """The word to start at so that the event at `word` plays: the beginning of the innermost if around it that has a message before
    it (the middle of a statement would crash the game: its operands are pushed first)."""
    ops = story.walk(dict(pys.scenes())[room], 0)
    ends = [(i + 2, i + 1 + pys.signed(arg[0])) for i, op, arg, _ in ops if op == story.JZ]
    around = sorted((lo for lo, hi in ends if lo <= word < hi), reverse=True)
    says = [i for i, op, arg, _ in ops if op == story.STMT and arg[0] == 0]
    return next((lo for lo in around if any(lo < s <= word for s in says)), around[-1] if around else 0)


def begin(name, session, rom, a=None):
    if name in STARTS:
        chapter, room, party, extra = STARTS[name]
        return start(session, rom, room, before(chapter, extra), party, None, 1)
    flags = OPENED + [f for f, _ in story.need(a.need)] + a.flags
    return start(session, rom, name, sorted(set(flags)), a.party, a.ride, a.door, a.cheats,
                 None if a.at is None else scene_start(name, a.at))


def original(session, step):
    """Replay a session made by start() on the Japanese ROM up to `step`; the two shots side by side."""
    session = Path(session)
    table = re.search(r'(\{room=.*\})\]=\], "=--var CHAPTER"', (session / "_boot/_run.lua").read_text("utf-8"))[1]     # as emu.py wrote it
    rows = [ln.split("\t") for ln in (session / "log.tsv").read_text("utf-8").splitlines()]
    route = ";".join(["900 -", *(r[2] for r in rows if 0 < int(r[0]) <= step)])
    out = session / f"_jp{step:04}"
    long = lambda r: sum(int(s.split()[0]) for s in r[2].split(";"))  # noqa: E731
    end = 900 + sum(long(r) for r in rows if 0 < int(r[0]) <= step)
    last = next(long(r) for r in rows if int(r[0]) == step)
    shots = ",".join(str(n) for n in range(end - last, end, max(3, last // 50)))      # the step itself, about 50 pictures -> f*.png
    cheats = [a for a in (session / "script.txt").read_text("utf-8").splitlines() if "=" in a]
    r = subprocess.run([*PY, f"{SKILL}/scripts/emu.py", str(ROM), "--out", str(out), "--route-str", route, "--shots", shots,
                        "--script", "tools/debug/chapter.lua", "--script", "tools/debug/cheat.lua", "--var", f"CHAPTER={table}", "--var", "RICH=1",
                        *(x for c in cheats for x in ("--var", c))], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        return r.returncode, (r.stdout + r.stderr)[-600:]
    pair = Image.new("RGB", (1028, 768), "purple")
    pair.paste(Image.open(session / f"{step:04}.png").convert("RGB"), (0, 0))
    pair.paste(Image.open(out / "final.png").convert("RGB").resize((512, 768), Image.NEAREST), (516, 0))
    pair.save(out / "pair.png")
    return 0, str(out / "pair.png")


def guide(chapter):
    pre = scripts(chapter)
    names = {v: k for k, v in AREAS.items()}
    print(f"# Chapter {chapter}: starts")
    for name, (n, room, party, extra) in STARTS.items():
        if n == chapter:
            print(f"- {name}: {room}, story flags on: {' '.join(map(str, before(chapter, extra)))}")
    print("\n# Ways that scripts open (room -> area, room, door)")
    for name, sc in pys.scenes():
        if name.startswith(pre):
            for k in range(len(sc.funcs)):
                for i, text in pys.lines(sc, k):
                    if text.startswith("warp") and (m := re.search(r"\((\d+), (\d+), (\d+)\)", text)):
                        area, room, door = map(int, m.groups())
                        print(f"- {name} -> {names.get(area, area)}{room:02} door {door}")
    print("\n# Events (where, what it does, flags it wants, the message before it)")
    for row in story.places()[0]:
        if row[0].startswith(pre):
            print("- " + story.shown(row).replace("\t", " | "))


def check(rom):
    out = ROOT / "work/playtest/starts"
    if Path(rom) == RC:                     # a new round: the build of now is the release candidate
        shutil.copy(BUILD, RC)
    shutil.rmtree(out, ignore_errors=True)
    with ThreadPoolExecutor(6) as pool:
        got = dict(zip(STARTS, pool.map(lambda n: begin(n, out / n, rom), STARTS)))
    bad = [f"{n}: {text.strip()[-200:]}" for n, (code, text) in got.items() if code]
    print(f"{len(STARTS) - len(bad)} of {len(STARTS)} starts made")
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("list", "start", "guide", "check", "original"))
    ap.add_argument("name", nargs="?")
    ap.add_argument("session", nargs="?")
    ap.add_argument("--rom", default=str(RC if RC.exists() else BUILD))
    ap.add_argument("--need", type=int, nargs="*", default=[])
    ap.add_argument("--flags", type=int, nargs="*", default=[])
    ap.add_argument("--party", type=int, nargs="*", default=[])
    ap.add_argument("--ride", type=int)
    ap.add_argument("--door", type=int, default=1)
    ap.add_argument("--at", type=int, help="play the event at this word (the last number of ROOM:0:WORD in the guide), from the start of its scene")
    ap.add_argument("--cheats", nargs="*", default=["GOD", "WIN", "NOENC"], help="cheat.lua's switches for a room start (none: --cheats)")
    a = ap.parse_args()
    if a.what == "list":
        print("\n".join(f"{n}\tchapter {c}\t{room}" for n, (c, room, _, _) in STARTS.items()))
    elif a.what == "guide":
        guide(int(a.name))
    elif a.what == "original":
        code, text = original(a.name, int(a.session))
        print(text)
        sys.exit(code)
    elif a.what == "check":
        if bad := check(a.rom):
            sys.exit("FAILED\n  " + "\n  ".join(bad))
    else:
        code, text = begin(a.name, a.session, a.rom, a)
        print(text)
        sys.exit(code)


if __name__ == "__main__":
    main()
