"""romcheck.py: builds the ROM in memory and proves it differs from the dump only where the build means to write.

  python -X utf8 tools/romcheck.py [ROM]     ROM: check this file instead of a fresh build. Exit 1 on anything unexpected

- cartridge: header fields for sizes and offsets only; ARM7, file names, file order and the number of files as in the dump;
- ARM9: engine.s sections, the listed stack frames, columns and copy loops, pointers to moved strings, the equipment labels,
  and the entries that load the new RAM block. Everything after the old end is that block;
- text files: putting the Japanese back gives the dump's file (the two help files and the place names have rules of their own);
- pictures: only the tile data of the groups in gfx/en, and each picture reads back as its PNG;
- the font, and nothing else.
"""
import struct
import sys

import numpy as np
from PIL import Image as Pic

import asm
import build
import engine
import gfx
import nitro
import romdiff
import script
import textfiles as tf
from ndsimage import Image

BASE = engine.BASE
# ARM9 size, ARM7 offset, file table offset and size fields, banner offset, used size, and two bytes that keep the header CRC
HEADER = {*range(0x2C, 0x34), *range(0x40, 0x44), *range(0x48, 0x4C), *range(0x68, 0x6C), *range(0x80, 0x84), 0xBE, 0xBF}


def word(data, address):
    return struct.unpack_from("<I", data, address - BASE)[0]


def arm9_allowed(old, new, moved):
    """Offsets of the ARM9's old part that the engine may change."""
    ok = {*range(engine.PARAMS, engine.PARAMS + 8), *range(engine.ARENA_LO, engine.ARENA_LO + 4)}

    def words(address, n=1):
        ok.update(range(address - BASE, address - BASE + 4 * n))

    sections, _ = asm.assemble((engine.HERE / "engine.s").read_text("utf-8"), {"RESIDENT": engine.RESIDENT})
    for s in sections:
        if s.name != "resident":
            words(s.org, (len(s.code) + 3) // 4)
    for start, (end, _) in engine.FRAMES.items():
        for at in range(start, end, 4):
            a, b = word(old, at), word(new, at)
            if a & 0x0FFFF000 in (0x024DD000, 0x028DD000) and a >> 12 == b >> 12:       # sub / add sp, sp, #n
                words(at)
    for at in engine.column_sites(old):
        words(at)
    for at in range(BASE, BASE + engine.CODE_END, 4):       # a string copy of fixed length: ldrb, ldrb, .. -> ldrb, strb, cmp, bne
        if word(old, at) != word(new, at) or word(old, at + 4) >> 20 != 0xE4D or word(new, at + 4) >> 20 != 0xE4C:
            continue
        if word(new, at + 8) & 0xFFF0FFFF == 0xE3500000 and word(new, at + 12) == 0x1AFFFFFB:
            words(at, 6)
    for at in range(BASE, BASE + len(old) - 3, 4):
        if moved.get(word(old, at)) == word(new, at):
            words(at)
    for at, n in fixed(old):
        ok.update(range(at, at + n))
    return ok


def fixed(old):
    """(offset, size) of the strings that stay where they are."""
    return [(p.at, p.end - p.at) for p in tf.arm9(old) if p.at in tf.FIXED]


def arm9(a, b, moved):
    first, last = struct.unpack_from("<2I", a.arm9, engine.PARAMS)
    size, table = first - BASE, a.arm9[first - BASE:last - BASE]
    ram = {BASE + int(k.split(":")[1], 16): to for k, to in moved.items()}
    errs, _ = romdiff.check(a.arm9[:size], b.arm9[:size], arm9_allowed(a.arm9, b.arm9, ram), [])
    block = len(b.arm9) - size - len(table) - 12
    if b.arm9[size + block:] != table + struct.pack("<3I", engine.RESIDENT, block, 0) or last - BASE != len(a.arm9):
        errs.append("the list of RAM blocks isn't the dump's plus one")
    return errs


def cartridge(a, b):
    errs, _ = romdiff.check(a.orig[:a.arm9_off], b.orig[:a.arm9_off], HEADER, [])
    same = {"ARM9 footer": (a.footer, b.footer), "ARM7": (a.arm7, b.arm7), "file names": (a.fnt, b.fnt), "file order": (a.order, b.order),
            "number of files": (len(a.files), len(b.files)), "icon": (a.banner[0x20:0x240], b.banner[0x20:0x240])}
    return errs + [f"{what} changed" for what, (x, y) in same.items() if x != y]


def text_file(path, old, new, read, write):
    if path in tf.RECORDS:          # the whole file is text, in a new format
        return [] if len(read(new)) == len(read(old)) else ["not the same number of strings"]
    if path == tf.PLACES:           # names move to the end; the entries point there, and the old names are cleared
        count, table = struct.unpack_from("<2I", old, 4)
        ok = {k for i in range(count) for k in range(table + 16 * i + 4, table + 16 * i + 8)}
        ok |= {k for at, raw in tf.places(old) for k in range(at, at + len(raw))}
        return romdiff.check(old, new[:len(old)], ok, [])[0]
    return [] if write(new, read(old)) == old else ["more than its strings changed"]


def picture_file(old, new, kind, grown):
    if kind == "NCER":              # own_tiles(): the sprite parts take other tiles, nothing else
        parts = [[[o[:4] + o[5:] for o in cell] for cell in nitro.cells(f)] for f in (old, new)]
        return [] if parts[0] == parts[1] and len(old) == len(new) else ["more than its tile numbers changed"]
    p = nitro.block(old, b"RAHC")
    size, at = struct.unpack_from("<II", old, p + 16)
    ok = set(range(p + at, p + at + size))
    if grown:                       # own_tiles() adds tiles at the end: three sizes change
        ok |= {*range(8, 12), *range(p - 4, p), *range(p + 16, p + 20)}
    elif len(old) != len(new):
        return ["size changed"]
    return romdiff.check(old[:p + at + size], new[:p + at + size], ok, [])[0]


def files(a, b):
    changed = [p for p, i in a.paths() if a.files[i] != b.files[i]]
    text = {path: (read, write) for _, _, path, read, write in script.sources(a)}
    groups, errs, names = nitro.groups(a), [], gfx.english()
    stems = {gfx.name_of(s): s for s in groups if gfx.name_of(s) in names}
    pictures = {path: (kind, stem) for stem in stems.values() for kind, path in groups[stem].items()
                if kind in nitro.TILES or kind == "NCER" and stem in gfx.OWN_TILES}
    for path in changed:
        old, new = a.get(path), b.get(path)
        if path in text:
            found = text_file(path, old, new, *text[path])
        elif path in pictures:
            kind, stem = pictures[path]
            found = picture_file(old, new, kind, stem in gfx.OWN_TILES)
        else:
            found = [] if path == engine.FONT else ["nothing should write here"]
        errs += [f"{path}: {e}" for e in found]
    groups, seen = nitro.groups(b), 0
    for name, pngs in names.items():
        sheet = gfx.Sheet(b, stems[name], groups)
        for png, cell in pngs:
            with Pic.open(png) as pic:
                same = np.array_equal(np.array(pic), sheet.picture(cell))
            errs += [] if same else [f"{png.name}: the ROM shows something else"]
            seen += same
    return errs, len(changed), seen


def problems(orig, new, moved):
    a, b = Image(orig), Image(new)
    errs, changed, seen = files(a, b)
    return cartridge(a, b) + [f"ARM9: {e}" for e in arm9(a, b, moved)] + errs, changed, seen


def main():
    orig = build.ROM.read_bytes()
    img = Image(orig)
    build.apply(img, script.load())
    new = open(sys.argv[1], "rb").read() if sys.argv[1:] else img.save()
    errs, changed, seen = problems(orig, new, img.moved)
    if errs:
        sys.exit("\n".join(errs))
    print(f"{changed} of {len(img.files)} files changed, all as meant; {seen} pictures read back; ARM9 changed only by the engine")


if __name__ == "__main__":
    main()
