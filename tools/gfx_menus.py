"""gfx_menus.py: the menu buttons and small labels in English -> gfx/en (docs/graphics-brief.md; the pilot of the redraws).

  python -X utf8 tools/gfx_menus.py
"""
import numpy as np

import engine
import gfxdraw as g

BUTTON = ("RobotoCondensed.ttf", 13)   # letters of the pill buttons
SMALL = ("Silkscreen-Regular.ttf", 8)  # capitals five pixels high
MENUS = ("map__dungeon__sys_obj01", "map__world__sys_obj01", "minigame__mg_bang__sys_obj01")
FIELD = {12: "Yes", 14: "No", 16: "Items", 18: "Equip", 20: "Skills", 22: "Status", 24: "Record", 26: "Ride", 28: "Help"}
BATTLE = {7: "Yes", 8: "No", 9: "Attack", 10: "Get In", 11: "Get Out", 12: "Skills", 13: "Items", 14: "Defend", 15: "Shells", 16: "Run"}
COMMANDS = {38: "Sort", 39: "Swap", 52: "Status", 53: "Equip", 54: "Skills", 55: "Items", 56: "Shells", 57: "Weapons", 58: "Special"}
TABS = {6: "ABC", 8: "abc", 10: "Hira", 12: "Kata"}  # the pages of the name keyboard, in the order of kb_pages (engine.s)
AILMENTS = ("Poison", "Cold", "Burn", "Acid", "Daze", "Sleep", "Numb", "Dead")
TANK = ("Can't Move", "Smoke", "Acid", "Burn", "Cold")


CLEAR = (".##.#...........", "#...#...........", "#...#..#..##..#.", "#...#.#.#...#.##", "#...#.###.###.#.", "#...#.#...#.#.#.",
         ".##.#..##.###.#.")
MISS = ("#...#.#.###.###", "##.##.#.#...#..", "#.#.#.#.###.###", "#...#.#...#...#", "#...#.#.###.###")


def narrow(text):
    """The text engine's narrow letters (tools/engine/narrow.txt), ten pixels high, as a mask of 12 rows."""
    art = {**engine.NARROW_ART, "'": engine._art()["'"], " ": ["."] * 12}
    rows = [".".join(art[c][y] for c in text) for y in range(12)]
    return np.array([[c == "#" for c in r] for r in rows])


def lift(px, x0, x1, y0, y1, ink):
    """Take the letters off a plate whose rows are one colour each: ink becomes the row's most common other colour."""
    for y in range(y0, y1):
        row = px[y, x0:x1]
        row[row == ink] = np.bincount(row[row != ink]).argmax()


def commands():
    """The main menu's sheet: orange tabs at the left edge, page buttons in three states' shapes."""
    base = "system__cmd__cmd_obj01"
    for cell, text in COMMANDS.items():
        px = g.orig(f"{base}@{cell}")
        if cell < 50:
            lift(px, 0, 38, 4, 13, 1)
            g.write(px, text, 0, 38, 11, 1, *BUTTON, axes=[700])
        else:
            lift(px, 13, 50, 11, 22, 1)
            g.write(px, text, 10, 56, 19, 1, BUTTON[0], 11 if len(text) > 6 else 13, axes=[700])
        g.save(f"{base}@{cell}", px)


def clear_badge():
    """クリア on a finished save file, 16 x 16: yellow letters going down a dark red band, bright at the top as in the original."""
    letters, first = [[c == "#" for c in row] for row in CLEAR], 163
    for cell in (13, 20):       # normal and greyed: the same six colours, 16 further on
        px = g.orig(f"system__cmd__file_obj01@{cell}")
        px[:] = 0
        for x in range(16):
            top = 1 + x // 3                        # one row down every three columns
            px[top:top + 9, x] = first
            for y in range(7):
                if letters[y][x]:
                    px[top + 1 + y, x] = first + (9 if x == 0 else (12, 12, 12, 11, 11, 10, 10)[y])  # C's edge has no red beside it
        g.save(f"system__cmd__file_obj01@{cell}", px)
        first += 16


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
    lift(px, 14, 80, 11, 21, 1)
    g.write(px, "Swap Weapon", 16, 80, 19, 1, BUTTON[0], 11, axes=[700], align="left")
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
    for c in (3, 4):  # a slot of the name and the one to fill next: a line under one narrow letter, 8 px apart (was a 15 px box)
        px = g.orig(f"{base}@{c:02d}")
        ink = px.max()
        px[:] = 0
        px[13:15, 4:11] = ink
        g.save(f"{base}@{c:02d}", px)
    for cell, text in ((32, "Yes"),(33, "Yes"), (34, "No"), (35, "No")):
        pill(f"{base}@{cell}", text)


def ailments():
    """People's labels lie on coloured bursts, some of them yellow: white letters with a black outline, as in the original.
    Vehicles' are plain black."""
    for name, words, pitch, ink, edge in (("system__status__sts_obj02", AILMENTS, 24, 15, 1),
                                          ("system__status__sts_obj03", TANK, 40, 1, None)):
        px = g.orig(name)
        px[:] = 0
        for i, word in enumerate(words):
            m = narrow(word)
            g.label(px, m, g.centre(m, i * pitch, (i + 1) * pitch), 2, ink, edge)
        g.save(name, px)


SOLD = ("### ### #.. ##.",
        "#.. #.# #.. #.#",
        "### #.# #.. #.#",
        "..# #.# #.. #.#",
        "### ### ### ##.")


def vending():
    base = "system__vendor__obj__jihanki_obj01"
    for cell, x, y in ((4, 2, 0), (41, 21, 6)):
        px = g.orig(f"{base}@{cell:02d}")
        px[y:y + 7, x + 3:x + 15] = 0x24
        px[(y, y + 6), x + 3:x + 15] = 0x23
        # 15 px like the Japanese label: one pixel more and it stands on the lamp's rim
        ink = np.array([[c == "#" for c in row] for row in SOLD])
        px[y + 1:y + 6, x + 1:x + 16][ink] = 0x2F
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
    commands()
    clear_badge()
    battle()
    name_entry()
    ailments()
    vending()


if __name__ == "__main__":
    main()
