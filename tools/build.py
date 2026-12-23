"""build.py: rom/<dump> -> build/metalsaga_en.nds. Refuses any dump not listed in rom.sha1.

  python -X utf8 tools/build.py [--out PATH]
  python -X utf8 tools/build.py --marker       build/marker.nds: every string is its own number plus a ruler (tools/marker.py)
  python -X utf8 tools/build.py --en FILE      also take {id: English} from a JSON file, over script/ (stress and box tests)
  python -X utf8 tools/build.py --identity     unpack and repack with no edits; exit 1 unless the bytes match
Beside the ROM it writes <rom>.strings.json: {id: where the string is}, for the string viewer.
"""
import argparse
import hashlib
import json
from pathlib import Path

import check_rom
import gfx
import marker
import script
from ndsimage import Image

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Metal Saga - Hagane no Kisetsu (Japan).nds"
OUT = ROOT / "build" / "metalsaga_en.nds"


def apply(img, docs):
    """Every change to the game goes here, on the Image. Returns a report line."""
    done = script.insert(img, docs)
    pictures = gfx.apply(img)
    return f"{done} of {sum(len(d['entries']) for d in docs.values())} strings in English; {pictures} pictures; {img.report}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--marker", action="store_true")
    ap.add_argument("--en", type=Path)
    ap.add_argument("--reserve", type=lambda s: int(s, 0), default=0, help="take at least this much from the heap (test)")
    ap.add_argument("--identity",action="store_true", help="prove the rebuilder: no edits, nothing written")
    args = ap.parse_args()
    check_rom.check()
    orig = ROM.read_bytes()
    img = Image(orig)
    if args.identity:
        data = img.save()
        if data != orig:
            at = next((i for i, (a, b) in enumerate(zip(data, orig)) if a != b), min(len(data), len(orig)))
            raise SystemExit(f"NOT identical: first difference at {at:#x}")
        print(f"identical: {len(data):#x} bytes, {len(img.files)} files, sha1 {hashlib.sha1(data).hexdigest()}")
        return
    docs = script.load()
    img.reserve = args.reserve
    if args.marker:
        marker.fill(docs)
    if args.en:
        new = json.loads(args.en.read_text("utf-8"))
        for d in docs.values():
            for e in d["entries"]:
                e["en"] = new.pop(e["id"], e["en"])
        if new:
            raise SystemExit(f"{args.en}: no such ids: {list(new)[:5]}")
    out = args.out or (OUT.with_name("marker.nds") if args.marker else OUT)
    report = apply(img, docs)
    data = img.save()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    out.with_suffix(".strings.json").write_text(json.dumps(img.moved), "utf-8")
    print(f"{out.resolve().relative_to(ROOT) if out.resolve().is_relative_to(ROOT) else out}: {len(data):#x} bytes, "
          f"sha1 {hashlib.sha1(data).hexdigest()}; {report}")


if __name__ == "__main__":
    main()
