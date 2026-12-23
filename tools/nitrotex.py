"""nitrotex.py: every texture inside the game's 3D models (.nsbmd), as PNGs + index.tsv for tools/gfxsheets.py.

  python -X utf8 tools/nitrotex.py OUTDIR [--match REGEX]
"""
import argparse
import re
import struct
from pathlib import Path

import numpy as np
from PIL import Image as Pic

from ndsimage import Image
from nitro import ROM

BITS = {1: 8, 2: 2, 3: 4, 4: 8, 5: 2, 6: 8, 7: 16}


def names(data, at):
    """(name, record bytes) of each entry in a Nitro 3D dictionary."""
    count = data[at + 1]
    unit_at = at + struct.unpack_from("<H", data, at + 6)[0]
    unit, name_off = struct.unpack_from("<HH", data, unit_at)
    recs = unit_at + 4
    for i in range(count):
        raw = data[unit_at + name_off + i * 16:unit_at + name_off + i * 16 + 16]
        yield raw.split(b"\0")[0].decode("ascii", "replace"), data[recs + i * unit:recs + (i + 1) * unit]


def rgb(raw):
    c = np.frombuffer(raw[:len(raw) & ~1], "<u2").astype(np.uint32)
    return np.stack([(c >> s & 31) * 255 // 31 for s in (0, 5, 10)], 1).astype(np.uint8)


def textures(data):
    """(texture name, palette name, RGB array) for each texture in an NSBMD/NSBTX."""
    magic, _, _, _, count = struct.unpack_from("<4sIIHH", data)
    for off in struct.unpack_from(f"<{count}I", data, 16):
        if data[off:off + 4] == b"TEX0":
            break
    else:
        return
    tex_info, tex_at = struct.unpack_from("<H", data, off + 0xE)[0], struct.unpack_from("<I", data, off + 0x14)[0]
    c4_at, c4_idx = struct.unpack_from("<I", data, off + 0x24)[0], struct.unpack_from("<I", data, off + 0x28)[0]
    pal_info, pal_at = struct.unpack_from("<I", data, off + 0x34)[0], struct.unpack_from("<I", data, off + 0x38)[0]
    pals = [(n, struct.unpack_from("<H", r)[0] * 8) for n, r in names(data, off + pal_info)]
    for i, (name, rec) in enumerate(names(data, off + tex_info)):
        par = struct.unpack_from("<I", rec)[0]
        w, h, fmt = 8 << (par >> 20 & 7), 8 << (par >> 23 & 7), par >> 26 & 7
        if fmt not in BITS:
            continue
        at = (par & 0xFFFF) * 8
        near = [p for p in pals if p[0].startswith(name)] or [p for p in pals if name.startswith(p[0][:-3])]
        pname, pat = near[0] if near else pals[min(i, len(pals) - 1)] if pals else ("", 0)
        pal = rgb(data[off + pal_at + pat:off + pal_at + pat + 512])
        pal = np.vstack([pal, np.zeros((256, 3), np.uint8)])[:256]
        size = w * h * BITS[fmt] // 8
        if fmt == 5:
            raw = data[off + c4_at + at:off + c4_at + at + size]
            info = struct.unpack_from(f"<{w * h // 16}H", data, off + c4_idx + at // 2)
            yield name, pname, blocks4(raw, info, w, h, data, off + pal_at + pat)
            continue
        raw = np.frombuffer(data[off + tex_at + at:off + tex_at + at + size], np.uint8)
        if fmt == 7:
            yield name, "", rgb(raw.tobytes()).reshape(h, w, 3)
            continue
        if fmt == 1:
            idx = raw & 31
        elif fmt == 6:
            idx = raw & 7
        elif fmt == 4:
            idx = raw
        elif fmt == 3:
            idx = np.stack([raw & 15, raw >> 4], 1).reshape(-1)
        else:
            idx = np.stack([raw >> s & 3 for s in (0, 2, 4, 6)], 1).reshape(-1)
        yield name, pname, pal[idx].reshape(h, w, 3)


def blocks4(raw, info, w, h, data, pal):
    """4x4 compressed texels."""
    out = np.zeros((h, w, 3), np.uint8)
    for i, word in enumerate(info):
        p = pal + (word & 0x3FFF) * 4
        c = rgb(data[p:p + 8].ljust(8, b"\0")).astype(int)
        mode = word >> 14
        if mode == 0:
            c[3] = 0
        elif mode == 1:
            c[2], c[3] = (c[0] + c[1]) // 2, 0
        elif mode == 3:
            c[2], c[3] = (c[0] * 5 + c[1] * 3) // 8, (c[0] * 3 + c[1] * 5) // 8
        y, x = divmod(i, w // 4)
        for r, b in enumerate(raw[i * 4:i * 4 + 4]):
            out[y * 4 + r, x * 4:x * 4 + 4] = c[[b & 3, b >> 2 & 3, b >> 4 & 3, b >> 6]]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    ap.add_argument("--match", default=".")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    img = Image(ROM.read_bytes())
    rows, bad = [], []
    for path, i in img.paths():
        if not path.endswith("nsbmd") or not re.search(a.match, path):
            continue
        try:
            for name, pal, px in textures(img.files[i]):
                png = f"{path[1:-6].replace('/', '__')}__{re.sub('[^A-Za-z0-9_-]', '_', name)}.png"
                Pic.fromarray(px).save(a.out / png)
                rows.append((png, f"{path} {name}", "", pal, px.shape[1], px.shape[0]))
        except (ValueError, IndexError, struct.error) as e:
            bad.append((path, repr(e)))
    with open(a.out / "index.tsv", "w", encoding="utf-8", newline="\n") as f:
        f.write("png\tstem\ttiles\tpalette\tw\th\n")
        f.writelines("\t".join(map(str, r)) + "\n" for r in rows)
    print(len(rows), "textures,", len(bad), "models failed", bad[:5])


if __name__ == "__main__":
    main()
