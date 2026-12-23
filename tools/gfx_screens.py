"""gfx_screens.py: the computer screens, mini-game plates, jukebox button and poster stamp in English -> gfx/en (docs/graphics-brief.md).

  python -X utf8 tools/gfx_screens.py
"""
import numpy as np
from PIL import Image as Pic

import gfxdraw as g

C = "system__computer__com_s_"
BOLD = "RobotoCondensed.ttf"


def pick(name, used, rgb):
    """The palette index among `used` nearest to a colour."""
    used = [i for i in np.unique(used) if i != 0]
    return int(g.nearest(np.array([[rgb]]), g.palette(name), used)[0, 0])


def layers(px, m, x, y, ink, top, shadow, offsets, toprows=3):
    """Letters with a drop shadow; the first rows of the letters in a second, paler or greyer colour (as the Japanese)."""
    for dx, dy in offsets:
        g.put(px, m, x + dx, y + dy, shadow)
    head = m.copy()
    head[toprows:] = False
    g.put(px, m, x, y, ink)
    g.put(px, head, x, y, top)


def retile(px, src, x0, x1, y0, y1, base):
    """Background under the old letters: the damask repeats every 32 columns, so take the clean tile that starts at `base`."""
    x = np.arange(x0, x1)
    px[y0:y1, x0:x1] = src[y0:y1][:, base + (x - base) % 32]


def title(px, name, text, x0, x1):
    old = g.orig(name)[23:43, 86:179]
    door = C + "door"
    if name == door:
        retile(px, g.orig(name), x0, x1, 23, 44, 54)
    else:  # their own clean stretches are narrower than one tile: the door screen's plate, in this palette
        x = np.arange(x0, x1)
        rgb = g.palette(door)[g.orig(door)[23:44][:, 54 + (x - 54) % 32]]
        own = g.orig(name)
        allowed = np.unique(np.hstack([own[23:44, 54:80], own[23:44, 178:204]]))
        px[23:44, x0:x1] = g.nearest(rgb, g.palette(name), allowed)
    m = g.mask(text, BOLD, 16, axes=[700], spacing=0.6)
    layers(px, m, 129 - m.shape[1] // 2, 27, pick(name, old, (65, 65, 115)), pick(name, old, (115, 115, 148)),
           pick(name, old, (255, 255, 255)), ((1, 0), (0, 1), (1, 1)))


def button(px, name, text, x, y, old):
    m = g.mask(text, BOLD, 14, axes=[700], spacing=0.5)
    layers(px, m, x, y, pick(name, old, (255, 255, 255)), pick(name, old, (205, 197, 213)), pick(name, old, (49, 32, 90)),
           ((1, 1), (2, 2), (2, 1), (1, 2)), 2)
    return x + m.shape[1] + 2


def footer(px, name):
    """神話 -> Shinwa; "(C)2006" stays. The background tile is rebuilt from every background pixel of the strip."""
    src = g.orig(name)
    pal = g.palette(name)
    old = src[173:184, 135:176]
    ink = pick(name, old, (189, 172, 255))
    back = {pick(name, src[173:184, 74:82], c) for c in ((74, 41, 139), (82, 49, 164), (74, 49, 148))}
    for y in range(173, 184):
        row = src[y]
        for x in range(134, 177):
            same = [row[k] for k in range(x % 32, 246, 32) if k >= 26 and row[k] in back]
            px[y, x] = max(set(same), key=same.count) if same else row[74 + (x - 74) % 8]
    grey = g.soft("Shinwa", BOLD, 11, axes=[700], spacing=0.5)
    g.blend(px, pal, grey, 138, 182 - grey.shape[0],pal[ink], back | {ink, pick(name, old, (131, 115, 197)),
                                                                         pick(name, old, (131, 115, 213))})


def screens():
    name = C + "door"
    px = g.orig(name)
    title(px, name, "Door Control", 86, 172)
    for text, y in (("Open Door", 83), ("Close Door", 123)):
        old = g.orig(name)[y - 3:y + 16, 116:158]
        retile(px, g.orig(name), 116, 158, y - 3, y + 16, 158)
        button(px, name, text, 118, y, old)
    footer(px, name)
    g.save(name, px)

    name = C + "hor"
    px = g.orig(name)
    title(px, name, "Hologram Control", 76, 182)
    for text, y in (("Scenery", 75), ("People", 107), ("Monsters", 139)):
        old = g.orig(name)[y - 2:y + 16, 108:146]
        retile(px, g.orig(name), 106, 148, y - 3, y + 17, 160)
        end = button(px, name, text, 89, y, old)
        assert end <= 146, f"{text} reaches {end}, under the switches"
    footer(px, name)
    g.save(name, px)

    name = C + "rift"
    px = g.orig(name)
    title(px, name, "Lift Control", 86, 172)
    footer(px, name)
    g.save(name, px)


def floors():
    for n in range(1, 5):
        name = f"{C}rift_obj@{n:02d}"
        old = g.orig(name)
        px = np.zeros_like(old)
        m = g.mask(f"Basement {n}", BOLD, 13, axes=[700], spacing=0.4)
        layers(px, m, (px.shape[1] - m.shape[1] - 1) // 2, 3, pick(name, old, (255, 255, 255)),
               pick(name, old, (205, 197, 213)), pick(name, old, (49, 32, 90)), ((1, 0), (1, 1), (0, 1)), 2)
        g.save(name, px)


# 7 rows high, 1 to 4 wide: the switches are one 16x16 sprite each
TALL = {
    "A": ".##./#..#/#..#/####/#..#/#..#/#..#", "B": "##./#.#/#.#/##./#.#/#.#/##.",
    "D": "##./#.#/#.#/#.#/#.#/#.#/##.", "E": "###/#../#../##./#../#../###",
    "F": "###/#../#../##./#../#../#..", "G": ".##/#../#../#.#/#.#/#.#/.##",
    "I": "#/#/#/#/#/#/#", "L": "#../#../#../#../#../#../###",
    "N": "#..#/##.#/##.#/#.##/#.##/#..#/#..#", "O": ".##./#..#/#..#/#..#/#..#/#..#/.##.",
    "P": "##./#.#/#.#/##./#../#../#..", "R": "##./#.#/#.#/##./#.#/#.#/#.#",
    "S": ".##/#../#../.#./..#/..#/##.", "T": "###/.#./.#./.#./.#./.#./.#.",
    "U": "#.#/#.#/#.#/#.#/#.#/#.#/###",
}
# Six switches of 16 px stand in a row, too narrow for "Birds", "Beasts", "Plants": the four kinds are pictures
SWITCH = {2: "OFF", 3: "ON", 4: "ALL"}
ICONS = {5: """
........###...
.......#####..
.......##.####
.......#####..
#.....######..
##...#######..
############..
.###########..
..#########...
...#######....
.....###......
.....#.#......
....##.##.....""", 6: """
...##...##....
..###...###...
..###...###...
#..##...##..#.
###.......###.
###..###..###.
.##.#####.##..
...#######....
..#########...
..#########...
..#########...
...###.###....
..............""", 7: """
...#.....#....
....#...#.....
.....###......
#...#####...#.
.#.##.#.##.#..
..####.####...
.#####.#####..
#.####.####.#.
..####.####...
.#####.#####..
#..###.###..#.
....##.##.....
.....#.#......""", 8: """
.....###......
.....###......
..##.###.##...
.####...####..
.###..#..###..
.####...####..
..##.###.##...
.....###......
......#...##..
.##...#..###..
.####.#.###...
..#######.....
......#......."""}


def word(text):
    cols = []
    for c in text:
        rows = TALL[c].split("/")
        cols.append(np.array([[p == "#" for p in r] for r in rows]))
        cols.append(np.zeros((7, 1), bool))
    return np.hstack(cols[:-1])


def switches():
    pics = {c: (word(t), 4) for c, t in SWITCH.items()}
    pics.update((c, (np.array([[p == "#" for p in row] for row in t.split()]), 1)) for c, t in ICONS.items())
    for cell, (m, y) in pics.items():
        name = f"{C}hor_obj@{cell:02d}"
        old = g.orig(name)
        px = np.zeros_like(old)
        layers(px, m, max(0, (16 - m.shape[1] - 1) // 2), y, pick(name, old, (255, 255, 255)),
               pick(name, old, (205, 197, 213)), pick(name, old, (49, 32, 90)), ((1, 1),), 2)
        g.save(name, px)


def hacking():
    name = "system__computer__input_device_obj@05"
    px = g.orig(name)
    px[11:21, 4:57] = 7
    px[21, 5:56] = 6
    m = g.mask("Hacking", BOLD, 13, axes=[700], spacing=1)
    x = g.centre(m, 3, 61)
    g.put(px, m, x + 1, 12, 6)
    g.put(px, m, x, 11, 15)
    g.save(name, px)


def bang():
    name = "minigame__mg_bang__mg_bang01"
    px = g.orig(name)
    old = g.orig(name)[86:136, 14:46]
    white, dark = pick(name, old, (255, 255, 255)), pick(name, old, (49, 0, 0))
    for y0, y1, tops, lines in ((83, 105, (84, 94), ("Hits", "Points")), (115, 137, (116, 126), ("Shells", "Left"))):
        px[y0:y1, 9:48] = px[y0:y1, 8:9]
        for y, text in zip(tops, lines):
            m = g.mask(text, BOLD, 11, axes=[500], spacing=1)
            x = g.centre(m, 6, 54)
            g.put(px, m, x + 1, y + 1, dark)
            g.put(px, m, x, y, white)
    g.save(name, px)


def back():
    """The arrow stays; もどる -> Back on the lit sprite and on the screen under it (button at 160,143)."""
    for name, ox, oy, clean in (("jukebox__jukebox_obj01@02", 0, 0, 3), ("jukebox__jukebox_bg02", 160, 143, 162)):
        src = g.orig(name)
        px = src.copy()
        pal = g.palette(name)
        area = src[oy + 2:oy + 14, ox + 17:ox + 45]
        used = set(np.unique(area).tolist()) - {0}
        for y in range(oy + 2, oy + 14):
            px[y, ox + 16:ox + 46] = src[y, clean]
        ink = min(used, key=lambda i: int(pal[i].astype(int).sum()))
        grey = g.soft("Back", BOLD, 12, axes=[700], spacing=0.4)
        allowed = used | set(np.unique(px[oy + 2:oy + 14, ox + 16:ox + 46]).tolist())
        g.blend(px, pal, grey, ox + 19, oy + 3, pal[ink], allowed)
        g.save(name, px)


def stamp():
    """済 -> DONE: the ring stays, the word slants like the old character and is nicked like a worn rubber stamp."""
    name = "poster__pos_03"
    px = g.orig(name)
    cyan = px[0, 0]
    red = [i for i in np.unique(px) if i != cyan][0]
    yy, xx = np.mgrid[:96, :96]
    px[(xx - 47.5) ** 2 + (yy - 47.5) ** 2 < 41.5 ** 2] = cyan
    grey = g.soft("DONE", "Oswald.ttf", 35, axes=[700], spacing=1.5, xscale=0.88)
    pic = np.array(Pic.fromarray(grey).rotate(-15, Pic.BICUBIC, expand=True))
    m = pic >= 128
    ys, xs = np.nonzero(m)
    m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    ink = np.zeros((96, 96), bool)
    g.put(ink, m, (96 - m.shape[1]) // 2, (96 - m.shape[0]) // 2, True)
    rng = np.random.default_rng(3)
    for _ in range(34):  # short scratches along the slant
        y, x = rng.integers(18, 78), rng.integers(8, 82)
        for k in range(rng.integers(3, 8)):
            ink[y + k // 4, x + k] = False
    px[ink] = red
    g.save(name, px)


screens()
floors()
switches()
hacking()
bang()
back()
stamp()
