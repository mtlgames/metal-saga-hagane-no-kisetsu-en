"""samejp.py: Japanese passages that occur in several strings but have different English.

  python -X utf8 tools/samejp.py [--min N] [REGEX]     passages of at least N Japanese characters (default 10), ids matching REGEX

A passage is the text between two stops ($k, $d). Whole strings are kept alike by `batches.py`; this finds the ones that
only share a part. A difference can be right (another speaker, another scene): read before changing.
"""
import argparse
import re
import sys
from collections import defaultdict

import batches


def passages(text):
    return [p.strip("\n") for p in re.split(r"\$[kd]", text.replace("\\n", "\n"))]


def variants(entries, least=10):
    """{Japanese passage: {English: [ids]}} where the English differs."""
    got = defaultdict(lambda: defaultdict(list))
    for i, e in entries.items():
        jp, en = passages(e["jp"]), passages(e.get("en") or "")
        if len(jp) != len(en):
            continue
        for j, x in zip(jp, en):
            j = re.sub(r"[\s　]", "", j)
            if len(j) >= least and x:
                got[j][x.strip()].append(i)
    return {j: dict(v) for j, v in got.items() if len(v) > 1}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="?", default="")
    ap.add_argument("--min", type=int, default=10)
    args = ap.parse_args()
    found = variants(batches.index(), args.min)
    shown = 0
    for jp, ens in found.items():
        if any(re.search(args.ids, i) for ids in ens.values() for i in ids):
            shown += 1
            print(jp)
            for en, ids in sorted(ens.items(), key=lambda x: -len(x[1])):
                print(f"  {len(ids)}x {en!r}  {' '.join(ids[:4])}")
    print(f"{shown} passages with more than one English", file=sys.stderr)


if __name__ == "__main__":
    main()
