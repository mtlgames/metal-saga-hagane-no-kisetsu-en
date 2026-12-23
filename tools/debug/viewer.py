"""viewer.py: show strings of the ROM in the game's own dialogue box, whatever container they come from.

  python -X utf8 tools/debug/viewer.py ID ..                 strings by id, "PATH:0xOFFSET" ("arm9:0xd7a64")
  python -X utf8 tools/debug/viewer.py --match REGEX         every string whose id matches ("t00suto", "MON_NAME", ..)
  python -X utf8 tools/debug/viewer.py --match . --sample 40 40 spread over the whole ROM
Ids are what tools/textfiles.py lists (PATH and offset). Options: --rom, --jobs, --block (strings per cold boot),
--no-shots, --no-sheet, --out. Each run logs `TEXT <address>`; strings.tsv beside the logs maps ids to those addresses.
Exit 1 when a string never finished. The $ codes for names and numbers show whatever the game holds at that moment.
Not shown: battle messages with control bytes (01-0C, FF), which only the battle log can draw; they are counted.
"""
import argparse
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import engine  # noqa: E402
import script  # noqa: E402
from ndsimage import Image  # noqa: E402
from skill import SKILL  # noqa: E402
from textfiles import JP, ROM, containers  # noqa: E402

STRIDE = 0x200000           # address space per file: arm9 first, then file number + 1


def strings(rom):
    """{id: (address, bytes)} for every string."""
    img = Image(Path(rom).read_bytes())
    number = {path: i + 1 for path, i in img.paths()}
    return {f"{path}:{at:#x}": (number.get(path, 0) * STRIDE + at, raw) for path, got in containers(img) for at, raw in got if raw}


def drawable(raw):
    return not any(b < 0x20 and b != 0x0A for b in raw) and b"\xff" not in raw


def lua_block(rows):
    out = ["return {"]
    for sid, (addr, raw) in rows:
        if not raw.endswith(b"$k"):
            raw += b"$k"                    # always stop on the last page
        out.append(f'{{ id = "{sid}", addr = "{addr:X}", hex = "{raw.hex()}" }},')
    return "\n".join([*out, "}", ""])


def run(job):
    """Show one block; after a string that never ends, boot again and go on behind it."""
    out, rows, a = job
    bad, part = [], 0
    while rows:
        d = out if part == 0 else out.with_name(f"{out.name}_{part}")
        d.mkdir(parents=True, exist_ok=True)
        block = d / "block.lua"
        block.write_text(lua_block(rows), encoding="utf-8", newline="\n")
        cmd = [sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", a.rom, "--out", str(d), "--frames", "2000000",
               "--script", str(ROOT / "tools/debug/warp.lua"), "--script", str(ROOT / "tools/debug/viewer.lua"),
               "--timeout", str(a.timeout), "--var", "SCENE='t00suto09'", "--var", "FULL=1", "--var", "RIDE=1",
               "--var", f"BLOCK='{block.as_posix()}'"] + ([] if a.no_shots else ["--var", "PAGES=1"])
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=a.env)
        log = (d / "log.txt").read_text(encoding="utf-8", errors="replace") if (d / "log.txt").exists() else ""
        done = len(re.findall(r"^SHOWN ", log, re.M))
        if done >= len(rows):
            break
        why = re.search(r"^STUCK .*", log, re.M)
        bad.append(why.group() if why else f"NO END {rows[done][0]}: exit {r.returncode} {(r.stdout + r.stderr)[-300:]}")
        rows, part = rows[done + 1:], part + 1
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


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--text", action="append", default=[], help="show this English (`|` = a line break); a build only")
    ap.add_argument("--match")
    ap.add_argument("--sample", type=int)
    ap.add_argument("--rom", default=str(ROM))
    ap.add_argument("--out", default=str(ROOT / "work" / "qa" / "viewer"))
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--block", type=int, default=150)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--no-shots", action="store_true")
    ap.add_argument("--no-sheet", action="store_true")
    a = ap.parse_args()
    a.env = dict(os.environ, EMU_SLOTS=str(max(16, a.jobs)))
    table = strings(a.rom)
    for i, t in enumerate(a.text):
        table[f"text{i}"] = 0x7F000000 + 0x1000 * i, script.encode(engine.text(t.replace("|", "\n")))
        a.ids.append(f"text{i}")
    missing = [i for i in a.ids if i not in table]
    if missing or not (a.ids or a.match):
        sys.exit(f"unknown ids: {missing}" if missing else "give ids or --match")
    picked = a.ids or [i for i in table if re.search(a.match, i) and JP.search(table[i][1])]
    rows = [(i, table[i]) for i in picked if drawable(table[i][1])]
    skipped = len(picked) - len(rows)
    if a.sample and a.sample < len(rows):
        rows = [rows[k * len(rows) // a.sample] for k in range(a.sample)]
    out = Path(a.out).resolve()
    for old in out.glob("b*/*"):
        if old.is_file():
            old.unlink()
    out.mkdir(parents=True, exist_ok=True)
    (out / "strings.tsv").write_text("".join(f"{i}\t{table[i][0]:X}\n" for i in picked), encoding="utf-8", newline="\n")
    jobs = [(out / f"b{n:03}", rows[k:k + a.block], a) for n, k in enumerate(range(0, len(rows), a.block))]
    with ThreadPoolExecutor(a.jobs) as ex:
        bad = [b for got in ex.map(run, jobs) for b in got]
    print(f"{len(rows) - len(bad)}/{len(rows)} shown, {skipped} skipped (battle codes)")
    if not a.no_shots and not a.no_sheet:
        print("sheet:", sheet(out))
    for b in bad:
        print(b)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
