"""nitro.py: decode this game's Nitro 2D graphics (NCLR palettes, NCGR/NCBR tiles, NSCR screens, NCER cells).

  python -X utf8 tools/nitro.py render PATH.. [--out DIR]    PNGs of graphics files named by their path in the ROM
  python -X utf8 tools/nitro.py sweep DIR [--match REGEX]    every graphics group, as PNGs + index.tsv

A graphics group is the files that share a stem: x.NCGR + x.NCLR + x.NSCR (a background) or x.NCER (sprites).
"""
import argparse
import re
import struct
from pathlib import Path

import numpy as np
from PIL import Image as Pic

from ndsimage import Image

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Metal Saga - Hagane no Kisetsu (Japan).nds"
TILES = ("NCGR", "NCBR")
OBJ_SIZE = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64),
            (1, 0): (16, 8), (1, 1): (32, 8), (1, 2): (32, 16), (1, 3): (64, 32),
            (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}


def block(data, magic):
    """Offset of a block's payload (after its 8-byte header)."""
    off, count = struct.unpack_from("<HH", data, 12)
    for _ in range(count):
        name, size = struct.unpack_from("<4sI", data, off)
        if name == magic:
            return off + 8
        off += size
    raise ValueError(f"no {magic} block")


def palette(data):
    p = block(data, b"TTLP")
    size, at = struct.unpack_from("<II", data, p + 8)
    raw = np.frombuffer(data[p + at:p + at + size], "<u2").astype(np.uint32)
    rgb = np.stack([(raw >> s & 31) * 255 // 31 for s in (0, 5, 10)], 1).astype(np.uint8)
    out = np.zeros((max(256, len(rgb)), 3), np.uint8)
    out[:len(rgb)] = rgb
    return out


class Chars:
    """The pixels of an NCGR/NCBR."""

    def __init__(self, data):
        p = block(data, b"RAHC")
        self.h, self.w, self.fmt, self.mapping, lin, size, at = struct.unpack_from("<HHIIIII", data, p)
        self.linear = bool(lin & 0xFF)
        self.bpp = 8 if self.fmt == 4 else 4
        self.raw = data[p + at:p + at + size]
        b = np.frombuffer(self.raw, np.uint8)
        self.px = b if self.bpp == 8 else np.stack([b & 15, b >> 4], 1).reshape(-1)
        self.step = 32 << (self.mapping >> 20 & 3)      # bytes per OBJ tile number (1D mapping)

    def tile(self, n):
        t = self.px[n * 64:n * 64 + 64]
        return t.reshape(8, 8) if len(t) == 64 else np.zeros((8, 8), np.uint8)

    def picture(self, width=None):
        """All pixels as one sheet: `width` in tiles (default: the file's own, else 32)."""
        own = self.w if self.w not in (0, 0xFFFF) else 0
        w = width or own or 32
        if self.linear:
            rows = -(-len(self.px) // (w * 8))
            out = np.zeros(rows * w * 8, np.uint8)
            out[:len(self.px)] = self.px
            return out.reshape(rows, w * 8)
        n = len(self.px) // 64
        rows = -(-n // w)
        out = np.zeros((rows * 8, w * 8), np.uint8)
        for i in range(n):
            y, x = divmod(i, w)
            out[y * 8:y * 8 + 8, x * 8:x * 8 + 8] = self.tile(i)
        return out

    def obj(self, name, w, h):
        """The pixels of one OBJ. Mapping 0 is 2D (a sheet 32 tiles wide), the others 1D."""
        if self.mapping == 0 and not self.linear:
            across = 32 if self.bpp == 4 else 16
            first = name if self.bpp == 4 else name // 2
            return np.vstack([np.hstack([self.tile(first + r * across + c) for c in range(w // 8)])
                              for r in range(h // 8)])
        at = name * self.step * 8 // self.bpp
        run = self.px[at:at + w * h]
        if len(run) < w * h:
            run = np.concatenate([run, np.zeros(w * h - len(run), np.uint8)])
        if self.linear:
            return run.reshape(h, w)
        return run.reshape(h // 8, w // 8, 8, 8).swapaxes(1, 2).reshape(h, w)


def screen_order(cols, rows, kind=0):
    """(row, column) of each screen entry: 32x32-tile blocks, smaller at the right and bottom edges of the map.
    Affine screens (kind 1, 2) are plain rows."""
    side = 32 if kind == 0 else max(cols, rows)
    for by in range(0, rows, side):
        for bx in range(0, cols, side):
            for y in range(by, min(by + side, rows)):
                for x in range(bx, min(bx + side, cols)):
                    yield y, x


def screen(data, chars):
    """An NSCR drawn with its tiles: palette indices, 4bpp ones with the bank added."""
    p = block(data, b"NRCS")
    w, h, _mode, kind, size = struct.unpack_from("<HHHHI", data, p)
    raw = data[p + 12:p + 12 + size]
    if kind == 1:
        ent = np.frombuffer(raw, np.uint8).astype(np.uint16)
    else:
        ent = np.frombuffer(raw[:len(raw) & ~1], "<u2")
    out = np.zeros((h, w), np.uint8)
    for (y, x), e in zip(screen_order(w // 8, h // 8, kind), ent):
        t = chars.tile(int(e) & 0x3FF)
        if e & 0x400:
            t = t[:, ::-1]
        if e & 0x800:
            t = t[::-1]
        if chars.bpp == 4:
            t = t + ((int(e) >> 12) << 4)
        out[y * 8:y * 8 + 8, x * 8:x * 8 + 8] = t
    return out


def cells(data):
    """Every cell of an NCER: a list of (x, y, w, h, tile, hflip, vflip, bank, is8)."""
    p = block(data, b"KBEC")
    count, attr, at = struct.unpack_from("<HHI", data, p)
    step = 16 if attr & 1 else 8
    base = p + at
    oams = base + count * step
    out = []
    for i in range(count):
        n, _, off = struct.unpack_from("<HHI", data, base + i * step)
        cell = []
        for k in range(n):
            a0, a1, a2 = struct.unpack_from("<3H", data, oams + off + k * 6)
            w, h = OBJ_SIZE.get((a0 >> 14, a1 >> 14), (8, 8))
            y = (a0 & 0xFF) - (256 if a0 & 0x80 else 0)
            x = (a1 & 0x1FF) - (512 if a1 & 0x100 else 0)
            rot = a0 & 0x100
            cell.append((x, y, w, h, a2 & 0x3FF, bool(a1 & 0x1000) and not rot, bool(a1 & 0x2000) and not rot,
                         a2 >> 12, bool(a0 & 0x2000)))
        out.append(cell)
    return out


def cell_picture(cell, chars):
    if not cell:
        return np.zeros((8, 8), np.uint8)
    x0, y0 = min(c[0] for c in cell), min(c[1] for c in cell)
    x1, y1 = max(c[0] + c[2] for c in cell), max(c[1] + c[3] for c in cell)
    out = np.zeros((y1 - y0, x1 - x0), np.uint8)
    for x, y, w, h, tile, hf, vf, bank, _ in reversed(cell):
        px = chars.obj(tile, w, h)
        if hf:
            px = px[:, ::-1]
        if vf:
            px = px[::-1]
        view = out[y - y0:y - y0 + h, x - x0:x - x0 + w]
        ink = px != 0
        view[ink] = px[ink] + (bank << 4 if chars.bpp == 4 else 0)
    return out


def pack(pics, width=512, gap=4):
    """Lay cell pictures out in rows; returns one index picture (0 = empty)."""
    rows, row, x, tall = [], [], 0, 0
    for p in pics:
        if row and x + p.shape[1] > width:
            rows.append((row, tall))
            row, x, tall = [], 0, 0
        row.append((x, p))
        x += p.shape[1] + gap
        tall = max(tall, p.shape[0])
    if row:
        rows.append((row, tall))
    wide = max(max(x + p.shape[1] for x, p in r) for r, _ in rows)
    out = np.zeros((sum(t + gap for _, t in rows), max(wide, 8)), np.uint8)
    y = 0
    for r, t in rows:
        for x, p in r:
            out[y:y + p.shape[0], x:x + p.shape[1]] = p
        y += t + gap
    return out


def to_png(idx, pal, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    pic = Pic.fromarray(idx, "P")
    pic.putpalette(pal[:256].tobytes())
    pic.save(path)


def groups(img):
    """stem -> {EXT: path} for every graphics file."""
    out = {}
    for path, _ in img.paths():
        stem, _, ext = path.rpartition(".")
        if ext in ("NCGR", "NCBR", "NCLR", "NSCR", "NCER"):
            out.setdefault(stem, {})[ext] = path
    return out


def find_palette(stem, all_groups):
    """The group's own palette, else the nearest one by name in the same folder."""
    # A map's sprites (x.NCGR + x.NCER) use x_obj.NCLR; its layers (x_1, x_2, x_3, variants x_200..) use x.NCLR.
    sprites = "NCER" in all_groups[stem] and "NCLR" in all_groups.get(stem + "_obj", {})
    for s in ([stem + "_obj"] if sprites else []) + [stem, re.sub(r"_\d+$", "", stem)]:
        if "NCLR" in all_groups.get(s, {}):
            return all_groups[s]["NCLR"], True
    folder = stem.rsplit("/", 1)[0] + "/"
    best = [s for s in all_groups if s.startswith(folder) and "NCLR" in all_groups[s]]
    if not best:
        return None, False

    def common(s):
        n = 0
        for a, b in zip(s, stem):
            if a != b:
                break
            n += 1
        return n
    return all_groups[max(best, key=common)]["NCLR"], False


def draw(img, stem, all_groups, out):
    g = all_groups[stem]
    pal_path, own = find_palette(stem, all_groups)
    pal = palette(img.get(pal_path)) if pal_path else np.stack([np.arange(256)] * 3, 1).astype(np.uint8)
    name = stem.strip("/").replace("/", "__")
    made = []
    kinds = [k for k in TILES if k in g]
    if "NCGR" in g and "NCBR" in g:
        # tiled and linear twins of one picture, except /combat/effect/eff01, whose NCGR is a stub
        kinds = ["NCGR" if len(img.get(g["NCGR"])) >= len(img.get(g["NCBR"])) else "NCBR"]
    for k in kinds:
        chars = Chars(img.get(g[k]))
        if "NSCR" in g:
            pic = screen(img.get(g["NSCR"]), chars)
        elif "NCER" in g:
            pic = pack([cell_picture(c, chars) for c in cells(img.get(g["NCER"]))])
        else:
            pic = chars.picture()
        path = out / f"{name}.png"
        to_png(pic, pal, path)
        made.append((path.name, stem, k, "own" if own else f"borrowed {pal_path}", pic.shape[1], pic.shape[0]))
    layer = stem[:-2]       # x_201 is another screen over the tiles of layer x_2
    if not kinds and "NSCR" in g and "NCGR" in all_groups.get(layer, {}):
        pic = screen(img.get(g["NSCR"]), Chars(img.get(all_groups[layer]["NCGR"])))
        to_png(pic, pal, out / f"{name}.png")
        made.append((f"{name}.png", stem, f"NCGR of {layer}", "own", pic.shape[1], pic.shape[0]))
    elif not kinds and "NSCR" in g:
        made.append(("", stem, "NSCR without tiles", "", 0, 0))
    return made


def draw_map(img, base, all_groups, out):
    """The layers x_1, x_2, x_3 of a map as one picture: 3 (floor, water) at the bottom, 1 on top."""
    pal = palette(img.get(all_groups[base]["NCLR"]))
    pics = []
    for k in range(1, 10):
        g = all_groups.get(f"{base}_{k}", {})
        if "NSCR" in g and "NCGR" in g:
            pics.append(screen(img.get(g["NSCR"]), Chars(img.get(g["NCGR"]))))
    if not pics:
        return []
    full = np.zeros((max(p.shape[0] for p in pics), max(p.shape[1] for p in pics)), np.uint8)
    for p in reversed(pics):
        view = full[:p.shape[0], :p.shape[1]]
        ink = p & 15 != 0
        view[ink] = p[ink]
    name = base.strip("/").replace("/", "__") + "__map.png"
    to_png(full, pal, out / name)
    return [(name, base + " (map)", f"{len(pics)} layers", "own", full.shape[1], full.shape[0])]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render")
    r.add_argument("paths", nargs="+")
    r.add_argument("--out", type=Path, default=ROOT / "work" / "gfx" / "render")
    s = sub.add_parser("sweep")
    s.add_argument("out", type=Path)
    s.add_argument("--match", default=".")
    a = ap.parse_args()
    img = Image(ROM.read_bytes())
    all_groups = groups(img)
    if a.cmd == "render":
        stems = [p.rsplit(".", 1)[0] for p in a.paths]
    else:
        stems = [g for g in all_groups if re.search(a.match, g)]
    rows, failed = [], []
    for stem in stems:
        try:
            if a.cmd == "sweep" and "NCLR" in all_groups[stem]:
                rows += draw_map(img, stem, all_groups, a.out)
            rows += draw(img, stem, all_groups, a.out)
        except (ValueError, IndexError, struct.error) as e:
            failed.append((stem, repr(e)))
    if a.cmd == "sweep":
        a.out.mkdir(parents=True, exist_ok=True)
        with open(a.out / "index.tsv", "w", encoding="utf-8", newline="\n") as f:
            f.write("png\tstem\ttiles\tpalette\tw\th\n")
            f.writelines("\t".join(map(str, row)) + "\n" for row in rows)
    print(len(rows), "pictures,", len(failed), "failed", *failed[:10], sep="\n" if failed else " ")


if __name__ == "__main__":
    main()
