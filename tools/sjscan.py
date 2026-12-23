"""sjscan.py: list every file of the dump (and ARM9) that holds Shift-JIS text, with counts and samples.

  python -X utf8 tools/sjscan.py [--min 3] [--strings PATH]
--strings prints every run of one file (or `arm9`) as `offset  text`.
"""
import argparse
import re
from pathlib import Path

from ndsimage import Image

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Metal Saga - Hagane no Kisetsu (Japan).nds"
# Double-byte characters, with ASCII allowed inside a run once it has started.
RUN = re.compile(rb"(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc])(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]|[\x20-\x7e\xa1-\xdf])*")
BINARY = {"ncgr", "nclr", "nscr", "nanr", "ncer", "ncbr", "nsbmd", "nsbca", "sdat"}


def japanese(text):
    """True when at least a third of the run is kana, or it is mostly level-1 kanji and kana."""
    kana = sum("\u3041" <= c <= "\u30fc" for c in text)
    return kana * 3 >= len(text)


def runs(data, least):
    for m in RUN.finditer(data):
        try:
            text = m.group().decode("cp932")
        except UnicodeDecodeError:
            continue
        if len(text) >= least and japanese(text):
            yield m.start(), text


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--min", type=int, default=3)
    ap.add_argument("--strings")
    a = ap.parse_args()
    img = Image(ROM.read_bytes())
    if a.strings:
        data = img.arm9 if a.strings == "arm9" else img.get(a.strings)
        for off, text in runs(data, a.min):
            print(f"{off:#08x}  {text}")
        return
    print("arm9", len(img.arm9), sum(1 for _ in runs(img.arm9, a.min)))
    for path, i in img.paths():
        if path.rsplit(".", 1)[-1].lower() in BINARY:
            continue
        got = list(runs(img.files[i], a.min))
        if got:
            print(path, len(img.files[i]), len(got), [t for _, t in got[:2]])


if __name__ == "__main__":
    main()
