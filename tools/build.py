"""build.py: rom/<dump> -> build/metalsaga_en.nds. Refuses any dump not listed in rom.sha1.

  python -X utf8 tools/build.py [--out PATH]
"""
import argparse
import hashlib
from pathlib import Path

import check_rom
from ndsimage import Image

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Metal Saga - Hagane no Kisetsu (Japan).nds"
OUT = ROOT / "build" / "metalsaga_en.nds"


def apply(img):
    """Every change to the game goes here, on the Image. Returns a report line."""
    return "no edits yet"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    check_rom.check()
    img = Image(ROM.read_bytes())
    report = apply(img)
    data = img.save()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(data)
    print(f"{args.out.relative_to(ROOT) if args.out.is_relative_to(ROOT) else args.out}: {len(data):#x} bytes, "
          f"sha1 {hashlib.sha1(data).hexdigest()}; {report}")


if __name__ == "__main__":
    main()
