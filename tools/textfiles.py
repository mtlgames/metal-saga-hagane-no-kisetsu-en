"""textfiles.py: where the game's text lives and how each container is read (docs/re/text.md).

  python -X utf8 tools/textfiles.py            count strings and bytes per container
  python -X utf8 tools/textfiles.py PATH|arm9  print that container's strings as `offset  text`
Every reader yields (offset, raw bytes without the terminator).
"""
import re
import struct
import sys
from bisect import bisect_right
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


def cstr(data, at):
    return data[at:data.index(b"\0", at)]


def scene(data):
    """A .pys: seven u32 (0, nfunc, func table, 0, a code offset or 0, nstr, string table), then absolute u32 offsets."""
    zero, nfunc, funcs, a, code, count, table = struct.unpack_from("<7I", data)
    if (zero, funcs, a) != (0, 0x1C, 0) or table != funcs + 4 * nfunc or max(table + 4 * count, code) > len(data):
        raise ValueError("not a .pys header")
    return [(at, cstr(data, at)) for at in struct.unpack_from(f"<{count}I", data, table)]


def table(data):
    """u16 offsets from the file start; the first one is also the table's size."""
    return [(at, cstr(data, at)) for at in struct.unpack_from(f"<{struct.unpack_from('<H', data)[0] // 2}H", data)]


def records(data, size):
    return [(at, data[at:at + size].split(b"\0")[0]) for at in range(0, len(data), size)]


def places(data):
    """fld.bin: "PYFL", count, entry table offset, end; 16-byte entries with the name's offset at +4."""
    magic, count, first, _ = struct.unpack_from("<4s3I", data)
    if magic != b"PYFL":
        raise ValueError("not fld.bin")
    return [(at, cstr(data, at)) for at in
            (struct.unpack_from("<I", data, first + 16 * i + 4)[0] for i in range(count))]


def battle(data, at):
    """End of a battle message (0x0209EEB4): codes 01-0C and FF, NUL-ended text runs, then a NUL."""
    while data[at]:
        c = data[at]
        if c <= 0x0C or c == 0xFF:
            at += 2 if c in (8, 9, 0x0B, 0x0C, 0xFF) else 1
        else:
            at = data.index(b"\0", at) + 1
    return at + 1


def arm9(data):
    """Pointed-at strings holding Japanese, and Japanese runs that no pointer reaches."""
    words = struct.unpack(f"<{len(data) // 4}I", data[:len(data) & ~3])
    starts = sorted({w - ARM9 for w in words if ARM9_STRINGS <= w - ARM9 < len(data)})
    got, loose = {}, []
    for m in JP.finditer(data, ARM9_STRINGS):
        try:
            text = m.group().decode("cp932")
        except UnicodeDecodeError:
            continue
        if sum("\u3041" <= c <= "\u30fc" for c in text) * 3 < len(text):
            continue            # tables that only look like Shift-JIS
        k = bisect_right(starts, m.start()) - 1
        at = starts[k]
        plain = at + len(cstr(data, at))
        end = plain if m.start() < plain else battle(data, at) - 1
        if m.start() < end:
            got[at] = data[at:end]
        else:
            loose.append((m.start(), m.group()))
    return sorted(got.items()), loose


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
            at, out = 0, []
            for line in data.split(b"\n"):
                out.append((at, line.rstrip(b"\r\0")))
                at += len(line) + 1
            yield path, out
    yield "arm9", arm9(img.arm9)[0]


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
    loose = arm9(img.arm9)[1]
    print("arm9 runs with no pointer:", len(loose))
    for at, raw in loose:
        print(f"  {at:#x} {raw.decode('cp932')}")


if __name__ == "__main__":
    main()
