"""bisect_text.py: which string breaks a scene? Builds with the English (or the markers) of only some strings, side by side.

  python -X utf8 tools/bisect_text.py SCENE.. [--marker | --en FILE] [--only REGEX] [--ways 8] [--good PNG]
Splits the ids (matching REGEX) into WAYS parts, builds and boots each part, and goes on with the first part that fails until
one string is left. A run fails when the scene misses its proof or its last frame is black (under 40 colours).
"""
import argparse
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

import marker
import script

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]


def ok(ids, tag, a, en):
    d = ROOT / "work" / "bisect" / f"{a.scenes[0]}_{os.getpid()}" / tag
    d.mkdir(parents=True, exist_ok=True)
    (d / "en.json").write_text(json.dumps({i: en[i] for i in ids}, ensure_ascii=False), "utf-8")
    rom = d / "t.nds"
    subprocess.run([*PY, "tools/build.py", "--en", str(d / "en.json"), "--out", str(rom)], cwd=ROOT, check=True, capture_output=True)
    r = subprocess.run([*PY, "tools/tour.py", "|".join(a.scenes), "--no-log", "--jobs", str(len(a.scenes)), "--rom", str(rom),
                        "--out", str(d)], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    dark = [s for s in a.scenes if len(Image.open(d / s / "final.png").convert("RGB").getcolors(1 << 17)) < 40]
    rom.unlink()
    return r.returncode == 0 and not dark


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="+")
    ap.add_argument("--marker", action="store_true")
    ap.add_argument("--en", type=Path)
    ap.add_argument("--only", default=".")
    ap.add_argument("--ways", type=int, default=8)
    a = ap.parse_args()
    docs = script.load()
    if a.marker:
        marker.fill(docs)
    en = {e["id"]: e["en"] for d in docs.values() for e in d["entries"] if e["en"]}
    if a.en:
        en.update(json.loads(a.en.read_text("utf-8")))
    ids = [i for i in en if re.search(a.only, i)]
    while len(ids) > 1:
        step = -(-len(ids) // a.ways)
        parts = [ids[i:i + step] for i in range(0, len(ids), step)]
        with ThreadPoolExecutor(a.ways) as ex:
            good = list(ex.map(lambda p: ok(p[1], str(p[0]), a, en), enumerate(parts)))
        print(f"{len(ids)} strings:", " ".join(f"{p[0]}..{'ok' if g else 'BAD'}" for p, g in zip(parts, good)), flush=True)
        if all(good):
            sys.exit("every part works alone: it takes strings of several parts")
        ids = parts[good.index(False)]
    print("breaks:", ids, [en[i] for i in ids])


if __name__ == "__main__":
    main()
