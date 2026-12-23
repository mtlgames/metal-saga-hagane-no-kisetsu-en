"""gfx_logo.py: the title logo, title buttons, minigame logos and the truck side in English. Run without arguments."""
from collections import deque

import numpy as np
from PIL import Image as Pic

import gfxdraw as g

SERIF, SANS, BANG, KNEW = "NotoSerif.ttf", "RobotoCondensed.ttf", "Bangers-Regular.ttf", "Knewave-Regular.ttf"


def rgb_of(name):
    return g.palette(name)[g.orig(name)].astype(float)


def commit(name, rgb, changed, sprite=False):
    """Changed pixels go to the nearest colour the original picture uses; the rest keep their index."""
    px, pal = g.orig(name), g.palette(name)
    allowed = set(int(v) for v in np.unique(px))
    if sprite:
        allowed.discard(0)
    new = g.nearest(np.clip(rgb, 0, 255), pal, allowed)
    px[changed] = new[changed]
    g.save(name, px)


def paint(rgb, alpha, x, y, colour):
    """Blend a colour (or an array of colours) over rgb with alpha 0-1."""
    h, w = alpha.shape
    a = alpha[..., None]
    rgb[y:y + h, x:x + w] = rgb[y:y + h, x:x + w] * (1 - a) + np.asarray(colour) * a


def alpha_of(text, font, size, axes=None, spacing=0, xscale=1.0, gain=1.3):
    return np.clip(g.soft(text, font, size, axes, spacing, xscale) / 255.0 * gain, 0, 1)


def fit_alpha(text, font, size, room, axes=None, spacing=0, gain=1.3):
    xs = 1.0
    while True:
        a = alpha_of(text, font, size, axes, spacing, xs, gain)
        if a.shape[1] <= room:
            return a
        xs -= 0.02


# ---------------------------------------------------------------- the big logo

def bolt(rgb, cx, cy, r, angle):
    """A hexagon nut's letter replaced by a slotted bolt head, coloured from the nut's own face."""
    yy, xx = np.mgrid[0:rgb.shape[0], 0:rgb.shape[1]]
    d = np.hypot(xx - cx, yy - cy)
    lum = rgb.sum(-1)
    disc = d <= r + 1.0
    face_pool = rgb[disc & (lum <= np.percentile(lum[disc], 55))]
    face = np.median(face_pool, axis=0)
    letter = disc & (lum > face.sum() * 1.18 + 12)
    grown = g.grow(letter)[1:-1, 1:-1] & (d <= r + 1.8)
    rgb[grown | (d <= r)] = face
    s = 8
    x0, y0 = int(cx - r - 2), int(cy - r - 2)
    n = int(2 * r + 5)
    fy, fx = np.mgrid[0:n * s, 0:n * s]
    fx = (fx + 0.5) / s - 0.5 + x0 - cx
    fy = (fy + 0.5) / s - 0.5 + y0 - cy
    rad = np.hypot(fx, fy)
    lit = -(fx + fy) / (np.maximum(rad, 0.01) * 1.414)  # 1 towards the upper left
    big = np.zeros((n * s, n * s, 3))
    big[:] = face
    rim = r * 0.92
    ring = (rad <= rim) & (rad > rim - 1.2)
    big[ring] = face * (1.0 + 0.45 * lit[ring][:, None])
    head = rad <= rim - 1.2
    big[head] = face * (1.14 + 0.16 * np.clip(-(fx + fy)[head] / r, -1, 1))[:, None]
    big[(rad <= rim + 0.7) & (rad > rim)] = face * 0.55
    across = -fx * np.sin(angle) + fy * np.cos(angle)
    inside = rad <= rim - 0.6
    big[inside & (np.abs(across - 0.9) < 0.6)] = np.minimum(face * 1.6, 255)
    big[inside & (np.abs(across) < 0.75)] = face * 0.3
    small = big.reshape(n, s, n, s, 3).mean((1, 3))
    cover = (np.hypot(*np.mgrid[y0 - cy:y0 - cy + n, x0 - cx:x0 - cx + n]) <= rim + 1.0)
    rgb[y0:y0 + n, x0:x0 + n][cover] = small[cover]


def plate(rgb, y0, y1, left, right, split_l, split_r, wide_l, wide_r):
    """Widen the name plate at each end and clear its lettering."""
    old = rgb.copy()
    bg = old[y1 + 2, (left + right) // 2]
    new_l, new_r = split_l - wide_l, split_r + wide_r
    for y in range(y0, y1 + 1):
        for x in range(left, split_l):  # left end cap and screw
            if np.abs(old[y, x] - bg).sum() > 6:
                rgb[y, x - wide_l] = old[y, x]
        for x in range(split_r, right + 1):
            if np.abs(old[y, x] - bg).sum() > 6:
                rgb[y, x + wide_r] = old[y, x]
    rng = np.random.default_rng(7)
    for y in range(y0, y1 + 1):
        if np.abs(old[y, split_l] - bg).sum() <= 6:
            continue
        a, b = old[y, split_l:split_l + 7], old[y, split_r - 3:split_r]
        ma, mb = a.mean(0), b.mean(0)
        rough = a - ma
        for x in range(new_l, new_r):
            t = (x - new_l) / (new_r - new_l - 1)
            rgb[y, x] = ma * (1 - t) + mb * t + rough[rng.integers(len(rough))] * 0.6


def gold(rgb, text, cx, cy, size, room, dim):
    a = fit_alpha(text, SERIF, size, room, [78, 800], gain=1.75)
    h, w = a.shape
    x, y = int(round(cx - w / 2)), int(round(cy - h / 2))
    tx = np.linspace(0, 1, w)[None, :, None]
    ty = np.linspace(0, 1, h)[:, None, None]
    colour = np.array([255, 216, 70]) * (1 - tx) + np.array([255, 246, 205]) * tx
    colour = colour * (1.14 - 0.2 * ty)
    colour = np.minimum(colour, 255) * dim
    edge = np.clip(g.grow(a > 0.35).astype(float), 0, 1)
    paint(rgb, edge * 0.45, x - 1, y - 1, np.array([22, 34, 36]) * dim)
    paint(rgb, a * 0.9, x + 1, y + 1, np.array([14, 22, 24]) * dim)
    paint(rgb, a, x, y, colour)


def logo(name, nuts, ny, r, plate_args, text_args):
    before = rgb_of(name)
    rgb = before.copy()
    for cx, angle in zip(nuts, (0.75, -0.35, 1.3, 0.2, -0.8, 0.55)):
        bolt(rgb, cx, ny, r, angle)
    plate(rgb, *plate_args)
    gold(rgb, "Season of Steel", *text_args)
    commit(name, rgb, np.abs(rgb - before).sum(-1) > 0.5)


def logos():
    logo("system__title__title_u", (78.0, 100.0, 122.0, 144.0, 166.0, 188.0), 80.2, 6.2,
         (152, 175, 76, 191, 93, 176, 5, 1), (132.0, 164.0, 15, 88, 1.0))
    for name in ["system__bs__bst_106@00"] + [f"system__bs__bst_272@0{i}" for i in range(4)]:
        logo(name, (90.0, 106.7, 123.3, 140.0, 156.6, 173.2), 77.4, 4.7,
             (130, 149, 89, 175, 101, 163, 8, 8), (132.0, 140.0, 12, 77, 0.92))


# ---------------------------------------------------------------- title buttons

def buttons():
    for n, text in enumerate(["Start Adventure", "Delete File", "Start Adventure", "Delete File"]):
        name = f"system__title__title_d_obj@0{n}"
        before = rgb_of(name)
        rgb = before.copy()
        lit = n >= 2
        # the face is one colour per row: take it from left of the lettering
        for y in range(13, 34):
            rgb[y, 8:118] = before[y, 8]
        a = fit_alpha(text, SANS, 16, 104, [700], gain=1.35)
        x = (128 - a.shape[1]) // 2 - 1
        top = 16
        ring = g.grow(a > 0.4).astype(float)
        if lit:
            paint(rgb, ring * 0.9, x - 1, top - 1, [190, 205, 135])
            paint(rgb, a, x, top, [255, 255, 205])
        else:
            paint(rgb, ring, x - 1, top - 1, [8, 8, 12])
            paint(rgb, a, x, top, [250, 250, 250])
        commit(name, rgb, np.abs(rgb - before).sum(-1) > 0.5, sprite=True)


# ---------------------------------------------------------------- Tank Bang Bang

def tank():
    name = "minigame__mg_bang__mg_bang04@52"
    px, pal = g.orig(name), g.palette(name)
    used = [int(v) for v in np.unique(px) if v]
    near = lambda c: min(used, key=lambda i: ((pal[i].astype(int) - c) ** 2).sum())
    brown, orange, rim, dark = near((57, 40, 12)), near((255, 165, 33)), near((222, 123, 41)), near((24, 16, 0))
    # the tank's orange rim is the one connected orange shape that holds the lettering
    col = pal[px].astype(int)
    orangey = (px != 0) & (col[..., 0] > 140) & (col[..., 2] < 90)
    seen = np.zeros(px.shape, bool)
    parts = []
    for sy, sx in zip(*np.nonzero(orangey)):
        if seen[sy, sx]:
            continue
        seen[sy, sx] = True
        queue, part = deque([(sy, sx)]), []
        while queue:
            y, x = queue.popleft()
            part.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    v, u = y + dy, x + dx
                    if 0 <= v < px.shape[0] and 0 <= u < px.shape[1] and orangey[v, u] and not seen[v, u]:
                        seen[v, u] = True
                        queue.append((v, u))
        parts.append(part)
    wall = np.zeros(px.shape, bool)
    for y, x in max(parts, key=len):
        wall[y, x] = True
    outside = np.zeros(px.shape, bool)
    queue = deque([(0, 0)])
    outside[0, 0] = True
    while queue:
        y, x = queue.popleft()
        for v, u in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= v < px.shape[0] and 0 <= u < px.shape[1] and not wall[v, u] and not outside[v, u]:
                outside[v, u] = True
                queue.append((v, u))
    interior = ~outside & ~wall
    # keep the rim's own shading: only pixels two away from it, and anything lettering-coloured, turn brown
    by_rim = g.grow(wall)[1:-1, 1:-1]
    px[interior & (~by_rim | (orangey & ~wall))] = brown

    def word(text, size, cx, cy, room, rise):
        xs = 1.0
        while True:
            m = g.mask(text, BANG, size, spacing=1, xscale=xs, level=120)
            if m.shape[1] <= room:
                break
            xs -= 0.02
        h, w = m.shape
        out = np.zeros((h + int(abs(rise)) + 1, w), bool)
        for x in range(w):
            off = int(round(rise * (1 - x / max(w - 1, 1))))
            out[off:off + h, x] = m[:, x]
        x, y = cx - w // 2, cy - out.shape[0] // 2
        g.put(px, g.grow(out), x - 1, y - 1, dark)
        g.put(px, out, x, y, orange)
        low = np.zeros_like(out)
        low[out.shape[0] * 2 // 3:] = out[out.shape[0] * 2 // 3:]
        g.put(px, low, x, y, rim if rim != orange else orange)

    word("TANK", 20, 51, 42, 50, 0)
    word("BANG BANG", 20, 58, 64, 70, 4)
    g.save(name, px)


# ---------------------------------------------------------------- slot machine

STAR = [
    ".....#.....",
    "....###....",
    "....###....",
    "###########",
    ".#########.",
    "..#######..",
    "..###.###..",
    ".##.....##.",
]


def slant(m, rise):
    h, w = m.shape
    out = np.zeros((h + rise, w), bool)
    for x in range(w):
        off = int(round(rise * (1 - x / max(w - 1, 1))))
        out[off:off + h, x] = m[:, x]
    return out


CHUNKY = {  # 9 rows, two-pixel strokes: a font's thin parts close up under the two outlines
    "H": ["##..##", "##..##", "##..##", "######", "######", "##..##", "##..##", "##..##", "##..##"],
    "u": [".....", ".....", ".....", "##.##", "##.##", "##.##", "##.##", "#####", ".####"],
    "n": [".....", ".....", ".....", "####.", "#####", "##.##", "##.##", "##.##", "##.##"],
    "t": [".##.", ".##.", "####", "####", ".##.", ".##.", ".##.", ".###", "..##"],
    "e": [".....", ".....", ".....", ".###.", "##.##", "#####", "##...", "#####", ".###."],
    "r": ["....", "....", "....", "##.#", "####", "##..", "##..", "##..", "##.."],
    "S": [".####", "#####", "##...", "####.", ".####", "...##", "...##", "#####", "####."],
    "l": ["##", "##", "##", "##", "##", "##", "##", "##", "##"],
    "o": [".....", ".....", ".....", ".###.", "#####", "##.##", "##.##", "#####", ".###."],
    "s": [".....", ".....", ".....", ".####", "##...", "####.", "..###", "...##", "####."],
}


def chunky(text):
    glyphs = [np.array([[c == "#" for c in row] for row in CHUNKY[ch]]) for ch in text]
    gap = np.zeros((9, 1), bool)
    return np.hstack([p for gl in glyphs for p in (gl, gap)][:-1])


def slot_logo(rgb, x0, y0):
    """'Hunter', the star and 'Slots' on a rising slant, in a 37x27 box at x0, y0."""
    ink = np.zeros((30, 40), bool)
    kind = np.zeros((30, 40), int)

    def place(m, x, y, k):
        h, w = m.shape
        kind[y:y + h, x:x + w][m] = k
        ink[y:y + h, x:x + w] |= m

    hunter = slant(chunky("Hunter"), 3)
    slots = slant(chunky("Slots"), 2)
    star = np.array([[c == "#" for c in row] for row in STAR])
    place(hunter, 1, 1, 1)
    sx = 39 - slots.shape[1]
    place(slots, sx, 23 - slots.shape[0], 1)
    place(star, max(sx - star.shape[1] - 1, 0), 14, 2)
    ring = g.grow(ink)
    halo = g.grow(ring, corners=False)
    h, w = halo.shape  # two more than ink on every side
    pad = np.pad(rgb, ((4, 4), (4, 4), (0, 0)), mode="edge")
    view = pad[y0 + 2:y0 + 2 + h, x0 + 2:x0 + 2 + w]
    view[halo] = (232, 232, 240)
    view[np.pad(ring, 1)] = (56, 8, 0)
    for y, x in zip(*np.nonzero(ink)):
        if kind[y, x] == 2:
            c = (255, 250, 0)
        else:
            t = np.clip((y - 3) / 7 if y < 13 else (y - 13) / 7, 0, 1)
            c = np.array((255, 90, 8)) * (1 - t) + np.array((255, 230, 0)) * t
        view[y + 2, x + 2] = c
    rgb[:] = pad[4:-4, 4:-4]


def ellipse(rgb, cx, cy, rx, ry):
    yy, xx = np.mgrid[0:rgb.shape[0], 0:rgb.shape[1]]
    return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1


def inpaint(rgb, mask):
    """Fill the masked pixels from their surroundings, along rows more than across them (the faces shade downwards)."""
    ys, xs = np.nonzero(mask)
    for y in set(ys.tolist()):
        row = mask[y]
        good = np.nonzero(~row)[0]
        bad = np.nonzero(row)[0]
        for c in range(3):
            rgb[y, bad, c] = np.interp(bad, good, rgb[y, good, c])


def oval_text(rgb, cx, cy, colour, shadow):
    a = alpha_of("Quit", SANS, 13, [700], spacing=1, gain=1.4)
    x, y = cx - a.shape[1] // 2, cy - 5
    paint(rgb, a * 0.8, x + 1, y + 1, shadow)
    paint(rgb, a, x, y, colour)


def slots():
    name = "minigame__mg_slot__mg_slot01"
    before = rgb_of(name)
    rgb = before.copy()
    for y in range(0, 24):
        t = np.linspace(0, 1, 37)[:, None]
        rgb[y, 6:43] = before[y, 5] * (1 - t) + before[y, 43] * t
    slot_logo(rgb, 3, 0)
    commit(name, rgb, np.abs(rgb - before).sum(-1) > 0.5)

    name = "minigame__mg_slot__mg_slot02"
    before = rgb_of(name)
    rgb = before.copy()
    rgb[7, 16:54] = before[7, 20]
    rgb[8:36, 16:54] = before[37, 16:54][None]
    slot_logo(rgb, 13, 7)
    inpaint(rgb, ellipse(rgb, 228, 177.5, 18, 8.3) & (before.sum(-1) > 90))
    oval_text(rgb, 228, 178, (245, 245, 245), (90, 90, 90))
    commit(name, rgb, np.abs(rgb - before).sum(-1) > 0.5)

    name = "minigame__mg_slot__mg_slot04@07"
    before = rgb_of(name)
    rgb = before.copy()
    # the white strokes and their soft edges are the only green-rich pixels on the orange face
    letters = ellipse(rgb, 31.5, 7.5, 17, 6) & (before[..., 1] > 105)
    inpaint(rgb, g.grow(letters, corners=False)[1:-1, 1:-1] & ellipse(rgb, 31.5, 7.5, 17, 6))
    oval_text(rgb, 32, 8, (255, 250, 225), (150, 30, 0))
    commit(name, rgb, np.abs(rgb - before).sum(-1) > 0.5, sprite=True)


# ---------------------------------------------------------------- the truck side

BRUSH = {  # 7 rows, strokes two pixels wide, ends trailing like a brush
    "A": ["..##..", ".####.", "##..##", "##..##", "######", "##..##", "#....#"],
    "M": ["#.....#", "##...##", "###.###", "#######", "##.#.##", "##...##", "#.....#"],
    "a": [".....", ".....", ".###.", "...##", ".####", "##.##", ".####"],
    "n": [".....", ".....", "####.", "##.##", "##.##", "##.##", "#...#"],
    "'": [".#", "##", "#.", "..", "..", "..", ".."],
    "s": ["....", "....", ".###", "##..", ".##.", "..##", "###."],
    "W": ["#......#", "##....##", "##.##.##", "##.##.##", "########", ".##..##.", ".#....#."],
    "y": [".....", ".....", "##.##", "##.##", ".####", "...##", ".###."],
    " ": ["..", "..", "..", "..", "..", "..", ".."],
}


def brush(text):
    glyphs = [np.array([[c == "#" for c in row] for row in BRUSH[ch]]) for ch in text]
    gap = np.zeros((7, 1), bool)
    return np.hstack([p for gl in glyphs for p in (gl, gap)][:-1])


def truck(name):
    px, pal = g.orig(name), g.palette(name)
    used = [int(v) for v in np.unique(px) if v]
    near = lambda c: min(used, key=lambda i: ((pal[i].astype(int) - c) ** 2).sum())
    mid, light = near((165, 165, 132)), near((206, 206, 181))
    top_dot = np.interp(range(64), [8, 15, 16, 31, 32, 39, 40, 47, 48, 55], [18, 18, 19, 19, 20, 20, 21, 21, 22, 23])
    low_dot = np.interp(range(64), [8, 13, 19, 25, 31, 37, 43, 49, 55], [34, 34, 35, 36, 37, 38, 39, 40, 41])
    border = {int(v) for v in used if max(pal[v]) > 220 and int(pal[v][0]) - int(pal[v][2]) > 150 or
              tuple(pal[v] > 200) in ((True, False, False), (False, False, True))}
    for x in range(9, 55):
        t, b = int(round(top_dot[x])) + 1, int(round(low_dot[x])) - 1
        for y in range(t, b + 1):
            if int(px[y, x]) not in border:
                px[y, x] = mid if y in (t, b) else light
    # ink colour by row, black at the top fading as the original's does
    orig, ramp = g.orig(name), []
    for row in range(7):
        y = 22 + row * 2
        ys = orig[y:y + 3, 10:54].ravel()
        dark = [int(v) for v in ys if int(pal[v].astype(int).sum()) < 260 and v]
        ramp.append(max(set(dark), key=dark.count))
    ramp[0] = ramp[1] = near((0, 0, 0))

    def line(text, x, y, rise):
        m = brush(text)
        for u in range(m.shape[1]):
            off = int(round((x + u - 10) * rise))
            for row in range(7):
                if m[row, u]:
                    px[y + off + row, x + u] = ramp[row]

    line("A Man's", 10, 20, 0.10)
    line("Way", 33, 28, 0.13)
    g.save(name, px)


if __name__ == "__main__":
    logos()
    buttons()
    tank()
    slots()
    truck("combat__mon__m080@00")
    truck("combat__mon__m081@00")
