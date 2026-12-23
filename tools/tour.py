"""tour.py: cold-boot many debug scenes at once and keep what each one drew.

  python -X utf8 tools/tour.py REGEX [--rom build/marker.nds] [--out work/tour] [--jobs 16] [--no-log]
      -> OUT/<scene>/final.png and log.txt (every string drawn, tools/probes/drawlog.lua)
  python -X utf8 tools/tour.py --routes FILE [REGEX]
      FILE: one "name<TAB>scene<TAB>touches" per line; the touches ("6 t60,43;50 -") follow the scene's own. The run ends
      with the route. Extra --var after a third tab: "RIDE=1 WIN=1"; EVERY=60 there keeps a shot every 60 frames (fNNNNNN.png).
      Scene "sav:FILE": no warp, the touches start at power-on with that save file in the cartridge
  python -X utf8 tools/tour.py --draws [--out work/tour]     OUT/draws.tsv: scene, caller, x, y, address, text
  python -X utf8 tools/tour.py --sheet REGEX [--out ..]      contact sheets of the final frames, OUT/sheet_N.png
REGEX matches whole names of tools/debug/scenes.tsv, or of FILE. Exit 1 when a scene didn't reach its proof.
"""
import argparse
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import engine  # noqa: E402
from skill import SKILL  # noqa: E402

DRAW = re.compile(r"^TEXT (\w+) f(\d+) (\w+) (\w+) (-?\d+),(-?\d+) (\w+)", re.M)
START = 600                 # the room is up and the scene's own touches begin (warp.lua), at the latest


def scenes(regex="."):
    rows = [ln.split("\t") for ln in (ROOT / "tools/debug/scenes.tsv").read_text("utf-8").splitlines() if ln[:1] != "#"]
    return [(r[0], int(r[2])) for r in rows if re.fullmatch(regex, r[0])]


def length(route):
    return sum(int(step.split()[0]) for step in route.split(";") if step.strip())


def jobs_of(rows):
    """[(name, scene, frames, --var list)] of route rows (name, scene, touches, vars)."""
    sys.path.append(str(ROOT / "tools" / "debug"))
    from scenes import SCENES
    out = []
    for name, scene, touches, extra in rows:
        frames = max(START + length(SCENES.get(scene, {}).get("keys", "")) + length(touches) + 60, 0)
        waits = "AUTO=1" in extra and re.fullmatch(r"\d+ -", touches)     # only how long warp.lua plays on by itself
        out.append((name, scene, frames, [*([] if waits else [f"PRESS='{touches}'"]), *extra.split()]))
    return out


def run(job):
    name, scene, frames, extra, a = job
    out = Path(a.out).resolve() / name
    out.mkdir(parents=True, exist_ok=True)
    (out / "log.txt").unlink(missing_ok=True)
    cmd = [sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", str(Path(a.rom).resolve()), "--out", str(out),
           "--timeout", "240"]
    saved = scene.startswith("sav:")
    if saved:
        cmd += ["--sav", str(ROOT / scene[4:]), "--route-str", extra[0][len("PRESS='"):-1],
                *(x for v in extra if v.startswith("EVERY=") for x in ("--shot-every", v[6:]))]
    else:
        cmd += ["--frames", str(frames), "--script", str(ROOT / "tools/debug/warp.lua"), "--var", f"SCENE='{scene}'"]
        for v in [*a.var, *extra]:
            cmd += ["--shot-every", v[6:]] if v.startswith("EVERY=") else ["--var", v]
    if not a.no_log:
        cmd += ["--script", str(ROOT / "tools/probes/drawlog.lua")]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env=dict(os.environ, EMU_SLOTS=str(a.jobs + 8)))
    log = (out / "log.txt").read_text("utf-8", errors="replace") if (out / "log.txt").exists() else ""
    ok = saved or "SCENE_OK" in log if extra else re.findall(r"^SCENE_(OK|FAIL)", log, re.M)[-1:] == ["OK"]
    pen = re.search(r"^PEN DEAD.*", log, re.M)      # touch no longer works from there on (tools/probes/drawlog.lua)
    return name, r.returncode == 0 and ok and not pen, (pen[0] if pen else (r.stdout + r.stderr)[-200:])


def run_all(jobs, a):
    """[(name, reached, end of the emulator's output)] of jobs (name, scene, frames, vars), side by side."""
    with ThreadPoolExecutor(a.jobs) as ex:
        return list(ex.map(run, [(*j, a) for j in jobs]))


def text_of(hexed):
    text = bytes.fromhex(hexed).decode("cp932", "backslashreplace")
    # U+F8F0 is byte 0xA0, the English space. Not replaced before decoding: あ is 82 A0.
    return engine.plain(text).replace("\uf8f0", " ").replace("\n", "|").replace("\t", " ")


def typed_of(text):
    """[(caller, x, y, "", text)] of the letters each typewriter drew, one row per line on screen."""
    rows = []
    for caller, x, y, pair in re.findall(r"^TYPE f\d+ (\w+) (-?\d+),(-?\d+) (\w{4})", text, re.M):
        raw = bytes.fromhex(pair)
        char = raw if 0x81 <= raw[0] < 0xA0 or 0xE0 <= raw[0] < 0xFD else raw[:1]
        if not rows or (rows[-1][0], rows[-1][2]) != (caller, y):
            rows.append([caller, x, y, b""])
        rows[-1][3] += char
    return [("t" + c, int(x), int(y), "", text_of(raw.hex())) for c, x, y, raw in rows]


def pages_of(text):
    """How many lines a dialogue typed between two waits for a touch: typing pauses there (40 frames without a letter)."""
    pages, last, line = [], -1000, None
    for f, y in re.findall(r"^TYPE f(\d+) \w+ -?\d+,(-?\d+)", text, re.M):
        if int(f) - last > 40:
            pages.append(0)
            line = None
        pages[-1] += y != line
        last, line = int(f), y
    return pages


def draws_of(log):
    """[(caller, x, y, address, text)] of one log.txt; a caller starts with 0, 1 or 2 (drawn left of, centred on or right
    of x), t (typed letter by letter) or e (expanded)."""
    return typed_of(Path(log).read_text("utf-8", errors="replace")) + [(kind[4 if kind[0] == "d" else 0] + caller, int(x), int(y), at, text_of(hexed))
            for at, _, kind, caller, x, y, hexed in DRAW.findall(Path(log).read_text("utf-8", errors="replace"))]


def draws(out):
    rows = [(log.parent.name, *map(str, r)) for log in sorted(Path(out).glob("*/log.txt")) for r in draws_of(log)]
    path = Path(out) / "draws.tsv"
    path.write_text("".join("\t".join(r) + "\n" for r in rows), "utf-8", newline="\n")
    print(path, len(rows))


def sheet(out, regex, cols=7, per=28):
    from PIL import Image, ImageDraw
    shots = [(p.parent.name, p) for p in sorted(Path(out).glob("*/final.png")) if re.fullmatch(regex, p.parent.name)]
    for n in range(0, len(shots), per):
        part = shots[n:n + per]
        pic = Image.new("RGB", (cols * 258, -(-len(part) // cols) * 396), "purple")
        for i, (name, p) in enumerate(part):
            x, y = i % cols * 258, i // cols * 396
            pic.paste(Image.open(p).convert("RGB"), (x, y + 10))
            ImageDraw.Draw(pic).text((x, y - 1), name, fill="white")
        path = Path(out) / f"sheet_{n // per + 1}.png"
        pic.save(path)
        print(path, part[0][0], "..", part[-1][0])


def options(ap):
    ap.add_argument("--rom", default="build/marker.nds")
    ap.add_argument("--jobs", type=int, default=16)
    ap.add_argument("--var", action="append", default=[], help="passed on to warp.lua (RIDE=1, GOD=1)")
    ap.add_argument("--no-log", action="store_true")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("regex", nargs="?")
    options(ap)
    ap.add_argument("--out", default="work/tour")
    ap.add_argument("--routes", type=Path)
    ap.add_argument("--more", type=int, default=0, help="frames to run past the scene's own number (long text types slowly)")
    ap.add_argument("--draws", action="store_true")
    ap.add_argument("--sheet", metavar="REGEX")
    a = ap.parse_args()
    bad = []
    if a.regex or a.routes:
        if a.routes:
            rows = [(ln.split("\t") + ["", ""])[:4] for ln in a.routes.read_text("utf-8").splitlines() if ln and ln[0] != "#"]
            jobs = jobs_of([r for r in rows if re.fullmatch(a.regex or ".*", r[0])])
        else:
            jobs = [(name, name, frames + a.more, []) for name, frames in scenes(a.regex)]
        got = run_all(jobs, a)
        bad = [(n, why) for n, ok, why in got if not ok]
        print(f"{len(got) - len(bad)} of {len(got)} scenes reached")
        for n, why in bad:
            print("MISS", n, why.replace("\n", " "))
    if a.draws or (a.regex or a.routes) and not a.no_log:
        draws(a.out)
    if a.sheet:
        sheet(a.out, a.sheet)
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
