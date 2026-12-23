"""gfxsheets.py: contact sheets of a `nitro.py sweep`, each picture labelled with its number in index.tsv.

  python -X utf8 tools/gfxsheets.py SWEEPDIR OUTDIR [--match REGEX] [--width 1400] [--height 1400]
Identical pictures are shown once; the sheet's .txt lists number, stem and the stems that repeat it.
"""
import argparse
import re
from pathlib import Path

from PIL import Image, ImageDraw


def pieces(num, stem, same, pic, wide, high):
    """A picture bigger than a sheet, cut into sheet-sized pieces that overlap by 64 px; one-colour pieces dropped."""
    if pic.width <= wide and pic.height <= high:
        yield num, stem, same, pic
        return
    for y in range(0, max(1, pic.height - 64), high - 64):
        for x in range(0, max(1, pic.width - 64), wide - 64):
            part = pic.crop((x, y, min(x + wide, pic.width), min(y + high, pic.height)))
            if any(lo != hi for lo, hi in part.getextrema()):
                yield num, f"{stem} [part at {x},{y}]", same, part


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sweep", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--match", default=".")
    ap.add_argument("--width", type=int, default=1400)
    ap.add_argument("--height", type=int, default=1400)
    a = ap.parse_args()
    lines = (a.sweep / "index.tsv").read_text("utf-8").splitlines()[1:]
    seen, items = {}, []
    for num, line in enumerate(lines, 1):
        png, stem = line.split("\t")[:2]
        if not png or not re.search(a.match, stem):
            continue
        pic = Image.open(a.sweep / png).convert("RGB")
        key = (pic.size, pic.tobytes())
        if key in seen:
            seen[key][2].append(stem)
            continue
        seen[key] = item = (num, stem, [], pic)
        items.append(item)
    a.out.mkdir(parents=True, exist_ok=True)
    distinct = len(items)
    items = [piece for item in items for piece in pieces(*item, a.width, a.height - 12)]
    page, notes, x, y, tall, count = None, [], 0, 0, 0, 0

    def flush():
        nonlocal page, notes, count
        if page is None:
            return
        count += 1
        page.crop((0, 0, a.width, min(a.height, y + tall))).save(a.out / f"sheet{count:03}.png")
        (a.out / f"sheet{count:03}.txt").write_text("\n".join(notes) + "\n", "utf-8")
        page, notes = None, []

    for num, stem, same, pic in items:
        if page is not None and x + pic.width > a.width:
            x, y, tall = 0, y + tall, 0
        if page is None or y + pic.height + 12 > a.height:
            flush()
            page, x, y, tall = Image.new("RGB", (a.width, a.height), (90, 0, 90)), 0, 0, 0
        ImageDraw.Draw(page).text((x + 1, y), str(num), fill=(255, 255, 0))
        page.paste(pic, (x, y + 12))
        notes.append(f"{num}\t{stem}" + (f"\t= {' '.join(same)}" if same else ""))
        x += max(pic.width, 30) + 4
        tall = max(tall, pic.height + 14)
    flush()
    print(count, "sheets,", distinct, "distinct pictures")


if __name__ == "__main__":
    main()
