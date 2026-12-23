"""build.py: rom/<dump> -> build/metalsaga_en.nds. Refuses any dump not listed in rom.sha1.

  python -X utf8 tools/build.py [--out PATH]
  python -X utf8 tools/build.py --identity     unpack and repack with no edits; exit 1 unless the bytes match
"""
import argparse
import hashlib
from pathlib import Path

import check_rom
import script
from ndsimage import Image

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Metal Saga - Hagane no Kisetsu (Japan).nds"
OUT = ROOT / "build" / "metalsaga_en.nds"


def apply(img):
    """Every change to the game goes here, on the Image. Returns a report line."""
    docs = script.load()
    done = script.insert(img, docs)
    return f"{done} of {sum(len(d['entries']) for d in docs.values())} strings in English"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--identity", action="store_true", help="prove the rebuilder: no edits, nothing written")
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
    report = apply(img)
    data = img.save()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(data)
    print(f"{args.out.relative_to(ROOT) if args.out.is_relative_to(ROOT) else args.out}: {len(data):#x} bytes, "
          f"sha1 {hashlib.sha1(data).hexdigest()}; {report}")


if __name__ == "__main__":
    main()
