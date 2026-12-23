"""boxcheck.py: phase 5's check. The marker ROM boots, and every text group's box shows one of the group's own strings.

  python -X utf8 tools/boxcheck.py [--jobs 12] [--shots]
1. builds build/marker.nds (each string shows its id and a ruler, tools/marker.py) and boots it (emu.py --smoke)
2. goes to every screen of tools/routes/boxes.tsv and reads from the draw log which strings were drawn there
3. each group of docs/boxes.tsv: a string of the group (or of the group in its "seen by" column) was drawn on the screen
   its shot is of
   Also: messages joined in one window type every letter once, and never more than 3 lines without waiting for a touch
4. the skill's boxes.py: every group has a row and a shot (whether English fits is tools/textfit.py's job, in check.py)
--shots also writes the screens to docs/boxes/ (after a change of the font, the engine or the routes; look at them).
About a minute. Exit 1 on any failure.
"""
import argparse
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import marker  # noqa: E402
import script  # noqa: E402
import textgroups  # noqa: E402
import tour  # noqa: E402
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
ROUTES, BOXES, OUT = ROOT / "tools/routes/boxes.tsv", ROOT / "docs/boxes.tsv", ROOT / "work/boxes"
STOPS = ROOT / "tools/routes/stops.json"        # English for the two scenes that join messages in one window
TOUCHES = "400 -;" + "6 t128,176;170 -;" * 4 + "60 -"
TAG = re.compile(r"(?<![a-z.])([ahtmpiknrcxy][0-9a-z]{1,3})(?= [0-9%]|$|\|)")
# scene strings show only their number: typed letter by letter, or drawn by the choice box (0x0207CDB4)
SCENE = {"message": ("t", 0, 0xFFFFFFFF, re.compile(r"^\d+ The quick")),
         "choice": ("012e",0x0207CDB4, 0x0207D218, re.compile(r"(^|\|)\.?\d+ 12"))}


def rows(path):
    return [ln.split("\t") for ln in path.read_text("utf-8").splitlines() if ln and ln[0] != "#"]


def shown(log, tags, where):
    """{group: example} of the strings a log.txt says were drawn. Scene strings only show their number: message/choice."""
    got = {}
    for caller, _, _, _, text in tour.draws_of(log):
        for tag in TAG.findall(text):
            for group in where.get(tags.get(tag), ()):
                got.setdefault(group, text)
        for group, (kinds, first, last, pattern) in SCENE.items():
            if caller[0] in kinds and first <= int(caller[1:], 16) < last and pattern.search(text):
                got.setdefault(group, text)
    return got


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=12)
    ap.add_argument("--shots", action="store_true")
    a = ap.parse_args()
    a.rom, a.out, a.var, a.no_log = "build/marker.nds", str(OUT), [], False
    bad = []

    def step(name, cmd):
        r = subprocess.run([*PY, *cmd], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(f"{name}: exit {r.returncode}  {(r.stdout + r.stderr).strip().splitlines()[-1][:150] if r.stdout + r.stderr else ''}")
        if r.returncode:
            bad.append(name)
            print(r.stdout[-1500:], r.stderr[-1500:])

    step("marker build", ["tools/build.py", "--marker", "--en", str(STOPS)])
    if not (ROOT / "work/saves/case_party.dsv").exists():
        step("save files", ["tools/debug/save.py", "cases"])
    if bad:
        sys.exit("no marker ROM")
    step("boot", [f"{SKILL}/scripts/emu.py", a.rom, "--out", "work/qa/marker_smoke", "--route", "tools/routes/boot.txt", "--smoke"])

    docs = script.load()
    tags, where = marker.tags(docs), textgroups.groups(docs)
    windows = ("message_joined", "message_late")
    routes = [(r + [""])[:4] for r in rows(ROUTES)] + [[w, w, TOUCHES, ""] for w in windows]
    missed = [n for n, ok, _ in tour.run_all(tour.jobs_of(routes), a) if not ok]
    bad += [f"screen not reached: {n}" for n in missed]
    letters = lambda s: re.sub(r"\$[kd]|[^A-Za-z.,]", "", s)  # noqa: E731
    want = letters("".join(json.loads(STOPS.read_text("utf-8")).values()))
    for w in windows:
        log = (OUT / w / "log.txt").read_text("utf-8", errors="replace")
        pages, typed = tour.pages_of(log), letters("".join(r[4] for r in tour.typed_of(log)))
        print(f"{w}: {pages} lines between touches")
        if len(pages) < 3 or max(pages) > 3:
            bad.append(f"{w}: the dialogue window doesn't wait for a touch after 3 lines")
        if typed != want:
            bad.append(f"{w}: typed {typed!r}, not {want!r}")
    seen = {r[0]: shown(OUT / r[0] / "log.txt", tags, where) for r in rows(ROUTES)}
    strings = defaultdict(int)
    for groups in where.values():
        for g in groups:
            strings[g] += 1
    borrowed = []
    for group, _, _, shot, _, _, *by in rows(BOXES):
        screen = Path(shot).stem
        example = seen.get(screen, {}).get(by[0] if by else group)
        borrowed += [group] if by else []
        if not example:
            others = [s for s, got in seen.items() if group in got]
            bad.append(f"{group}: none of its strings on the screen {screen}" + (f" (but on {', '.join(others)})" if others else ""))
        elif not strings[group]:
            bad.append(f"{group}: no string is in this group")
    print(f"{len(rows(BOXES))} groups on {len(seen)} screens; seen with another group's string: {', '.join(borrowed)}")
    if a.shots:
        from PIL import Image
        (ROOT / "docs/boxes").mkdir(exist_ok=True)
        for name in seen:
            Image.open(OUT / name / "final.png").convert("RGB").quantize(64).save(ROOT / "docs/boxes" / f"{name}.png", optimize=True)
    step("text list", ["tools/textgroups.py", "build/text.tsv"])
    step("boxes.py", [f"{SKILL}/scripts/boxes.py", "build/text.tsv", "docs/boxes.tsv"])
    if bad:
        sys.exit("FAILED\n  " + "\n  ".join(bad))
    print("boxes ok")


if __name__ == "__main__":
    main()
