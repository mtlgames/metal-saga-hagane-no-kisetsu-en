"""qa.py: the QA tour of phase 8. Runs the build (and once the original) through every screen, and lays the shots out for the reviewers.

  python -X utf8 tools/qa.py strings [--force]        every string in the game's own box -> work/qa/cover/ (about 5 minutes)
  python -X utf8 tools/qa.py tour [en|jp] [SUITE..]   every scene and route -> work/qa/run/<en|jp>/<suite>/<scene>/ (--only REGEX, --force)
  python -X utf8 tools/qa.py sheets [SUITE..]         work/qa/tour/<suite>_NNN.png from both
  python -X utf8 tools/qa.py gate                     sheets -> manifest, and the chunks that still need a verdict
  python -X utf8 tools/qa.py cover                    is every string of script/ shown? (the skill's textcover.py)
  python -X utf8 tools/qa.py ink                      answer boxes and centred texts: is the ink in the middle? (the skill's inkbox.py)
  python -X utf8 tools/qa.py check                    phase 8's check: rebuilds, then everything above must hold for that build, docs/pictures.tsv
                                                      must name a shot for each surveyed picture, every verdict must be ok, smoke must pass
A run is skipped when the ROM, its route and the debug tool are the same as last time. Suites: SUITES below.
Sheets of scenes: the build at double size, the original beside it at single size. Every tile carries its name.
"""
import argparse
import hashlib
import re
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import tour  # noqa: E402
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
QA = ROOT / "work/qa"
COVER, RUN, SHEETS = QA / "cover", QA / "run", QA / "tour"
MANIFEST, VERDICTS, CHUNKS = QA / "manifest.tsv", QA / "verdicts", QA / "chunks"
ROMS = {"en": ROOT / "build/metalsaga_en.nds", "jp": ROOT / "rom/Metal Saga - Hagane no Kisetsu (Japan).nds"}
# strings: (folder, options of viewer.py)
VIEWS = {"dialogue": ["--group", "message|script_line", "--block", "140", "--jobs", "6"],
         "battle": ["--group", "battle_log|battle_ammo", "--box", "battle", "--block", "45", "--jobs", "2"],
         "choices": ["--group", "choice", "--box", "choice", "--block", "140", "--jobs", "1"],
         "names": ["--group", "(?!(message|script_line|choice|battle_log|battle_ammo)$).*", "--no-shots", "--block", "250", "--jobs", "1"]}
# the part of a shot (256 x 384, both screens) that holds the box
CROPS = {"dialogue": (0, 318, 256, 384), "battle": (0, 334, 256, 384), "choices": (0, 192, 256, 334)}
PAPER = 231, 222, 206                       # the windows' colour
STRESSED = r"(menu|shop|fight|storage|save|rental|name_vehicle|bar|repair|ammo|tank|oden|inn|chassis|weapon|engine|satellite|world_map).*"


def routes(name):
    path = ROOT / "tools/routes" / name
    return [(ln.split("\t") + ["", ""])[:4] for ln in path.read_text("utf-8").splitlines() if ln and ln[0] != "#"]


def suites():
    """{suite: [(name, scene, frames, vars)]}; a job with EVERY= keeps many shots."""
    scenes = tour.scenes(".*")
    plain = [(n, n, f, []) for n, f in scenes if not n.startswith("room_")]
    boxes = tour.jobs_of([r for r in routes("boxes.tsv")])
    return {
        "scenes": plain,
        "boxes": boxes,
        "wide": [(n, s, f, [*v, "WIDE=1"]) for n, s, f, v in [*plain, *(b for b in boxes if not b[1].startswith("sav:"))]
                 if re.fullmatch(STRESSED, s)],
        "pictures": tour.jobs_of(routes("pictures.tsv")),
        "flow": tour.jobs_of(routes("flow.tsv")),
        "rooms": [(n, n, f, []) for n, f in scenes if n.startswith("room_")]}


def sha1(path):
    return hashlib.sha1(Path(path).read_bytes()).hexdigest()


def tool_hash():
    return "".join(sha1(ROOT / "tools/debug" / f)[:8] for f in ("warp.lua", "stub.lua", "scene_list.lua"))


def run_key(base, tool, job):
    return hashlib.sha1(repr((base, tool, job)).encode()).hexdigest()


def run_tour(lang, picked, only, jobs, force):
    rom, tool = ROMS[lang], tool_hash()
    base, bad = sha1(rom), []
    for suite in picked:
        todo = []
        for job in suites()[suite]:
            mark = RUN / lang / suite / job[0] / "done"
            key = run_key(base, tool, job)
            if re.fullmatch(only, job[0]) and (force or not mark.exists() or mark.read_text() != key):
                for old in mark.parent.glob("*"):       # a stopped run leaves emu.py's folder of saves
                    shutil.rmtree(old) if old.is_dir() else old.unlink()
                todo.append((job, mark, key))
        a = argparse.Namespace(rom=str(rom), out=str(RUN / lang / suite), jobs=jobs, var=[], no_log=lang == "jp")
        got = {n: (ok, why) for n, ok, why in tour.run_all([j for j, _, _ in todo], a)}
        for job, mark, key in todo:
            ok, why = got[job[0]]
            if ok:
                mark.write_text(key)
            else:
                bad.append(f"{lang} {suite} {job[0]}: {why.strip()[-160:]}".replace("\n", " "))
        print(f"{lang} {suite}: {len(todo)} run, {len(suites()[suite]) - len(todo)} as before, {len(bad)} failed so far", flush=True)
    return bad


def strings(force):
    bad = []
    runs = {name: subprocess.Popen([*PY, "tools/debug/viewer.py", *opts, "--no-sheet", "--out", str(COVER / name),
                                    *(["--force"] if force else [])], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, encoding="utf-8", errors="replace") for name, opts in VIEWS.items()}
    for name, run in runs.items():
        out, _ = run.communicate()
        print(f"{name}: {out.strip()[-300:]}", flush=True)
        if run.returncode:
            bad.append(name)
    return bad


# ---- sheets ----

def label(draw, x, y, text):
    draw.rectangle((x, y, x + 6 * len(text) + 4, y + 11), fill="black")
    draw.text((x + 2, y), text, fill="white")


def layout(tiles, cols, rows, size, name):
    """tiles: [(caption, picture maker)] -> name_NNN.png, cols x rows a sheet."""
    from PIL import Image, ImageDraw
    w, h = size[0] + 4, size[1] + 16
    for old in SHEETS.glob(f"{name}_[0-9]*.png"):
        if int(old.stem.rsplit("_", 1)[1]) > -(-len(tiles) // (cols * rows)):
            old.unlink()
    for n in range(0, len(tiles), cols * rows):
        part = tiles[n:n + cols * rows]
        pic = Image.new("RGB", (w * min(cols, len(part)), h * -(-len(part) // cols)), "purple")
        draw = ImageDraw.Draw(pic)
        for i, (caption, make) in enumerate(part):
            x, y = i % cols * w, i // cols * h
            pic.paste(make(), (x + 2, y + 13))
            label(draw, x + 2, y, caption)
        path, new = SHEETS / f"{name}_{n // (cols * rows) + 1:03}.png", SHEETS / f"{name}.new"
        pic.save(new, "PNG")
        if path.exists() and path.read_bytes() == new.read_bytes():
            new.unlink()                                    # the same picture: its verdict stays good
            path.touch()                                    # .. for this build too (qa_gate.py goes by the file's time)
        else:
            new.replace(path)
    print(name, len(tiles), "tiles")


def opened(path, crop=None, zoom=1):
    from PIL import Image
    im = Image.open(path).convert("RGB")
    im = im.crop(crop) if crop else im
    return im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)


def pair(en, jp):
    from PIL import Image
    pic = Image.new("RGB", (256 * 3 + 4, 768), "purple")
    pic.paste(opened(en, zoom=2), (0, 0))
    if jp.exists():
        pic.paste(opened(jp), (516, 0))
    return pic


def flow_shots(run, scene):
    """Of a run with many shots: every page and question warp.lua's AUTO shot (a*.png), and of the others (f*.png) those whose picture
    has changed a lot since the last one kept. The makers' logos before a warp and black screens are left out."""
    from PIL import Image, ImageChops
    kept, last, first = [], None, 0 if scene.startswith("sav:") else tour.START
    for p in sorted(run.glob("[af][0-9]*.png"), key=lambda p: (int(p.stem[1:]), p.stem)):
        im = Image.open(p).convert("RGB")
        if int(p.stem[1:]) < first or max(im.convert("L").getextrema()) < 40:
            continue
        if last is not None:
            diff = ImageChops.difference(im, last).convert("L").point(lambda v: 255 if v > 24 else 0)
            if diff.histogram()[255] < (0.002 if p.stem[0] == "a" else 0.08) * im.width * im.height:
                continue
        kept.append(p)
        last = im
    return kept


def view_tiles(name):
    """(caption, crop) of every page a viewer run shot; blank pages and repeats of the page before are left out."""
    crop, out = CROPS[name], []
    for block in sorted((COVER / name).glob("b*")):
        log = block / "log.txt"
        if not log.exists():
            continue
        ids = re.findall(r'^\{ id = "([^"]+)"', (block / "block.lua").read_text("utf-8"), re.M)
        last = None
        for shot in sorted(block.glob("s*.png")):
            row, page = map(int, re.fullmatch(r"s(\d+)_(\d+)", shot.stem).groups())
            im = opened(shot, crop)
            text = im.crop((4, 6, 232, im.height - 4))
            if name == "dialogue" and len(text.getcolors(256) or range(9)) == 1 or last == im.tobytes():
                continue
            last = im.tobytes()
            out.append((f"{ids[row - 1]} p{page}", lambda s=shot: opened(s, crop, 2)))
    return out


def sheets(picked):
    SHEETS.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(sheets_of, [[name] for name in picked]))


def sheets_of(picked):
    for name in picked:
        if name in CROPS:
            x, y, right, bottom = CROPS[name]
            size = (2 * (right - x), 2 * (bottom - y))
            layout(view_tiles(name), 3, max(1, 1900 // (size[1] + 16)), size, name)
            continue
        if name == "names":
            continue
        tiles = []
        for job in suites()[name]:
            en, jp = RUN / "en" / name / job[0], RUN / "jp" / name / job[0]
            if any(v.startswith("EVERY=") for v in job[3]):
                tiles += [(f"{job[0]} {p.stem}", lambda p=p: opened(p, zoom=2)) for p in flow_shots(en, job[1])]
            elif (en / "final.png").exists():
                tiles.append((job[0], lambda e=en, j=jp: pair(e / "final.png", j / "final.png")))
            else:
                sys.exit(f"no shot of {name} {job[0]}: run tools/qa.py tour en {name}")
        if name == "rooms":         # maps, hardly any text: single size
            tiles = [(j[0], lambda p=RUN / "en/rooms" / j[0] / "final.png": opened(p)) for j in suites()[name]]
            layout(tiles, 7, 4, (256, 384), name)
        elif name == "flow":
            layout(tiles, 3, 2, (512, 768), name)
        else:
            layout(tiles, 2, 2, (256 * 3 + 4, 768), name)


def gate():
    if old := stale():
        sys.exit("\n".join([*old[:10], f"{len(old)} runs are missing: tools/qa.py tour en, sheets, then gate"]))
    scripts = f"{SKILL}/scripts/qa_gate.py"
    subprocess.run([*PY, scripts, "init", str(MANIFEST), str(SHEETS), "--glob", "*.png", "--build", str(ROMS["en"])], cwd=ROOT, check=True)
    for old in CHUNKS.glob("*.txt"):
        old.unlink()
    subprocess.run([*PY, scripts, "todo", str(MANIFEST), str(VERDICTS), "--size", "24", "--out-dir", str(CHUNKS)], cwd=ROOT, check=True)


def cover():
    """textcover.py wants one list of all strings: the four viewers' lists joined."""
    rows = sorted({ln for name in VIEWS for ln in (COVER / name / "strings.tsv").read_text("utf-8").splitlines()})
    out = COVER.parent / "strings.tsv"
    out.write_text("\n".join(rows) + "\n", "utf-8", newline="\n")
    return subprocess.run([*PY, f"{SKILL}/scripts/textcover.py", str(COVER), str(out), "--waive", "docs/text_unshown.tsv"], cwd=ROOT).returncode


# choices the box check leaves out: lists of nine rows, of which the game shows only those that hold (the viewer shows all, over the
# top of the screen), and four signs of a puzzle that blanks push to the right in the Japanese as well
NOT_BOXED = {*(f"t06kuat03:{n}" for n in range(95, 99)), *(f"d17last08:{n}" for n in range(11, 15))}


def choice_box(im):
    """(x, y, w, h) of the inside of the choice box that stands on the message window at the right, or None."""
    x, y = 250, 321                                         # paper under the last choice
    if im.getpixel((x, y)) != PAPER:
        return None
    left, top = x, y
    while left > 1 and im.getpixel((left - 1, y)) == PAPER:
        left -= 1
    while top > 192 and im.getpixel((left, top - 1)) == PAPER:
        top -= 1
    right = x
    while right < 255 and im.getpixel((right + 1, y)) == PAPER:
        right += 1
    return left, top, right - left + 1, y - top + 1


def ink():
    """Choices stand in the middle of their box, and centred texts in the middle of theirs (the skill's inkbox.py)."""
    from PIL import Image
    sys.path.append(f"{SKILL}/scripts")
    from inkbox import margins
    bad, seen = [], 0

    def rows_of(im):
        raw = im.tobytes()
        return [raw[i:i + 3 * im.width] for i in range(0, len(raw), 3 * im.width)]
    for path in sorted((COVER / "choices").glob("b*/*.png")):
        ids = re.findall(r'id = "([^"]+)"', (path.parent / "block.lua").read_text("utf-8"))
        if ids[int(path.stem[1:6]) - 1] in NOT_BOXED:
            continue
        im = Image.open(path).convert("RGB")
        box = choice_box(im)
        got = box and margins(rows_of(im), 3, box, 60)
        seen += 1
        # the game's narrowest box is 41 px: a shorter answer stands at its left, in Japanese too. engine.s choice_width adds up to 3
        if not got or not 4 <= got[0] <= 6 or got[1] < 3 or got[1] - got[0] > 5 and box[2] != 41:
            bad.append(f"{path.parent.name}/{path.name}: box {box}, margins {got}")
    for name, shot, rect, colour in routes("centred.tsv"):
        im = Image.open(RUN / "en" / shot / "final.png").convert("RGB")
        got = margins(rows_of(im), 3, tuple(map(int, rect.split(","))), 60, ink=tuple(map(int, colour.split(","))))
        seen += 1
        if not got or abs(got[0] - got[1]) > 3:
            bad.append(f"{name}: margins {got}")
    print(f"ink: {seen} boxes measured, {len(bad)} off")
    return bad


def stale():
    """English runs that are missing or were made with another build, route or debug tool."""
    base, tool = sha1(ROMS["en"]), tool_hash()
    out = []
    for suite, jobs in suites().items():
        for job in jobs:
            mark = RUN / "en" / suite / job[0] / "done"
            if not mark.exists() or mark.read_text() != run_key(base, tool, job):
                out.append(f"{suite}/{job[0]}: not toured on this build")
    return out


def pictures():
    """docs/pictures.tsv names an in-game shot for each loaded picture of the survey, and only for those."""
    survey = [ln.split("|") for ln in (ROOT / "docs/re/graphics.md").read_text("utf-8").splitlines() if ln.startswith("| `/")]
    want = {r[1].strip(" `") for r in survey if "not loaded" not in r[-2]}
    rows = [ln.split("\t") for ln in (ROOT / "docs/pictures.tsv").read_text("utf-8").splitlines() if ln and ln[0] != "#"]
    bad = [f"docs/pictures.tsv lacks {r}" for r in sorted(want - {r[0] for r in rows})]
    bad += [f"docs/pictures.tsv: {r[0]} isn't in the survey" for r in rows if r[0] not in want]
    bad += [f"docs/pictures.tsv: {r[0]} has no shot {r[1]}" for r in rows if r[1] != "-" and not (RUN / "en" / f"{r[1]}.png").exists()]
    print(f"pictures: {len(rows)} of {len(want)} mapped to a shot")
    return bad


def check():
    """Phase 8: the build is the tree's own, it was toured whole, and every part of the review holds for it."""
    before = sha1(ROMS["en"]) if ROMS["en"].exists() else ""
    subprocess.run([*PY, "tools/build.py"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    bad = [] if sha1(ROMS["en"]) == before else ["the ROM was not the tree's build: tour it again"]
    bad += stale() + pictures() + ink()
    bad += [f"strings {name}" for name in strings(False)]   # skips every block shown before with the same text and font
    if cover():
        bad.append("strings nobody saw: tools/qa.py cover")
    if not bad:
        sheets([*CROPS, *suites()])                        # an old sheet would carry an old verdict: a redrawn one that differs has none
    steps = {"visual QA": [f"{SKILL}/scripts/qa_gate.py", "check", str(MANIFEST), str(VERDICTS), "--polish", "docs/polish.md"],
             "smoke": [f"{SKILL}/scripts/emu.py", str(ROMS["en"]), "--out", str(QA / "smoke"), "--route", "tools/routes/boot.txt", "--smoke"]}
    for name, cmd in steps.items():
        r = subprocess.run([*PY, *cmd], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(f"{name}: {'ok' if r.returncode == 0 else 'FAILED'} {(r.stdout + r.stderr).strip()[-300:]}")
        if r.returncode:
            bad.append(name)
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("strings", "tour", "sheets", "gate", "cover", "ink", "check"))
    ap.add_argument("names", nargs="*")
    ap.add_argument("--only", default=".*")
    ap.add_argument("--jobs", type=int, default=10)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    bad = []
    if a.what == "strings":
        bad = strings(a.force)
    elif a.what == "tour":
        langs = [n for n in a.names if n in ROMS] or ["en"]
        for lang in langs:
            bad += run_tour(lang, [n for n in a.names if n not in ROMS] or list(suites()), a.only, a.jobs, a.force)
    elif a.what == "sheets":
        sheets(a.names or [*CROPS, *suites()])
    elif a.what == "gate":
        gate()
    elif a.what == "ink":
        bad = ink()
    elif a.what == "check":
        bad = check()
    else:
        sys.exit(cover())
    if bad:
        sys.exit("FAILED\n  " + "\n  ".join(bad))


if __name__ == "__main__":
    main()
