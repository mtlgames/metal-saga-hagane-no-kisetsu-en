"""playtext.py: which strings of script/ a person playing the build saw (human QA, docs/re/debug-tool.md).

  python -X utf8 tools/playtext.py        write build/strings.tsv (id<TAB>number) for the skill's humanqa.py --strings
  convert(in_dir, out_dir)                humanqa.py --text-convert: log.txt files of tools/probes/playtext.lua -> "TEXT <number>"
Text that several strings share gets one id: of the scene or table that the log's other lines belong to.
"""
import re
from collections import Counter, defaultdict
from pathlib import Path

import romtext

OUT = romtext.ROOT / "build" / "strings.tsv"
FIRST = 0x40000000          # as tools/debug/viewer.py numbers them: this plus the place in the sorted list
LINE = re.compile(r"^(SAID|DRAWN) ((?:[0-9A-F]{2})+)", re.M)


def group(sid):
    return sid.rsplit(":", 1)[0]


def matcher(strings):
    """f(kind, bytes) -> ids with that text. A message may be read from its second page on: then the end of a string counts."""
    same = defaultdict(list)
    for sid, raw in sorted(strings.items()):
        if raw:
            same[raw].append(sid)

    def match(kind, raw):
        if raw in same:
            return same[raw]
        if kind == "SAID" and len(raw) >= 6:
            return [sid for whole, ids in same.items() if whole.endswith(raw) for sid in ids]
        return []
    return match


def name(lines, match):
    """{(kind, bytes): id} of the lines that are strings of the script."""
    found = {line: ids for line in lines if (ids := match(*line))}
    places = Counter(group(ids[0]) for ids in found.values() if len(ids) == 1)
    return {line: max(ids, key=lambda sid: places[group(sid)]) for line, ids in found.items()}


def convert(in_dir, out_dir):
    strings = romtext.strings()
    number = {sid: FIRST + n for n, sid in enumerate(sorted(strings))}
    logs = {path: [(kind, bytes.fromhex(text)) for kind, text in LINE.findall(path.read_text("utf-8", errors="replace"))]
            for path in sorted(Path(in_dir).rglob("log.txt"))}
    ids = name({line for lines in logs.values() for line in lines}, matcher(strings))
    for path, lines in logs.items():
        out = Path(out_dir) / path.parent.name / "log.txt"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("".join(f"TEXT {number[ids[line]]:X}\n" for line in lines if line in ids), "utf-8", newline="\n")


def main():
    rows = [f"{sid}\t{FIRST + n:X}\n" for n, sid in enumerate(sorted(romtext.strings()))]
    OUT.write_text("".join(rows), "utf-8", newline="\n")
    print(f"{OUT.relative_to(romtext.ROOT)}: {len(rows)} strings")


if __name__ == "__main__":
    main()
