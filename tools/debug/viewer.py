"""viewer.py: show strings of the ROM in the game's own boxes, whatever container they come from.

  python -X utf8 tools/debug/viewer.py --group message             every English string of that box (tools/textgroups.py; a regex) in the build
  python -X utf8 tools/debug/viewer.py --group choice --box choice   .. as a list of answers
  python -X utf8 tools/debug/viewer.py --group battle_log --box battle    .. in the battle log, names and numbers filled in
  python -X utf8 tools/debug/viewer.py t00suto05:12 ..             English strings by their id in script/
  python -X utf8 tools/debug/viewer.py PATH:0xOFFSET ..            strings of any ROM by place ("arm9:0xd7a64", tools/textfiles.py)
  python -X utf8 tools/debug/viewer.py --match REGEX [--sample 40] every Japanese string whose place matches ("t00suto", "MON_NAME", ..)
Options: --rom, --jobs, --block (strings per cold boot), --no-shots, --no-sheet, --out. Each run logs `TEXT <number>`; strings.tsv
beside the logs maps ids to those numbers (the skill's textcover.py). A block whose strings, font and engine haven't changed since its
last run is skipped (--group; --force runs it again). Equal strings show once and count for every id.
Exit 1 when a string never finished. The $ codes for names and numbers show whatever the game holds at that moment.
Battle messages with control bytes (01-0C, FF) need --box battle; elsewhere they are left out and counted.
"""
import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import engine  # noqa: E402
import romtext  # noqa: E402
import script  # noqa: E402
import textgroups  # noqa: E402
from ndsimage import Image  # noqa: E402
from skill import SKILL  # noqa: E402
from textfiles import JP, ROM, containers  # noqa: E402

HERE = Path(__file__).resolve().parent
STRIDE = 0x200000           # address space per file: arm9 first, then file number + 1
ENGLISH = 0x40000000        # numbers of the strings of script/: this plus their place in the list
# the widest names in the English build, for the battle log: monster_name 224, t_item_name 363, appliname 43
NAMES = ["--var", "V_MONSTER=224", "--var", f"V_ITEM={0x400 + 363}", "--var", "V_SKILL=43"]
FIGHT = {"foot": ["SCENE='fight_foot'"], "ride": ["SCENE='fight_tank'", "V_RIDE=1"]}


# what the game has set when it shows a `$` code (0x0207AE90 reads window +0x18): the widest item, 7 digits, 999.99, else number 1
VALUES = {b"i": 0x400 + 363, b"n": 9999999, b"N": 99999}


def value(raw):
    codes = re.findall(rb"\$([A-Za-z])", raw)
    return next((VALUES[c] for c in codes if c in VALUES), 1)


def strings(rom):
    """{id: (address, bytes)} for every string."""
    img = Image(Path(rom).read_bytes())
    number = {path: i + 1 for path, i in img.paths()}
    return {f"{path}:{at:#x}": (number.get(path, 0) * STRIDE + at, raw) for path, got in containers(img) for at, raw in got if raw}


def english(rom):
    """The same for the ids of script/."""
    return {sid: (ENGLISH + n, raw) for n, (sid, raw) in enumerate(sorted(romtext.strings(rom).items()))}


def drawable(raw):
    return not any(b < 0x20 and b != 0x0A for b in raw) and b"\xff" not in raw


def lua_block(rows, box):
    out = ["return {"]
    for sid, (addr, raw) in rows:
        if box == "message" and not raw.endswith(b"$k"):
            raw += b"$k"                    # always stop on the last page
        addr = " ".join(f"{a:X}" for a in addr) if isinstance(addr, tuple) else f"{addr:X}"
        out.append(f'{{ id = "{sid}", addr = "{addr}", value = {value(raw)}, hex = "{raw.hex()}" }},')
    return "\n".join([*out, "}", ""])


def command(rows, box, block):
    if box == "battle":
        kind = "ride" if any(b"\x04" in raw for _, (_, raw) in rows) else "foot"
        return ["--script", str(HERE / "battleview.lua"), "--var", "GOD=1", *NAMES,
                *(x for v in FIGHT[kind] for x in ("--var", v)), "--var", f"BLOCK='{block.as_posix()}'"]
    return ["--script", str(HERE / "viewer.lua"), "--var", "SCENE='t00suto09'", "--var", "FULL=1", "--var", "RIDE=1",
            "--var", f"BLOCK='{block.as_posix()}'"] + (["--var", "CHOICES=1"] if box == "choice" else [])


def key(rows, a):
    """What a block's pictures depend on."""
    h = hashlib.sha1(lua_block(rows, a.box).encode())
    img = Image(Path(a.rom).read_bytes()) if not hasattr(a, "font") else None
    if img:
        a.font = img.get(engine.FONT) + b"".join((HERE / f).read_bytes() for f in ("viewer.lua", "battleview.lua", "stub.lua")) \
            + (ROOT / "tools/engine/engine.s").read_bytes()
    h.update(a.font + bytes(a.no_shots))
    return h.hexdigest()


def run(job):
    """Show one block; after a string that never ends, boot again and go on behind it."""
    out, rows, a = job
    mark, now = out / "done", key(rows, a)
    if a.group and not a.force and mark.exists() and mark.read_text() == now:
        return []
    for d in (out, *out.parent.glob(f"{out.name}_*")):
        for old in d.glob("*"):                 # a stopped run leaves emu.py's folder of saves
            shutil.rmtree(old) if old.is_dir() else old.unlink()
    bad, part = [], 0
    while rows:
        d = out if part == 0 else out.with_name(f"{out.name}_{part}")
        d.mkdir(parents=True, exist_ok=True)
        block = d / "block.lua"
        block.write_text(lua_block(rows, a.box), encoding="utf-8", newline="\n")
        cmd = [sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", a.rom, "--out", str(d), "--frames", "2000000",
               "--script", str(HERE / "warp.lua"), "--timeout", str(a.timeout),
               *command(rows, a.box, block)] + ([] if a.no_shots else ["--var", "PAGES=1"])
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=a.env)
        log = (d / "log.txt").read_text(encoding="utf-8", errors="replace") if (d / "log.txt").exists() else ""
        done = len(re.findall(r"^SHOWN ", log, re.M))
        if done >= len(rows):
            break
        why = re.search(r"^STUCK .*", log, re.M)
        bad.append(why.group() if why else f"NO END {rows[done][0]}: exit {r.returncode} {(r.stdout + r.stderr)[-300:]}")
        rows, part = rows[done + 1:], part + 1
    if not bad:
        mark.write_text(now)
    return bad


def sheet(out):
    from PIL import Image as Pic
    shots = sorted(out.glob("b*/s*.png"))[:120]
    if not shots:
        return None
    cols, w, h = 8, 256, 100                 # the box: the lower part of the bottom screen
    pic = Pic.new("RGB", (cols * (w + 2), -(-len(shots) // cols) * (h + 2)), "purple")
    for i, p in enumerate(shots):
        im = Pic.open(p).convert("RGB")
        pic.paste(im.crop((0, im.height - h, w, im.height)), (i % cols * (w + 2), i // cols * (h + 2)))
    pic.save(out / "sheet.png")
    return out / "sheet.png"


def blocks(picked, table, size, box):
    """[rows]: block limits follow the ids, so a changed line renews its own block only; equal strings are shown by the first id."""
    first, same = {}, {}
    for i in picked:
        first.setdefault(table[i][1], i)
        same.setdefault(table[i][1], []).append(table[i][0])
    ride = [i for i in picked if box == "battle" and b"\x04" in table[i][1]]
    rest = [i for i in picked if i not in ride]
    for part in [rest[k:k + size] for k in range(0, len(rest), size)] + ([ride] if ride else []):
        rows = [(i, (tuple(same[table[i][1]]), table[i][1])) for i in part if first[table[i][1]] == i]
        if rows:
            yield rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--text", action="append", default=[], help="show this English (`|` = a line break); a build only")
    ap.add_argument("--match")
    ap.add_argument("--group", help="regex on the names of docs/boxes.tsv")
    ap.add_argument("--box", choices=("message", "choice", "battle"), default="message")
    ap.add_argument("--sample", type=int)
    ap.add_argument("--rom")
    ap.add_argument("--out", default=str(ROOT / "work" / "qa" / "viewer"))
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--block", type=int, default=150)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--no-shots", action="store_true")
    ap.add_argument("--no-sheet", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    a.env = dict(os.environ, EMU_SLOTS=str(max(16, a.jobs)))
    by_script = bool(a.group or a.text or a.ids and ":0x" not in a.ids[0])
    a.rom = a.rom or str(romtext.BUILT if by_script else ROM)
    table = english(a.rom) if by_script else strings(a.rom)
    for i, t in enumerate(a.text):
        table[f"text{i}"] = 0x7F000000 + 0x1000 * i, script.encode(engine.text(t.replace("|", "\n")))
        a.ids.append(f"text{i}")
    missing = [i for i in a.ids if i not in table]
    if missing or not (a.ids or a.match or a.group):
        sys.exit(f"unknown ids: {missing}" if missing else "give ids, --group or --match")
    if a.group:
        where = textgroups.groups(script.load())
        picked = [i for i in table if table[i][1] and any(re.fullmatch(a.group, g) for g in where[i] or ["stays"])]
    else:
        picked = a.ids or [i for i in table if re.search(a.match, i) and JP.search(table[i][1])]
    shown = [i for i in picked if a.box == "battle" or drawable(table[i][1])]
    skipped = len(picked) - len(shown)
    if a.sample and a.sample < len(shown):
        shown = [shown[k * len(shown) // a.sample] for k in range(a.sample)]
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "strings.tsv").write_text("".join(f"{i}\t{table[i][0]:X}\n" for i in picked), encoding="utf-8", newline="\n")
    parts = list(blocks(shown, table, a.block, a.box))
    a.font = None
    del a.font
    key(parts[0], a)                        # reads the font once, before the threads start
    jobs = [(out / f"b{n:03}", rows, a) for n, rows in enumerate(parts)]
    for old in out.glob("b*"):              # blocks of an earlier, longer list
        if old.is_dir() and old.name.split("_")[0] not in {j[0].name for j in jobs}:
            for f in old.glob("*"):
                shutil.rmtree(f) if f.is_dir() else f.unlink()
    with ThreadPoolExecutor(a.jobs) as ex:
        bad = [b for got in ex.map(run, jobs) for b in got]
    print(f"{len(shown) - len(bad)}/{len(shown)} shown, {skipped} skipped (battle codes)")
    if not a.no_shots and not a.no_sheet:
        print("sheet:", sheet(out))
    for b in bad:
        print(b)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
