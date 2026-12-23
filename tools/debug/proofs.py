"""proofs.py: contact sheets of the proof shots scene_states.py wrote, to check each scene shows what its name says.

  python -X utf8 tools/debug/proofs.py [REGEX] [--cols 10] [--per 60] [--out work/qa/proofs]
"""
import argparse
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
W, H, LABEL = 192, 288, 12


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("regex", nargs="?", default="")
    ap.add_argument("--states", default=str(ROOT / "work" / "states"))
    ap.add_argument("--out", default=str(ROOT / "work" / "qa" / "proofs"))
    ap.add_argument("--cols", type=int, default=10)
    ap.add_argument("--per", type=int, default=60)
    a = ap.parse_args()
    names = [ln.split("\t")[0] for ln in (Path(__file__).parent / "scenes.tsv").read_text(encoding="utf-8").splitlines()
             if ln and not ln.startswith("#")]
    shots = [(n, Path(a.states) / f"{n}.png") for n in names if re.search(a.regex, n)]
    shots = [(n, p) for n, p in shots if p.exists()]
    if not shots:
        sys.exit("no proof shots match")
    Path(a.out).mkdir(parents=True, exist_ok=True)
    for page in range(0, len(shots), a.per):
        part = shots[page:page + a.per]
        rows = -(-len(part) // a.cols)
        sheet = Image.new("RGB", (a.cols * (W + 2), rows * (H + LABEL + 2)), "purple")
        draw = ImageDraw.Draw(sheet)
        for i, (name, path) in enumerate(part):
            x, y = i % a.cols * (W + 2), i // a.cols * (H + LABEL + 2)
            sheet.paste(Image.open(path).convert("RGB").resize((W, H)), (x, y + LABEL))
            draw.text((x + 1, y), name[:32], fill="white")
        out = Path(a.out) / f"proofs_{page // a.per + 1:02}.png"
        sheet.save(out)
        print(out, len(part))


if __name__ == "__main__":
    main()
