"""gfx.py: pictures with lettering, out of the ROM as indexed PNGs and back in (docs/re/graphics.md).

  python -X utf8 tools/gfx.py export STEM.. [--out work/gfx/orig]    a screen or sheet as NAME.png, sprites as NAME@CELL.png
  python -X utf8 tools/gfx.py check                                  every PNG in gfx/en fits its file; exit 1 if not
  python -X utf8 tools/gfx.py preview [--out work/gfx/shown]         gfx/en written into the files and read back
STEM is a path without extension (system/title/title_u). The build writes gfx/en/*.png (apply). An English PNG has the size and the
palette of the exported one; a pixel is its palette index. Sprite cells often share tiles: two PNGs that want different pixels
in one place are an error, and so is ink where no part of the sprite is.
"""
import argparse
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image as Pic

import nitro
from ndsimage import Image

ROOT = Path(__file__).resolve().parents[1]
EN = ROOT / "gfx" / "en"


def name_of(stem):
    return stem.strip("/").replace("/", "__")


# Sprites that show the same tiles in two places where the English needs two pictures ("wan-wan" -> "Bow-Wow")
OWN_TILES = ["/system/bs/bst_264", "/system/bs/bst_265", "/system/bs/bst_266", "/system/bs/bst_267"]


def own_tiles(img, files):
    """Give each part of a one-cell sprite tiles of its own: copies at the end of the NCGR, whose size the game reads."""
    ncer, ncgr = bytearray(img.get(files["NCER"])), bytearray(img.get(files["NCGR"]))
    chars, (cell,) = nitro.Chars(bytes(ncgr)), nitro.cells(ncer)
    p = nitro.block(ncer, b"KBEC")
    base = p + struct.unpack_from("<I", ncer, p + 4)[0]
    oams = base + (16 if struct.unpack_from("<H", ncer, p + 2)[0] & 1 else 8)
    raw, added, used = chars.raw, b"", set()
    for k, (_, _, w, h, tile, *_) in enumerate(cell):
        size = w * h * chars.bpp // 8
        span = set(range(tile * chars.step, tile * chars.step + size))
        if used & span:
            added += b"\0" * (-(len(raw) + len(added)) % chars.step)
            at = oams + struct.unpack_from("<I", ncer, base + 4)[0] + k * 6 + 4
            number = (len(raw) + len(added)) // chars.step
            assert number < 1024, "no tile numbers left"
            struct.pack_into("<H", ncer, at, struct.unpack_from("<H", ncer, at)[0] & ~0x3FF | number)
            added += raw[tile * chars.step:tile * chars.step + size]
        used |= span
    p = nitro.block(ncgr, b"RAHC")
    size, at = struct.unpack_from("<II", ncgr, p + 16)
    ncgr[p + at + size:p + at + size] = added
    struct.pack_into("<I", ncgr, p + 16, size + len(added))
    struct.pack_into("<I", ncgr, p - 4, struct.unpack_from("<I", ncgr, p - 4)[0] + len(added))
    struct.pack_into("<I", ncgr, 8, len(ncgr))
    img.set(files["NCER"], ncer)
    img.set(files["NCGR"], ncgr)


class Sheet:
    """The pictures of one group of files, readable and writable."""

    def __init__(self, img, stem, groups):
        self.img, self.stem, self.files = img, stem, groups[stem]
        path, _ = nitro.find_palette(stem, groups)
        self.palette = nitro.palette(img.get(path))
        self.kinds = [k for k in nitro.TILES if k in self.files]
        if len(self.kinds) == 2 and len(img.get(self.files["NCGR"])) < len(img.get(self.files["NCBR"])):
            self.kinds.reverse()
        self.chars = nitro.Chars(img.get(self.files[self.kinds[0]]))
        self.cells = nitro.cells(img.get(self.files["NCER"])) if "NCER" in self.files else None
        self.px = self.chars.px.copy()
        self.set = np.zeros(len(self.px), bool)

    def _tile(self, n):
        return np.arange(n * 64, n * 64 + 64).reshape(8, 8)

    def places(self, cell=None):
        """(which pixel of the file each pixel of the picture is, -1 = none; what to subtract from its index: the 4bpp bank)."""
        c = self.chars
        if cell is not None:
            return self._cell(self.cells[cell])
        if "NSCR" in self.files:
            data = self.img.get(self.files["NSCR"])
            p = nitro.block(data, b"NRCS")
            w, h, _, kind, size = struct.unpack_from("<HHHHI", data, p)
            raw = data[p + 12:p + 12 + size]
            ent = np.frombuffer(raw, np.uint8 if kind == 1 else "<u2")
            at, bank = np.full((h, w), -1), np.zeros((h, w), int)
            for (y, x), e in zip(nitro.screen_order(w // 8, h // 8, kind), ent):
                t = self._tile(int(e) & 0x3FF)
                t = t[:, ::-1] if e & 0x400 else t
                t = t[::-1] if e & 0x800 else t
                at[y * 8:y * 8 + 8, x * 8:x * 8 + 8] = t
                bank[y * 8:y * 8 + 8, x * 8:x * 8 + 8] = (int(e) >> 12) << 4 if c.bpp == 4 else 0
            return at, bank
        wide = c.w if c.w not in (0, 0xFFFF) else 32
        if c.linear:
            at = np.arange(len(self.px)).reshape(-1, wide * 8)
        else:
            tiles = [self._tile(i) for i in range(len(self.px) // 64)]
            at = np.vstack([np.hstack(tiles[i:i + wide]) for i in range(0, len(tiles), wide)])
        return at, np.zeros(at.shape, int)

    def _obj(self, tile, w, h):
        c = self.chars
        if c.mapping == 0 and not c.linear:
            across, first = (32, tile) if c.bpp == 4 else (16, tile // 2)
            return np.vstack([np.hstack([self._tile(first + r * across + k) for k in range(w // 8)]) for r in range(h // 8)])
        run = np.arange(w * h) + tile * c.step * 8 // c.bpp
        if c.linear:
            return run.reshape(h, w)
        return run.reshape(h // 8, w // 8, 8, 8).swapaxes(1, 2).reshape(h, w)

    def _cell(self, cell):
        x0, y0 = min(o[0] for o in cell), min(o[1] for o in cell)
        x1, y1 = max(o[0] + o[2] for o in cell), max(o[1] + o[3] for o in cell)
        at, bank = np.full((y1 - y0, x1 - x0), -1), np.zeros((y1 - y0, x1 - x0), int)
        for x, y, w, h, tile, hf, vf, b, _ in reversed(cell):
            t = self._obj(tile, w, h)
            t = t[:, ::-1] if hf else t
            t = t[::-1] if vf else t
            spot = slice(y - y0, y - y0 + h), slice(x - x0, x - x0 + w)
            at[spot], bank[spot] = t, b << 4 if self.chars.bpp == 4 else 0
        at[at >= len(self.px)] = -1
        return at, bank

    def picture(self, cell=None):
        at, bank = self.places(cell)
        px = np.where(at >= 0, self.px[at], 0)
        return np.where((px > 0) | (self.cells is None), px + bank, 0).astype(np.uint8)

    def write(self, pic, cell=None):
        """Put a picture back; returns what is wrong with it."""
        at, bank = self.places(cell)
        if pic.shape != at.shape:
            return [f"is {pic.shape[1]}x{pic.shape[0]}, the original {at.shape[1]}x{at.shape[0]}"]
        px = np.where(pic > 0, pic.astype(int) - bank, 0) if self.cells is not None else pic.astype(int) - bank
        out, there = [], at >= 0
        if (px[~there] > 0).any():
            ys, xs = np.nonzero(~there & (px > 0))
            out.append(f"{len(xs)} pixels where the sprite has no part, first at {xs[0]},{ys[0]}")
        if (px < 0).any() or (px >= 1 << self.chars.bpp).any():
            ys, xs = np.nonzero((px < 0) | (px >= 1 << self.chars.bpp))
            out.append(f"{len(xs)} pixels in colours that part can't use, first at {xs[0]},{ys[0]}")
        if out:
            return out
        spot, new = at[there], px[there]
        clash = self.set[spot] & (self.px[spot] != new)
        order = np.argsort(spot, kind="stable")
        s, v = spot[order], new[order]
        inside = (s[1:] == s[:-1]) & (v[1:] != v[:-1])
        if clash.any() or inside.any():
            out.append(f"{int(clash.sum() + inside.sum())} pixels share a tile with another place that wants another pixel")
        self.px[spot], self.set[spot] = new, True
        return out

    def save(self):
        """The pixels into every tile file of the group (a tiled one and a linear one can hold the same picture)."""
        for k in self.kinds:
            path = self.files[k]
            data = bytearray(self.img.get(path))
            other = nitro.Chars(bytes(data))
            px = self.px
            if other.linear != self.chars.linear:
                px = self._relay(other)
                if px is None:
                    continue
            raw = px.astype(np.uint8)
            raw = raw.tobytes() if other.bpp == 8 else (raw[::2] | raw[1::2] << 4).tobytes()
            p = nitro.block(data, b"RAHC")
            at = p + struct.unpack_from("<I", data, p + 20)[0]
            data[at:at + len(raw)] = raw
            self.img.set(path, bytes(data))

    def _relay(self, other):
        """Pixels in the order of the twin file: through each sprite part, as both files hold every part whole."""
        if self.cells is None or len(other.px) != len(self.px):
            return None
        px, mine = other.px.copy(), self.chars
        for cell in self.cells:
            for _, _, w, h, tile, *_ in cell:
                here = self._obj(tile, w, h)
                self.chars = other
                there = self._obj(tile, w, h)
                self.chars = mine
                if here.max() < len(self.px) and there.max() < len(px):
                    px[there] = self.px[here]
        return px


def names(sheet):
    """(PNG name, cell) of a group's pictures; a cell drawn exactly like an earlier one is left out."""
    base = name_of(sheet.stem)
    if sheet.cells is None:
        return [(base, None)]
    seen, out = set(), []
    for i, cell in enumerate(sheet.cells):
        if cell:
            x0, y0 = min(o[0] for o in cell), min(o[1] for o in cell)
            key = tuple((o[0] - x0, o[1] - y0, *o[2:]) for o in cell)
            if key not in seen:
                seen.add(key)
                out.append((f"{base}@{i:02d}", i))
    return out


def english():
    """{stem name: [(PNG, cell)]} of gfx/en."""
    out = {}
    for p in sorted(EN.glob("*.png")):
        base, _, cell = p.stem.partition("@")
        out.setdefault(base, []).append((p, int(cell) if cell else None))
    return out


def apply(img):
    """Write gfx/en into the image; raises ValueError with everything that doesn't fit. Returns the number of pictures."""
    groups, bad, done = nitro.groups(img), [], 0
    stems = {name_of(s): s for s in groups}
    for base, pics in english().items():
        if base not in stems:
            bad.append(f"{base}: no such graphics in the ROM")
            continue
        if stems[base] in OWN_TILES:
            own_tiles(img, groups[stems[base]])
        sheet = Sheet(img, stems[base], groups)
        for path, cell in pics:
            with Pic.open(path) as pic:
                if pic.mode != "P":
                    bad.append(f"{path.name}: not an indexed PNG")
                    continue
                bad += [f"{path.name}: {p}" for p in sheet.write(np.array(pic), cell)]
            done += 1
        sheet.save()
    if bad:
        raise ValueError("gfx/en: " + "; ".join(bad))
    return done


def export(img, stems, out):
    groups = nitro.groups(img)
    for stem in stems:
        sheet = Sheet(img, "/" + stem.strip("/"), groups)
        for name, cell in names(sheet):
            nitro.to_png(sheet.picture(cell), sheet.palette, out / f"{name}.png")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("export", "check", "preview"))
    ap.add_argument("stems", nargs="*")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    img = Image(nitro.ROM.read_bytes())
    if args.command == "export":
        export(img, args.stems, args.out or ROOT / "work/gfx/orig")
        return
    try:
        done = apply(img)
    except ValueError as e:
        sys.exit(str(e).replace("; ", "\n"))
    if args.command == "preview":
        stems = {name_of(s): s for s in nitro.groups(img)}
        export(img, [stems[b] for b in english()], args.out or ROOT / "work/gfx/shown")
    print(f"gfx/en: {done} pictures fit")


if __name__ == "__main__":
    main()
