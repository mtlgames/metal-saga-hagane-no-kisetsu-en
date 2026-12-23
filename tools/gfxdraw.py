"""gfxdraw.py: lettering for the redrawn pictures; the tools/gfx_<group>.py scripts import it (docs/graphics-brief.md).

Pictures are arrays of palette indices. orig(name) reads the Japanese one (exported from the ROM on first use), save(name, px) writes
gfx/en/<name>.png with the same palette. mask() gives crisp letters, soft() grey ones for nearest().
"""
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image as Pic
from PIL import ImageDraw, ImageFont

import gfx
import nitro
from ndsimage import Image

ROOT = Path(__file__).resolve().parents[1]
ORIG, EN, FONTS = ROOT / "work/gfx/orig", ROOT / "gfx/en", ROOT / "fonts"


@lru_cache(None)
def _rom():
    img = Image(nitro.ROM.read_bytes())
    groups = nitro.groups(img)
    return img, groups, {gfx.name_of(s): s for s in groups}


@lru_cache(None)
def _picture(name):
    path = ORIG / f"{name}.png"
    if not path.exists():
        img, _, stems = _rom()
        gfx.export(img, [stems[name.split("@")[0]]], ORIG)
    with Pic.open(path) as pic:
        pal = np.array(pic.getpalette(), np.uint8).reshape(-1, 3)
        return np.array(pic), np.vstack([pal, np.zeros((256 - len(pal), 3), np.uint8)])


def orig(name):
    """Indices of the Japanese picture, a copy to draw on."""
    return _picture(name)[0].copy()


def palette(name):
    return _picture(name)[1]


def save(name, px):
    pic, pal = _picture(name)
    if px.shape != pic.shape:
        raise ValueError(f"{name}: {px.shape} is not {pic.shape}")
    nitro.to_png(px.astype(np.uint8), pal, EN / f"{name}.png")


def _font(font, size, axes):
    f = ImageFont.truetype(str(FONTS / font), size)
    if axes:
        f.set_variation_by_axes(axes)
    return f


def _crop(a):
    ys, xs = np.nonzero(a)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def soft(text, font, size, axes=None, spacing=0, xscale=1.0, crop=True):
    """Letters as grey levels 0-255. axes: a variable font's settings, as [700]."""
    f = _font(font, size, axes)
    wide = int(sum(f.getlength(c) + spacing for c in text)) + 4 * size
    pic = Pic.new("L", (wide, size * 3))
    d, x = ImageDraw.Draw(pic), float(size)
    if spacing:
        for c in text:
            d.text((round(x), size), c, 255, font=f)
            x += f.getlength(c) + spacing
    else:
        d.text((x, size), text, 255, font=f)
    if xscale != 1.0:
        pic = pic.resize((round(wide * xscale), pic.height), Pic.LANCZOS)
    a = np.array(pic)
    return _crop(a) if crop else a


def mask(text, font, size, axes=None, spacing=0, xscale=1.0, level=128):
    """Letters as True/False, for pixel fonts at their own size and for hard edges."""
    return _crop(soft(text, font, size, axes, spacing, xscale, crop=False) >= level)


def grow(m, corners=True, by=1):
    """The mask and its outline; pad it first, or the outline is cut at the edge (this pads by itself: +by on each side)."""
    a = np.pad(m, by)
    for _ in range(by):
        b = a.copy()
        b[1:] |= a[:-1]
        b[:-1] |= a[1:]
        b[:, 1:] |= a[:, :-1]
        b[:, :-1] |= a[:, 1:]
        if corners:
            c = a.copy()
            c[:, 1:] |= a[:, :-1]
            c[:, :-1] |= a[:, 1:]
            b[1:] |= c[:-1]
            b[:-1] |= c[1:]
        a = b
    return a


def put(px, m, x, y, index):
    """Draw a mask in one colour; raises when it leaves the picture, so nothing is cut off unseen."""
    h, w = m.shape
    if x < 0 or y < 0 or y + h > px.shape[0] or x + w > px.shape[1]:
        raise ValueError(f"{w}x{h} at {x},{y} leaves the {px.shape[1]}x{px.shape[0]} picture")
    px[y:y + h, x:x + w][m] = index


def centre(m, x0, x1):
    """x that centres a mask between x0 and x1 (x1 not included)."""
    return x0 + (x1 - x0 - m.shape[1]) // 2


def label(px, m, x, y, ink, edge=None, corners=True):
    """A mask at x, y with an outline one pixel around it."""
    if edge is not None:
        put(px, grow(m, corners), x - 1, y - 1, edge)
    put(px, m, x, y, ink)


def write(px, text, x0, x1, baseline, ink, font, size, edge=None, align="centre", corners=True, **look):
    """Hard-edged text between x0 and x1 (not included) with its baseline on a row, so p and q hang below it and labels line up.
    look: axes, spacing, xscale, level as for mask()."""
    whole = soft(text + "\n", font, size, look.get("axes"), look.get("spacing", 0), look.get("xscale", 1.0), crop=False)
    m = whole >= look.get("level", 128)
    top = int(np.nonzero(m.any(1))[0][0])
    foot = size + _font(font, size, look.get("axes")).getmetrics()[0]  # soft() draws from row `size` down
    m = _crop(m)
    pad = 1 if edge is not None else 0
    if m.shape[1] + 2 * pad > x1 - x0:
        raise ValueError(f"{text!r} is {m.shape[1] + 2 * pad} px wide, room for {x1 - x0}")
    x = {"centre": centre(m, x0, x1), "left": x0 + pad, "right": x1 - pad - m.shape[1]}[align]
    label(px, m, x, baseline - (foot - top) + 1, ink, edge, corners)


def nearest(rgb, pal, allowed):
    """An RGB picture (h, w, 3) as the nearest of the allowed palette indices."""
    allowed = np.array(sorted(allowed))
    diff = rgb[:, :, None, :].astype(int) - pal[allowed][None, None].astype(int)
    return allowed[(diff ** 2).sum(-1).argmin(-1)]


def blend(px, pal, grey, x, y, colour, allowed):
    """Soft letters over a picture: grey 255 = colour, 0 = what is there; every touched pixel goes to the nearest allowed index."""
    h, w = grey.shape
    if x < 0 or y < 0 or y + h > px.shape[0] or x + w > px.shape[1]:
        raise ValueError(f"{w}x{h} at {x},{y} leaves the picture")
    view = px[y:y + h, x:x + w]
    a = grey[..., None] / 255.0
    new = nearest(pal[view] * (1 - a) + np.array(colour) * a, pal, allowed)
    view[grey > 0] = new[grey > 0]
