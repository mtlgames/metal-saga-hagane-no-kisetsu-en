"""jpleft.py: Japanese left in the built ROM, read from the ROM and not from script/. Exit 1 on any that isn't in docs/jp_kept.tsv.

  python -X utf8 tools/jpleft.py [ROM]        default: the build
Every file is scanned, text containers for runs of 2 characters, others for 4. In the ARM9 the old strings stay where they were when
the English moved to a new block: such a string is gone when no word of the ARM9 holds its address any more (words that point into
the middle of one are numbers, tools/textfiles.py). A file in UNUSED is passed over only while the ARM9 doesn't name it.
docs/jp_kept.tsv: place<TAB>text<TAB>reason, one row a run; a row that matches nothing is an error too.
Pictures aren't text: docs/pictures.tsv and the visual QA see to those.
"""
import bisect
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import script  # noqa: E402
import textfiles as tf  # noqa: E402
from ndsimage import Image  # noqa: E402
from sjscan import BINARY, runs  # noqa: E402

KEPT = ROOT / "docs/jp_kept.tsv"
UNUSED = "/combat/text/Txcommand.bin"


def shown_lines(data):
    """An item or skill script without its comments: whole lines, and what follows a command after a tab."""
    lines = [ln for ln in data.split(b"\r\n") if ln[:1] != b"\\"]
    return b"\r\n".join(ln.split(b"\t\\")[0] if ln[:1] == b"$" else ln for ln in lines)


def found(img):
    """{(place, text)}"""
    out = set()
    unused = UNUSED.rsplit("/", 1)[1].split(".")[0].lower().encode() not in img.arm9.lower()
    for path, i in img.paths():
        if path.rsplit(".", 1)[-1].lower() in BINARY or path == UNUSED and unused:
            continue
        data = img.files[i]
        if path.startswith(tf.SCRIPT_DIRS):
            got = script.leftovers(shown_lines(data), 2)
        elif path.endswith(".pys") or path in tf.TABLES or path in tf.RECORDS or path == tf.PLACES:
            got = script.leftovers(data, 2)
        else:
            got = runs(data, 4)
        out |= {(path, text) for _, text in got}
    data = img.arm9
    pointed = {w - tf.ARM9 for w in struct.unpack(f"<{len(data) // 4}I", data[:len(data) & ~3])}
    pieces = tf.arm9(Image(tf.ROM.read_bytes()).arm9)     # where the dump's strings start
    starts = [p.at for p in pieces]
    for at, text in script.leftovers(data, 2):
        texty = len(text) > 2 or any("\u3041" <= c <= "\u30fc" for c in text)      # two kanji are any pair of code or table words
        if at < tf.ARM9_STRINGS or at >= pieces[-1].end:  # code, and the engine's new block (its English lies there too)
            if texty and (at >= tf.ARM9_STRINGS or at % 4 == 0 and not data[at + 2 * len(text)]):
                out.add((f"arm9:{at:06X}", text))
            continue
        piece = pieces[bisect.bisect(starts, at) - 1]
        moved = piece.kind in ("text", "battle") and piece.at not in pointed and piece.at not in tf.FIXED and at < piece.end
        if at not in script.NOT_TEXT and not moved:
            out.add((f"arm9:{at:06X}", text))
    return out


def main():
    rom = Path(sys.argv[1]) if sys.argv[1:] else ROOT / "build/metalsaga_en.nds"
    got = found(Image(rom.read_bytes()))
    kept = {tuple(ln.split("\t")[:2]) for ln in KEPT.read_text("utf-8").splitlines() if ln and ln[0] != "#"}
    new, gone = sorted(got - kept), sorted(kept - got)
    for place, text in new[:60]:
        print(f"{place}\t{text}")
    for place, text in gone:
        print(f"docs/jp_kept.tsv: {place} {text} isn't in the ROM")
    print(f"Japanese left: {len(new)} runs; {len(kept) - len(gone)} kept on purpose")
    sys.exit(1 if new or gone else 0)


if __name__ == "__main__":
    main()
