"""gfx_menus.py: the menu buttons and small labels in English -> gfx/en (docs/graphics-brief.md; the pilot of the redraws).

  python -X utf8 tools/gfx_menus.py
"""
import numpy as np

import gfxdraw as g

BUTTON = ("RobotoCondensed.ttf", 13)   # letters of the pill buttons
SMALL = ("Silkscreen-Regular.ttf", 8)  # capitals five pixels high
MENUS = ("map__dungeon__sys_obj01", "map__world__sys_obj01", "minigame__mg_bang__sys_obj01")
FIELD = {12: "Yes", 14: "No", 16: "Items", 18: "Equip", 20: "Skills", 22: "Status", 24: "Record", 26: "Ride", 28: "Help"}
BATTLE = {7: "Yes", 8: "No", 9: "Attack", 10: "Get In", 11: "Get Out", 12: "Skills", 13: "Items", 14: "Defend", 15: "Shells", 16: "Run"}
TABS = {6: "Hira", 8: "Kata", 10: "ABC", 12: "Kanji"}  # the pages hold those letters; phase 7 opens the ABC page first
AILMENTS = ("Poison", "Cold", "Burn", "Acid", "Daze", "Sleep", "Numb", "Dead")
TANK = ("Can't Move", "Smoke", "Acid", "Burn", "Cold")


MISS = ("#...#.#.###.###", "##.##.#.#...#..", "#.#.#.#.###.###", "#...#.#...#...#", "#...#.#.###.###")


def pill(name, text):
    """One pill button: the shortest one, はい, with its two letters filled in row by row (a row is one colour), then the English."""
    px = g.orig(f"{MENUS[0]}@12")
    for y in range(11, 21):
        px[y, 20:44] = px[y, 46]
    if g.orig(name).max() & 0x10:  # the greyed copy uses the next bank
        px[px > 0] |= 0x10
    g.write(px, text, 7, 57, 20, px.max() & 0x10 | 1, *BUTTON, axes=[700])
    g.save(name, px)


def money(name, x, y):
    """The word in its 32x8 slot: white capitals in a black frame."""
    px = g.orig(name)
    px[y:y + 8, x:x + 32] = 0
    m = g.mask("MONEY", *SMALL)
    px[y:y + 7, x:x + m.shape[1] + 2] = 1
    g.put(px, m, x + 1, y + 1, 15)
    g.save(name, px)


def battle():
    base = "combat__sys__cmd__btl_obj01"
    for cell, text in BATTLE.items():
        pill(f"{base}@{cell:02d}", text)
    px = g.orig(f"{base}@57")
    for y in range(9, 23):
        px[y, 15:80] = px[y, 14] if y > 10 else px[y, 20]
    g.write(px, "Swap Weapon", 14, 78, 20, 1, *BUTTON, axes=[700], xscale=0.9)
    g.save(f"{base}@57", px)
    px = g.orig(f"{base}@46")
    px[:] = 0
    px[:7] = 1
    g.put(px, np.array([[c == "#" for c in row] for row in MISS]), 1, 1, 12)
    g.save(f"{base}@46", px)


def name_entry():
    base = "system__name__nme_obj01"
    for cell, text in TABS.items():
        for c in (cell, cell + 1):
            px = g.orig(f"{base}@{c:02d}")
            bank = px.max() & 0xF0
            px[3:12, 2:29] = bank | 3
            g.write(px, text, 2, 29, 10, bank | 7, "Tiny5.ttf", 8)
            g.save(f"{base}@{c:02d}", px)
    for c in (18, 19):  # 小, small kana
        px = g.orig(f"{base}@{c:02d}")
        bank = px.max() & 0xF0
        px[4:11, 2:13] = bank | 3
        g.write(px, "sm", 2, 13, 10, bank | 7, "Tiny5.ttf", 8)
        g.save(f"{base}@{c:02d}", px)
    for cell, text in ((32, "Yes"), (33, "Yes"), (34, "No"), (35, "No")):
        pill(f"{base}@{cell}", text)


def ailments():
    for name, words, pitch, first, edge in (("system__status__sts_obj02", AILMENTS, 24, 0, None),
                                            ("system__status__sts_obj03", TANK, 40, 0, None)):
        px = g.orig(name)
        ink = 15 if edge else int(px.max())
        px[:] = 0
        for i, word in enumerate(words):
            g.write(px, word, first + i * pitch, first + (i + 1) * pitch - 1, 11, ink, "Tiny5.ttf", 8, align="left")
        g.save(name, px)


def vending():
    base = "system__vendor__obj__jihanki_obj01"
    for cell, x, y in ((4, 2, 0), (41, 21, 6)):
        px = g.orig(f"{base}@{cell:02d}")
        tag = px[y:y + 7, x:x + 18].copy()
        px[y:y + 7, x:x + 3] = tag[:, :3]
        px[y:y + 7, x + 3:x + 19] = 0x24
        px[(y, y + 6), x + 3:x + 19] = 0x23
        px[y:y + 7, x + 19:x + 22] = tag[:, -3:]
        g.write(px, "SOLD", x + 2, x + 22, y + 5, 0x2F, "Tiny5.ttf", 8)
        g.save(f"{base}@{cell:02d}", px)
    for cell in (29, 30, 31, 32, 34):
        px = g.orig(f"{base}@{cell}")
        px[20:28, 14:34] = 0x21
        g.write(px, "WIN!", 14, 34, 26, 0x2F, "Silkscreen-Regular.ttf", 8)
        g.save(f"{base}@{cell}", px)


def main():
    for base in MENUS:
        for cell, text in FIELD.items():
            pill(f"{base}@{cell}", text)
            pill(f"{base}@{cell + 1}", text)
        money(f"{base}@31", 0, 0)
        money(f"{base}@59", 3, 4)
        money(f"{base}@70", 19, 4)
    money("system__cmd__tnk_shp@00", 164, 4)
    money("system__vendor__obj__jihanki_obj01@42", 5, 12)
    battle()
    name_entry()
    ailments()
    vending()


if __name__ == "__main__":
    main()
