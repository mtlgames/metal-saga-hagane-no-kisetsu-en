"""textfiles.py: where the game's text lives and how each container is read (docs/re/text.md).

  python -X utf8 tools/textfiles.py            count strings and bytes per container
  python -X utf8 tools/textfiles.py PATH|arm9  print that container's strings as `offset  text`
Every reader yields (offset, raw bytes without the terminator). tools/script.py writes the containers back.
"""
import re
import struct
import sys
from collections import namedtuple
from pathlib import Path

from ndsimage import Image

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Metal Saga - Hagane no Kisetsu (Japan).nds"
ARM9 = 0x02000000
ARM9_STRINGS = 0xD4000      # code before, strings and tables from here
TABLES = ["/itemdata/human/H_ITEM_NAME.BIN", "/itemdata/tank/T_ITEM_NAME.BIN", "/monster/MON_NAME.bin",
          "/itemdata/area/ATTACKAREA.bin", "/itemdata/skill/APPLINAME.bin", "/itemdata/tank/CHASSISSKILLS.bin"]
RECORDS = {"/itemdata/itemguid.bin": 128, "/itemdata/skill/techguid.bin": 128}
PLACES = "/map/world/fld.bin"
SCRIPT_DIRS = ("/itemdata/script/", "/itemdata/skill/script/")
JP = re.compile(rb"(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc])+")
# ARM9 labels the equipment screen reads as base + 16 * n (0x0208A590): Weapon 1 to 4, then Head to Feet
FIXED = {0xE9314 + 16 * i: 16 for i in range(8)}
MAGIC = {0xD4834: 4}        # "SDSm", the save file's signature: four bytes with no NUL, right before a name
Piece = namedtuple("Piece", "at end kind raw")      # kind: text, battle, ascii, data; end: where the next may start


def cstr(data, at):
    return data[at:data.index(b"\0", at)]


def scene(data):
    """A .pys: seven u32 (0, nfunc, func table, 0, a code offset or 0, nstr, string table), then absolute u32 offsets.
    Offset 0 is a string that doesn't exist."""
    zero, nfunc, funcs, a, code, count, table = struct.unpack_from("<7I", data)
    if (zero, funcs, a) != (0, 0x1C, 0) or table != funcs + 4 * nfunc or max(table + 4 * count, code) > len(data):
        raise ValueError("not a .pys header")
    return [(at, cstr(data, at)) for at in struct.unpack_from(f"<{count}I", data, table)]


def table(data):
    """u16 offsets from the file start; the first one is also the table's size."""
    return [(at, cstr(data, at)) for at in struct.unpack_from(f"<{struct.unpack_from('<H', data)[0] // 2}H", data)]


def records(data, size):
    if data[:2] == b"\xc0\x16" or data[:4] == b"\xb8\0\0\0":    # a build's: offsets, then strings (engine.help_table)
        return [(at, cstr(data, at)) for at in struct.unpack_from(f"<{struct.unpack_from('<I', data)[0] // 4}I", data)]
    return [(at, data[at:at + size].split(b"\0")[0]) for at in range(0, len(data), size)]


def places(data):
    """fld.bin: "PYFL", count, entry table offset, end; 16-byte entries with the name's offset at +4."""
    magic, count, first, _ = struct.unpack_from("<4s3I", data)
    if magic != b"PYFL":
        raise ValueError("not fld.bin")
    return [(at, cstr(data, at)) for at in
            (struct.unpack_from("<I", data, first + 16 * i + 4)[0] for i in range(count))]


def item_script(data):
    at, out = 0, []
    for line in data.split(b"\n"):
        out.append((at, line.rstrip(b"\r\0")))
        at += len(line) + 1
    return out


def battle(data, at=0):
    """(tokens, end) of a battle message (0x0209EEB4): codes 01-0C and FF, NUL-ended text runs, then a NUL.
    A token is (True, code bytes) or (False, text without its NUL)."""
    out = []
    while data[at]:
        c = data[at]
        code = c <= 0x0C or c == 0xFF
        if code:
            raw = data[at:at + (2 if c in (8, 9, 0x0B, 0x0C, 0xFF) else 1)]
        else:
            raw = cstr(data, at)
        out.append((code, raw))
        at += len(raw) + (not code)
    return out, at + 1


def readable(raw):
    """raw as text, or None when it holds control bytes or characters Shift-JIS fonts don't have."""
    try:
        text = raw.decode("cp932")
    except UnicodeDecodeError:
        return None
    if any(c < " " and c != "\n" or "\x7f" <= c < "\xa0" or "\ue000" <= c < "\uf900" for c in text):
        return None
    return text


def wide(text):
    """Holds a two-byte character. Lone half-width kana are bytes of numbers here, never text."""
    return any(len(c.encode("cp932")) == 2 for c in text)


def arm9(data):
    """Every byte from ARM9_STRINGS on, cut at each pointer target, as Pieces. A target inside a string that reads
    well is a number that only looks like a pointer."""
    words = struct.unpack(f"<{len(data) // 4}I", data[:len(data) & ~3])
    starts = sorted({w - ARM9 for w in words if ARM9_STRINGS <= w - ARM9 < len(data)} | set(FIXED))
    out, at = [], ARM9_STRINGS
    starts = [s for s in starts if s > at] + [len(data)]
    while at < len(data):
        if at in MAGIC:
            out.append(Piece(at, at + MAGIC[at], "data", data[at:at + MAGIC[at]]))
            at += MAGIC[at]
        kind, end = _string(data, at)
        nxt = next(s for s in starts if s >= max(end, at + 1))
        slot = FIXED.get(at, 4)
        if kind and nxt - end < slot and not data[end:nxt].strip(b"\0"):
            last = end - 1
        else:                       # a longer zero run or other bytes after the string: end it at its alignment
            stop = (end + 3) & ~3 if kind else 0
            if kind and not data[end:stop].strip(b"\0") and stop < nxt and at % 4 == 0:
                last, nxt = end - 1, stop
            else:
                kind, nxt = "data", next(s for s in starts if s > at)
                last = nxt
        out.append(Piece(at, nxt, kind, data[at:last]))
        at = nxt
    return out


def _string(data, at):
    """(kind or None, end past the NUL) of what starts at `at`."""
    if not data[at]:
        return None, at
    try:
        end = data.index(b"\0", at) + 1
        text = readable(data[at:end - 1])
        if text is not None and (end == len(data) or not data[end:(end + 3) & ~3].strip(b"\0")):
            return "text" if wide(text) else "ascii", end
        tokens, end = battle(data, at)
    except (ValueError, IndexError):
        return None, at
    runs = [readable(raw) for code, raw in tokens if not code]
    adjacent = any(not a[0] and not b[0] for a, b in zip(tokens, tokens[1:]))   # numbers, not a message
    if runs and None not in runs and any(map(wide, runs)) and not adjacent:
        return "battle", end
    return None, at


def arm9_text(data):
    return [(p.at, p.raw) for p in arm9(data) if p.kind in ("text", "battle")]


def containers(img):
    """(path, [(offset, bytes)]) for every text container."""
    for path, i in img.paths():
        data = img.files[i]
        if path.endswith(".pys"):
            yield path, scene(data)
        elif path in TABLES:
            yield path, table(data)
        elif path in RECORDS:
            yield path, records(data, RECORDS[path])
        elif path == PLACES:
            yield path, places(data)
        elif path.startswith(SCRIPT_DIRS) and path.endswith(".bin"):
            yield path, item_script(data)
    yield "arm9", arm9_text(img.arm9)


def main():
    img = Image(ROM.read_bytes())
    if len(sys.argv) > 1:
        for at, raw in dict(containers(img))[sys.argv[1]]:
            print(f"{at:#08x}  {raw.decode('cp932', 'backslashreplace')!r}")
        return
    total = {}
    for path, got in containers(img):
        kind = path if "." in path and not path.endswith(".pys") and not path.startswith(SCRIPT_DIRS) else \
            path.rsplit("/", 1)[0]
        n = total.setdefault(kind, [0, 0, 0, 0])
        jp = [raw for _, raw in got if JP.search(raw)]
        for i, v in enumerate((1, len(got), len(jp), sum(map(len, jp)))):
            n[i] += v
    print("container\tfiles\tstrings\twith Japanese\tbytes of those")
    for kind, n in total.items():
        print(kind, *n, sep="\t")


if __name__ == "__main__":
    main()
