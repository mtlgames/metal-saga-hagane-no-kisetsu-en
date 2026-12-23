"""gfx_opening.py: the opening's credits, story text and password screen in English (gfx/en/system__bs__bst_*).

  python -X utf8 tools/gfx_opening.py
"""
import numpy as np

import gfxdraw as g

BLACK = 1              # the opaque black behind the story text
OUTLINE = 19
SERIF = "NotoSerif.ttf"
SANS = "RobotoCondensed.ttf"


def name(n):
    return f"system__bs__bst_{n}@00"


def ramp(n):
    """The grey levels the Japanese letters of a picture use, outline colour first, darkest body colour last."""
    pal = g.palette(name(n)).astype(int)
    used = [int(i) for i in np.unique(g.orig(name(n))) if 2 <= i <= OUTLINE]
    return np.array(sorted(used, key=lambda i: -pal[i].sum()))


def lettering(px, n, text, cx, top, size, width, gap=0, space=5):
    """Dark serif letters with a light outline, centred on cx. top: the first row of the outline of a capital.
    width: the font's width axis (62-100); gap: extra pixels between letters."""
    axes = [600, width]                                              # NotoSerif's order: weight, width
    look = {"spacing": gap} if gap else {}
    # word by word: the outlines eat two pixels of the font's own narrow space
    words = []
    for word in text.split():
        a = g.soft(word + "\n", SERIF, size, axes, crop=False, **look)
        cols = np.nonzero((a >= 40).any(0))[0]
        words += [a[:, cols[0]:cols[-1] + 1], np.zeros((a.shape[0], space), a.dtype)]
    grey = np.hstack(words[:-1])
    head = g.soft("H\n", SERIF, size, axes, crop=False, **look)
    cap = int(np.nonzero((head >= 128).any(1))[0][0])
    ys, xs = np.nonzero(grey >= 40)
    grey = grey[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    a = np.clip((grey / 255.0 - 0.12) / 0.66, 0, 1)
    h, w = a.shape
    x = int(round(cx - w / 2))
    y = top + 1 + (ys.min() - cap)
    if x < 1 or y < 1 or x + w + 1 > px.shape[1] or y + h + 1 > px.shape[0]:
        raise ValueError(f"{text!r}: {w}x{h} at {x},{y} leaves the picture")
    g.put(px, g.grow(a >= 0.35), x - 1, y - 1, OUTLINE)
    levels = ramp(n)
    idx = levels[np.rint(a * (len(levels) - 1)).astype(int)]
    view = px[y:y + h, x:x + w]
    view[a > 0.08] = idx[a > 0.08]


def credits():
    # one line (128 px of the sprite's own tiles in 103 and 105) is too short: the role above the name
    for n, role, who in ((103, "Story", "Hiroshi Miyaoka"), (104, "Artwork", "Shuji Imai"),
                         (105, "Music", "Satoshi Kadokura")):
        px = g.orig(name(n))
        px[:] = BLACK
        lettering(px, n, role, 128, 78, 14, 70, gap=1)
        lettering(px, n, who, 128, 98, 14, 70, gap=1)
        g.save(name(n), px)


def story():
    # each entry: (top row, rows from line to line, font size, width, lines)
    pages = {
        107: [(1, 0, 11, 65, ["Early in the 21st century..."]),
              (106, 18, 12, 80, ["To save the Earth from", "environmental collapse,", "humanity completed the giant",
                                 'electronic brain known as "Noah."'])],
        108: [(73, 19, 12, 80, ["But without warning, Noah", "rose up against humankind."])],
        # all five lines of the second block end inside this picture, so 270 (the rest of the scroll) is blank
        109: [(1, 19, 12, 80, ["So began the legendary", '"Great Destruction."']),
              (104, 16, 12, 80, ["In a mere ten years,", "human civilization collapsed,", "and the land became a hell",
                                 "stalked by grotesque monsters", "and unmanned killing machines..."])],
        270: [],
        271: [(90, 0, 12, 80, ["The next day..."])],
    }
    for n, blocks in pages.items():
        px = g.orig(name(n))
        px[:] = BLACK
        for top, pitch, size, width, lines in blocks:
            for i, text in enumerate(lines):
                # 107's top line has 128 px of tiles of its own, so its words stand closer
                lettering(px, n, text, 128, top + i * pitch, size, width, space=4 if size == 11 else 5)
        g.save(name(n), px)


HINT = "Socrates's Favorite Food"
STEPS = ["B", "Bow", "Bow-W", "Bow-Wow", "Bow-Wow G", "Bow-Wow Gour", "Bow-Wow Gourmet"]
# From picture 264 on, the sprite parts at x 72 and x 104 show the same tiles (Japanese wan-wan): gfx.OWN_TILES splits them.


def hint_masks():
    """The hint's letters and their black shadow, as whole-picture masks."""
    m = np.zeros((192, 256), bool)
    letters = np.zeros((192, 256), np.uint8)
    g.write(letters, HINT, 40, 216, 140, 1, SANS, 14, spacing=1)
    m |= letters > 0
    shadow = np.zeros_like(m)
    for dy, dx in ((0, 1), (1, 0), (1, 1)):
        shadow[dy:, dx:] |= m[:192 - dy, :256 - dx]
    return m, shadow & ~m


def password():
    ink, shadow = hint_masks()
    for step, n in enumerate(range(260, 268)):
        px = g.orig(name(n))
        area = px[126:147, 56:200]
        row = px[126:147, 60:61]                       # the plate is one colour per row
        old = (area == 128) | (area == 1)
        area[old] = np.broadcast_to(row, area.shape)[old]
        px[shadow] = 1
        px[ink] = 128
        if step:
            wide = 16 * step                            # the sprite parts that hold the typed letters
            px[80:96, 72:72 + wide] = 0
            g.write(px, STEPS[step - 1], 73, 72 + wide, 92, 131, SANS, 13, align="left", spacing=1)
        g.save(name(n), px)

    px = g.orig(name(268))
    rows = slice(136, 144)                              # what shows under the "PassWord OK!" box
    area = px[rows, 56:200]
    row = px[rows, 60:61]
    old = (area == 142) | (area == 1)
    area[old] = np.broadcast_to(row, area.shape)[old]
    for mask, index in ((shadow, 1), (ink, 142)):
        px[rows][mask[rows]] = index
    g.save(name(268), px)


if __name__ == "__main__":
    credits()
    story()
    password()
