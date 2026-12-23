"""armfn.py: read ARM9 code by function (ARM mode, no overlays, base 0x02000000).

  python -X utf8 tools/armfn.py fn ADDR..       disassemble the whole function around each address
  python -X utf8 tools/armfn.py callers ADDR..  every BL/B to an address, with the calling function
  python -X utf8 tools/armfn.py lit ADDR..      every literal-pool word equal to an address, with the function using it
  python -X utf8 tools/armfn.py str TEXT..      find a string in ARM9 and the literals that point at it
Literals that point at text are printed with it.
"""
import struct
import sys
from bisect import bisect_right
from pathlib import Path

import capstone

from ndsimage import Image

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Metal Saga - Hagane no Kisetsu (Japan).nds"
BASE = 0x02000000
CODE_END = 0xD4000          # strings and tables follow the code

A9 = Image(ROM.read_bytes()).arm9
WORDS = struct.unpack(f"<{len(A9) // 4}I", A9[:len(A9) & ~3])
MD = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)


def branch(i):
    """Target of the BL/B at word index i, else None."""
    w = WORDS[i]
    if w >> 25 & 7 != 5 or w >> 28 == 15:
        return None
    off = w & 0xFFFFFF
    if off & 0x800000:
        off -= 0x1000000
    return BASE + i * 4 + 8 + off * 4, bool(w >> 24 & 1)


def starts():
    """Function starts: BL targets, plus a push that follows a return or literal pool."""
    got = set()
    for i in range(CODE_END // 4):
        b = branch(i)
        if b and b[1] and BASE <= b[0] < BASE + CODE_END:
            got.add(b[0])
        w = WORDS[i]
        if w >> 16 == 0xE92D and w & 0x4000:
            got.add(BASE + i * 4)
    return sorted(got)


STARTS = starts()


def owner(addr):
    k = bisect_right(STARTS, addr) - 1
    return STARTS[k] if k >= 0 else BASE


def text_at(addr):
    o = addr - BASE
    if not 0xD0000 <= o < len(A9):
        return ""
    raw = A9[o:A9.find(b"\0", o)]
    if not 1 < len(raw) < 200:
        return ""
    try:
        return repr(raw.decode("cp932"))
    except UnicodeDecodeError:
        return ""


def dis(addr):
    lo = owner(addr)
    k = bisect_right(STARTS, lo)
    hi = STARTS[k] if k < len(STARTS) else BASE + CODE_END
    print(f"--- {lo:#x}..{hi:#x}")
    pool = set()
    for a in range(lo, hi, 4):
        w = WORDS[(a - BASE) // 4]
        if a in pool:
            print(f"{a:07x}  .word {w:#x} {text_at(w)}")
            continue
        ins = next(MD.disasm(struct.pack("<I", w), a), None)
        if ins is None:
            print(f"{a:07x}  .word {w:#x} {text_at(w)}")
            continue
        note = ""
        if w & 0x0F7F0000 == 0x051F0000:
            p = a + 8 + ((w & 0xFFF) if w >> 23 & 1 else -(w & 0xFFF))
            pool.add(p)
            v = WORDS[(p - BASE) // 4]
            note = f"  ; ={v:#x} {text_at(v)}"
        print(f"{a:07x}  {ins.mnemonic:7} {ins.op_str}{note}")


def callers(addr):
    for i in range(CODE_END // 4):
        b = branch(i)
        if b and b[0] == addr:
            a = BASE + i * 4
            print(f"  {a:07x} {'bl' if b[1] else 'b '} in {owner(a):#x}")


def lit(addr):
    for i, w in enumerate(WORDS):
        if w == addr:
            a = BASE + i * 4
            print(f"  {a:07x} in {owner(a):#x}" if i < CODE_END // 4 else f"  {a:07x} (data)")


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "str":
        for t in args:
            raw, o = t.encode("cp932"), -1
            while (o := A9.find(raw, o + 1)) >= 0:
                print(f"{BASE + o:#x} {text_at(BASE + o)}")
                lit(BASE + o)
        return
    for s in args:
        addr = int(s, 16)
        if cmd != "fn":
            print(f"{addr:#x}:")
        {"fn": dis, "callers": callers, "lit": lit}[cmd](addr)


if __name__ == "__main__":
    main()
