"""pys.py: disassemble scene scripts (/map/dungeon/*.pys), the stack machine run by 0x02055FEC (docs/re/scene-script.md).

  python -X utf8 tools/pys.py t00suto00 [FUNC..]   list a scene's functions (all, or by number)
  python -X utf8 tools/pys.py --check              every function of every scene decodes with jumps on word boundaries
  python -X utf8 tools/pys.py --grep "stmt 0x3e"   lines matching a regex, over every scene
"""
import re
import struct
import sys

from ndsimage import Image
from textfiles import ROM, cstr

PUSH = (4, 5, 6, 7, 9)
NAMES = {0: "nop", 1: "call", 2: "jmp", 3: "jz", 8: "yield", 0xA: "warp", 0x15: "party", 0x16: "stmt", 0x17: "val",
         0x18: "flag", 0x19: "flag2", 0x1A: "cmd", 0x1B: "op", 0x1C: "end", 0x1D: "restart", 0x27: "misc",
         0x29: "setvar", 0x2B: "setsave", 0x2C: "setsave2"}
ONE = {1, 2, 3, 8, 0x18, 0x19, 0x1B, 0x27, 0x29, 0x2B, 0x2C, *PUSH}


def length(w, i):
    """Words in the instruction at word index i."""
    op = w[i]
    if op in ONE:
        return 2
    if op in (0x15, 0x1A):
        return 3
    if op == 0x16:
        return 3 if w[i + 1] == 8 else 2
    if op == 0x17:
        return 3 if w[i + 1] in (0x26, 0x3D, 0x45) else 2
    return 1


class Scene:
    def __init__(self, data):
        self.data = data
        _, nfunc, funcs, _, self.extra, nstr, table = struct.unpack_from("<7I", data)
        self.funcs = list(struct.unpack_from(f"<{nfunc}I", data, funcs))
        self.str_at = list(struct.unpack_from(f"<{nstr}I", data, table))
        self.code_lo = table + 4 * nstr
        self.code_hi = self.extra or min((s for s in self.str_at if s), default=len(data))  # header word 4: trigger data

    def string(self, n):
        return cstr(self.data, self.str_at[n - 1]).decode("cp932", "backslashreplace") if 0 < n <= len(self.str_at) else None

    def bounds(self, k):
        at = self.funcs[k]
        if not at:
            return 0, 0             # no such function in this scene
        later = [f for f in self.funcs + [self.code_hi, len(self.data)] if f > at]
        return at, min(later)

    def ops(self, k):
        """(word index, op, operands) of function k; indexes count from the function's start."""
        lo, hi = self.bounds(k)
        w = struct.unpack_from(f"<{(hi - lo) // 4}I", self.data, lo)
        i = 0
        while i < len(w):
            n = length(w, i)
            if w[i] > 0x2C and w[i] != 0x7FFFFFFF:
                raise ValueError(f"function {k} word {i}: op {w[i]:#x}")
            yield i, w[i], w[i + 1:i + n]
            i += n


def signed(v):
    return v - (1 << 32) if v >> 31 else v


def lines(sc, k):
    stack = []
    for i, op, arg in sc.ops(k):
        if op in PUSH:
            stack.append(signed(arg[0]))
            continue
        name = NAMES.get(op, f"op{op:02x}")
        if op in (2, 3):
            text = f"{name} {i + 1 + signed(arg[0])}"
        else:
            text = " ".join([name, *(f"{a:#x}" for a in arg)])
        note = ""
        if op == 0x16 and arg[0] in (0, 4) and stack:
            note = f"  ; {sc.string(stack[-1])!r}"
        yield i, f"{text}  ({', '.join(map(str, stack))}){note}"
        stack = []


def scenes():
    img = Image(ROM.read_bytes())
    for path, i in img.paths():
        if path.endswith(".pys"):
            yield path.rsplit("/", 1)[1][:-4], Scene(img.files[i])


def check():
    bad = 0
    for name, sc in scenes():
        for k in range(len(sc.funcs)):
            try:
                ops = list(sc.ops(k))
                at = {i for i, _, _ in ops}
                # t03fura04 has one jump by 0: it lands on its own operand, a 0, which is a nop
                jumps = [i + 1 + signed(a[0]) for i, op, a in ops if op in (2, 3) and a[0]]
                miss = [j for j in jumps if j not in at]
                if miss:
                    raise ValueError(f"function {k}: jump into an instruction at {miss[0]}")
            except (ValueError, IndexError) as e:
                print(name, e)
                bad += 1
    print("bad functions:", bad)
    return bool(bad)


def main():
    a = sys.argv[1:]
    if a[0] == "--check":
        sys.exit(check())
    if a[0] == "--grep":
        for name, sc in scenes():
            for k in range(len(sc.funcs)):
                for i, text in lines(sc, k):
                    if re.search(a[1], text):
                        print(f"{name}:{k}:{i}  {text}")
        return
    sc = dict(scenes())[a[0]]
    for k in map(int, a[1:]) if a[1:] else range(len(sc.funcs)):
        print(f"--- function {k} @{sc.funcs[k]:#x}")
        for i, text in lines(sc, k):
            print(f"{i:5} {text}")


if __name__ == "__main__":
    main()
