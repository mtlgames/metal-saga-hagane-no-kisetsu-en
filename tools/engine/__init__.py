"""The English text engine: proportional font, word wrap, room for long text (docs/re/engine.md).

  font(data)                    1212.bin with proportional Latin glyphs
  text(en)                      English as the engine wants it: narrow spaces, extra characters on free bytes
  narrow(s), plain(s)           the narrow letters for tight one-line boxes (narrow.txt), and back
  width(s), lines(s, px)        pixels of a line; a paragraph wrapped by words
  patch(arm9, strings)          the ARM9 with engine.s, the strings moved to new RAM, and an autoload block that holds both
"""
import re
import struct
from pathlib import Path

import asm

HERE = Path(__file__).resolve().parent
FONT = "/system/1212.bin"
BASE = 0x02000000
CODE_END = 0xD4000
RESIDENT = 0x02188320           # where the heap began: the new block goes here and the heap starts after it
RESIDENT_MAX = 0x20000
PARAMS = 0xB4C                  # module params: autoload list start, end, data start, ..
ARENA_LO = 0x72D0               # literal with the heap's start (OS_GetInitArenaLo, main)
SPACE, SPACE_PX = "\xa0", 3     # byte 0xA0
BLANK = "\x7f"                  # one px and no place to break: columns, and the gap between an amount and its unit
BLANK4 = "\uff9d"               # four px (0xDD, half-width kana that nothing uses)
FIGURE = "\u2007"               # as wide as a digit: the game's own space, 0x20
EXTRA = {"“": "｡", "”": "｢", "’": "｣", "—": "､", "…": "･", "é": "ｦ"}      # -> half-width kana cells 0xA1.. (never used)
DIGIT_PX = 6


# ---- font ----

def _art():
    out, now = {}, None
    for line in (HERE / "latin.txt").read_text("utf-8").split("\n"):
        if line.startswith("= "):
            now = out.setdefault(line[2:], [])
        elif line and now is not None:
            now.append(line)
    for c, rows in out.items():
        if len(rows) != 12 or len({len(r) for r in rows}) != 1 or len(rows[0]) > 7:
            raise ValueError(f"latin.txt: glyph {c}")
    return out


def _narrow_art():
    """{character: 12 rows} of narrow.txt."""
    out = {}
    lines = [ln for ln in (HERE / "narrow.txt").read_text("utf-8").split("\n") if ln and not ln.startswith("# ")]
    for i in range(0, len(lines), 13):
        chars, rows = lines[i].split(" ")[1:], [ln.split(" ") for ln in lines[i + 1:i + 13]]
        if lines[i][0] != "=" or any(len(r) != len(chars) for r in rows):
            raise ValueError(f"narrow.txt: the row {lines[i]}")
        out.update({c: [r[k] for r in rows] for k, c in enumerate(chars)})
    if any(len({len(r) for r in rows}) != 1 for rows in out.values()):
        raise ValueError("narrow.txt: a glyph's lines differ in length")
    return out


NARROW_ART = _narrow_art()
NARROW = {c: chr(0xFF67 + i) for i, c in enumerate(NARROW_ART)}         # half-width kana cells 0xA7.. (never used either)
_WIDE = str.maketrans({to: c for c, to in NARROW.items()})


def narrow(s):
    """s in the narrow letters; digits, spaces and marks stay."""
    return "".join(NARROW.get(c, c) for c in s)


def plain(s):
    """The other way: for tools that read what the game drew."""
    return s.translate(_WIDE)


def _code(c):
    return c.encode("cp932")[0]


def _bits(rows):
    return [int(r.replace("#", "1").replace(".", "0").ljust(8, "0"), 2) for r in rows]


def font(data):
    """Same file, same cells; each single-byte glyph moves to column 0 and its advance goes into byte 1 of its first row
    (filler in the original: glyphs up to 8 px use only the first byte of a row)."""
    out, art = bytearray(data), _art()
    cell = lambda code: 8 + (code - 0x20) * 24  # noqa: E731
    for code in range(0x20, 0x7F):
        at, c = cell(code), chr(code)
        rows = [out[at + 2 * y] for y in range(12)]
        if c in art:
            rows = _bits(art[c])
            px = len(art[c][0]) + 1
        elif c == " " or c.isdigit():
            rows = [r << 1 & 0xFF for r in rows]        # the free column goes to the right, or the next letter touches
            px = DIGIT_PX
        else:
            ink = 0
            for r in rows:
                ink |= r
            left = 8 - ink.bit_length()
            right = 8 - (ink & -ink).bit_length()
            rows = [r << left & 0xFF for r in rows]
            px = right - left + 2
        _put(out, at, rows, px)
    _put(out, cell(0xA0), [0] * 12, SPACE_PX)
    _put(out, cell(_code(BLANK)), [0] * 12, 1)
    _put(out, cell(_code(BLANK4)), [0] * 12, 4)
    for to, rows in [(to, art[c]) for c, to in EXTRA.items()] + [(to, NARROW_ART[c]) for c, to in NARROW.items()]:
        _put(out, cell(_code(to)), _bits(rows), len(rows[0]) + 1)
    return bytes(out)


def _put(out, at, rows, px):
    for y, r in enumerate(rows):
        out[at + 2 * y] = r
    out[at + 1] = px


WIDTHS = {}


def widths():
    """{character: px} of the single-byte characters, by the character the script files use."""
    if not WIDTHS:
        from ndsimage import Image
        from textfiles import ROM
        data = font(Image(ROM.read_bytes()).get(FONT))
        px = lambda code: data[8 + (code - 0x20) * 24 + 1]  # noqa: E731
        WIDTHS.update({chr(c): px(c) for c in range(0x20, 0x7F)})
        WIDTHS.update({SPACE: SPACE_PX, " ": SPACE_PX, BLANK: 1, BLANK4: 4, FIGURE: DIGIT_PX, **{c: px(_code(to)) for c, to in EXTRA.items()}})
        WIDTHS.update({to: WIDTHS[c] for c, to in EXTRA.items()})
        WIDTHS.update({to: px(_code(to)) for to in NARROW.values()})
    return WIDTHS


def width(s):
    w = widths()
    return sum(w.get(c, 12) for c in s)


def lines(s, px):
    """s broken between words so that no line is wider than px."""
    out = []
    for para in s.split("\n"):
        line = ""
        for word in para.split(" "):
            if line and width(line + " " + word) > px:
                out.append(line)
                line = word
            else:
                line = f"{line} {word}" if line else word
        out.append(line)
    return out


def text(en):
    """English in the characters whose cp932 bytes the engine draws. The space in a number format ("% 8d") stays plain."""
    en = re.sub(r"(\d|\$[nN]|%[\d.]*[df]) (?=(?:G|t|tons)\b)", rf"\1{BLANK * SPACE_PX}", en)    # an amount and its unit: one word
    en = re.sub(r"\bDr\. (?=L\b)", "Dr." + BLANK * SPACE_PX, en)                                  # .. and so is a name this short
    en = re.sub(r"(% (?=\d+[du]))| ", lambda m: m[1] or SPACE, en).replace(FIGURE, " ")
    for c, to in EXTRA.items():
        en = en.replace(c, to)
    return en


# ---- ARM9 ----

def _copy_loops(code, moved):
    """`char s[] = "..."` of the game copies a fixed number of byte pairs. Make those loops copy up to the NUL, for each
    string in `moved` (their RAM addresses). Returns the addresses changed."""
    words = list(struct.unpack_from(f"<{CODE_END // 4}I", code))
    done = set()
    for i, w in enumerate(words):
        if w & 0x0F7F0000 != 0x051F0000:            # ldr rX, [pc, #n]
            continue
        lit = i * 4 + 8 + ((w & 0xFFF) if w >> 23 & 1 else -(w & 0xFFF))
        if not 0 <= lit < CODE_END or words[lit // 4] not in moved:
            continue
        src = w >> 12 & 15
        for k in range(i + 1, i + 14):
            a, b, c, d, e, f = words[k:k + 6]
            if (a & 0xFFFF0FFF, b & 0xFFFF0FFF) != ((0xE4D00001 | src << 16),) * 2:
                continue
            dst = d >> 16 & 15
            r1, r0 = a >> 12 & 15, b >> 12 & 15
            if (d, e, f) != (0xE4C00001 | dst << 16 | r1 << 12, 0xE4C00001 | dst << 16 | r0 << 12, 0x1AFFFFF9):
                raise ValueError(f"copy loop at {BASE + k * 4:#x} isn't the usual one")
            # ldrb r1,[src],#1; strb r1,[dst],#1; cmp r1,#0; bne; sub src,#1; sub dst,#1: the code after it copies the NUL
            words[k:k + 6] = [a, d, 0xE3500000 | r1 << 16, 0x1AFFFFFB, 0xE2400001 | src << 16 | src << 12,
                              0xE2400001 | dst << 16 | dst << 12]
            done.add(words[lit // 4])
            break
    struct.pack_into(f"<{len(words)}I", code, 0, *words)
    return done


# Functions that build text in a small buffer at the top of their stack frame: {start: (end, frame size)}. None of them
# takes arguments on the stack, so a bigger frame is more room for the buffer.
FRAMES = {
    0x0204D014: (0x0204D240, 0x1C), 0x0207BB08: (0x0207BDA0, 0x2C),
    0x0207CA94: (0x0207CB70, 0x5C),             # the three weapons of "equip where", names and all
    0x0207CC60: (0x0207CD04, 0x28), 0x0207CD04: (0x0207CDB4, 0x30),     # party choice boxes
    0x02084738: (0x02084DA0, 0xA4),
    0x02085274: (0x02086024, 0x44),             # a vehicle's equipment list: item name + [OFF]
    0x02087664: (0x02088EB4, 0x94), 0x0208A2F0: (0x0208B6E0, 0x7C), 0x0208BE2C: (0x0208CC70, 0x5C),
    0x0208F954: (0x0208FF48, 0x1C), 0x020AB8FC: (0x020AC0A8, 0x2C), 0x020B04B8: (0x020B07F0, 0x2C),
    0x020B0CD8: (0x020B1150, 0x64), 0x020B2264: (0x020B4DD4, 0x11C), 0x020B4DD4: (0x020B551C, 0x60),
    0x020B8838: (0x020B8F7C, 0x54), 0x020C721C: (0x020C769C, 0x2C), 0x020C98C0: (0x020C9F94, 0x44),
    0x020CB5CC: (0x020CBC94, 0x3C)}
FRAME_GROW = 0x40


def _immediate(n):
    """n as an ARM data-processing immediate."""
    for turn in range(16):
        v = (n << 2 * turn | n >> 32 - 2 * turn) & 0xFFFFFFFF
        if v < 0x100:
            return turn << 8 | v
    raise ValueError(f"{n:#x} is no ARM immediate")


def _grow_frames(code):
    for start, (end, size) in FRAMES.items():
        subs = adds = 0
        for at in range(start - BASE, end - BASE, 4):
            w = struct.unpack_from("<I", code, at)[0]
            if w & 0x0FFFF000 not in (0x024DD000, 0x028DD000):      # sub sp, sp, #n / add sp, sp, #n
                continue
            if w & 0xFFF != _immediate(size):
                raise ValueError(f"{BASE + at:#x} doesn't move sp by {size:#x}")
            subs, adds = subs + (w >> 23 & 1 ^ 1), adds + (w >> 23 & 1)
            struct.pack_into("<I", code, at, w & ~0xFFF | _immediate(size + FRAME_GROW))
        if subs != 1 or not adds:
            raise ValueError(f"no plain stack frame at {start:#x}")


# "Attack 13 -> 18" beside the equipment lists: the x where each column ends, moved right so that the whole words fit before
# a value of four digits. {start: (end, {x: (new x, places)})}: old value, arrow (narrow), new value
COLUMNS = {
    0x02087664: (0x02088EB4, {0xD1: (0xDC, 7), 0xE1: (0xE4, 7), 0xF9: (0xFD, 15)}),     # vehicle
    # person; the labels 2 px to the left too: the colon of "Weapon 1:" stood on the cursor's bar
    0x0208A2F0: (0x0208B6E0, {0x0F: (0x0D, 6), 0xD9: (0xDC, 5), 0xE5: (0xE4, 5)})}


def column_sites(code):
    """{address: new x} of the `mov rX, #x` that COLUMNS names."""
    out = {}
    for start, (end, moves) in COLUMNS.items():
        for old, (new, places) in moves.items():
            at = [a for a in range(start, end, 4)
                  if struct.unpack_from("<I", code, a - BASE)[0] & 0xFFFF0FFF == 0xE3A00000 | old]
            if len(at) != places:
                raise ValueError(f"{len(at)} places set x to {old:#x} in {start:#x}, not {places}")
            out.update(dict.fromkeys(at, new))
    return out


def _move_columns(code):
    for at, x in column_sites(code).items():
        struct.pack_into("<I", code, at - BASE, struct.unpack_from("<I", code, at - BASE)[0] & ~0xFFF | x)


def patch(arm9, strings, reserve=0):
    """strings: {offset in the ARM9: (bytes, NULs after it)}, moved to the new block; every pointer to them follows.
    reserve: smallest size of the block, to test how much heap the game can spare.
    Returns (arm9, {offset: new RAM address}, report)."""
    code = bytearray(arm9)
    sections, names = asm.assemble((HERE / "engine.s").read_text("utf-8"), {"RESIDENT": RESIDENT})
    looped = _copy_loops(code, {BASE + at for at in strings})
    _grow_frames(code)
    _move_columns(code)
    block = b""
    for s in sections:
        if s.name == "resident":
            block = bytearray(s.code)
        else:
            code[s.org - BASE:s.org - BASE + len(s.code)] = s.code
    where, seen = {}, {}
    for at, (raw, nuls) in strings.items():
        key = raw + b"\0" * nuls
        if key not in seen:
            block += b"\0" * (-len(block) % 4)
            seen[key] = RESIDENT + len(block)
            block += key
        where[at] = seen[key]
    block += b"\0" * (max(0, reserve - len(block)) + -max(reserve, len(block)) % 32)
    if len(block) > RESIDENT_MAX:
        raise ValueError(f"the new block is {len(block):#x} bytes, more than {RESIDENT_MAX:#x}")
    move = {BASE + at: to for at, to in where.items()}
    for o in range(0, len(arm9) & ~3, 4):
        if to := move.get(struct.unpack_from("<I", arm9, o)[0]):
            struct.pack_into("<I", code, o, to)
    first, last, data = struct.unpack_from("<3I", code, PARAMS)
    table = bytes(code[first - BASE:last - BASE])
    used = sum(struct.unpack_from("<I", table, i + 4)[0] for i in range(0, len(table), 12))
    if data + used != first or last - BASE != len(code):
        raise ValueError("the autoload blocks aren't where they were")
    if struct.unpack_from("<I", code, ARENA_LO)[0] != RESIDENT:
        raise ValueError("the heap's start isn't where it was")
    struct.pack_into("<I", code, ARENA_LO, RESIDENT + len(block))
    out = code[:first - BASE] + block + table + struct.pack("<3I", RESIDENT, len(block), 0)
    struct.pack_into("<2I", out, PARAMS, first + len(block), first + len(block) + len(table) + 12)
    return bytes(out), where, f"new RAM {len(block):#x} of {RESIDENT_MAX:#x}, {len(looped)} copy loops"


def help_table(records):
    """[bytes] -> offsets, then the strings; equal ones once."""
    out, at, seen = b"", [], {}
    for raw in records:
        if raw not in seen:
            seen[raw] = 4 * len(records) + len(out)
            out += raw + b"\0"
        at.append(seen[raw])
    return struct.pack(f"<{len(at)}I", *at) + out


def tokens(s):
    """A window string cut into `$x` codes and text."""
    return re.findall(r"\$.|[^$]+", s, re.S)
