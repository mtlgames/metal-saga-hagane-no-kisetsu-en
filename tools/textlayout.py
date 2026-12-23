"""textlayout.py: line breaks the build adds, and how wide a string gets on screen (docs/re/engine.md).

  layout(groups, en, arm9)    English as the build stores it: boxes without a wrap of their own get their line breaks. Dialogue
                              stays as it is: the engine wraps it and waits for a touch before unread lines scroll away. One-line
                              boxes get the narrow letters when the words don't fit in the normal ones
  width(s)                    pixels of one line, variables at their widest
Works on the text of script/*.json, before engine.text().
"""
import re
from functools import lru_cache
from itertools import combinations_with_replacement
from pathlib import Path

import engine

ROOT = Path(__file__).resolve().parents[1]

WINDOW_PX, HELP_PX, ARCADE_PX = 220, 240, 240
# widest value of each variable: a person's name, a vehicle's, an item's, 8 digits
PERSON, VEHICLE, H_ITEM, ITEM, NUMBER = 62, 84, 106, 118, 48
CODES = {"p": PERSON, "P": PERSON, "h": PERSON, "i": ITEM, "I": ITEM, "n": NUMBER, "N": NUMBER, "t": VEHICLE, "T": VEHICLE}
HASH = {"#TRG_NAME": PERSON, "#MAIN_CHAR": PERSON, "#SEL_ITEM": H_ITEM, "#TEMP": PERSON, "#TRG_NUM": NUMBER}
FORMAT = r"%(?: (?=\d))?[-0-9.]*[dsf]"
PIECE = re.compile(rf"\$.|%%|{FORMAT}|#[A-Z_]+|.", re.S)


def piece_width(p):
    if p == "%%":
        return engine.width("%")
    if p[0] == "$" and len(p) == 2:
        return 0 if p[1] in "kdcr" else CODES.get(p[1], ITEM)
    if p[0] == "#" and len(p) > 1:
        return HASH.get(p, ITEM)
    if p[0] == "%" and len(p) > 1:
        if p[-1] == "s":
            return ITEM
        size = re.match(r"%[- ]?0?(\d*)", p).group(1)
        return engine.DIGIT_PX * max(int(size or 0), 1 if size else 5)
    return engine.width(p)


def width(s):
    """Pixels of one line, variables at their widest."""
    return sum(piece_width(p) for p in PIECE.findall(s))


def wrap(en, px):
    """Line breaks between words, for a box that only draws the stored ones."""
    out = []
    for para in en.split("\n"):
        line = ""
        for word in para.split(" "):
            if line and width(line + " " + word) > px:
                out.append(line)
                line = word
            else:
                line = f"{line} {word}" if line else word
        out.append(line)
    return "\n".join(out)


@lru_cache(None)
def boxes():
    """{group: (px, lines)} of docs/boxes.tsv."""
    rows = [ln.split("\t") for ln in (ROOT / "docs/boxes.tsv").read_text("utf-8").splitlines() if ln and ln[0] != "#"]
    return {r[0]: (int(r[2]), int(r[5])) for r in rows}


# boxes that never get the narrow letters: they wrap, grow, or are filled in by battle codes
NORMAL = {"message", "script_line", "choice", "battle_log", "battle_ammo", "help", "arcade", "computer", "banner"}
SLOT_NUMBER = "１"               # what the game puts into "Weapon %s": a full-width digit


def filled(groups, s):
    return s.replace("%s", SLOT_NUMBER) if "equip_slot" in groups else s


def narrow(s):
    """The narrow letters, but not in codes and formats."""
    return "".join(engine.narrow(p) if len(p) == 1 else p for p in PIECE.findall(s))


# Labels before a value: {group: (pattern, px)}. Blanks fill each up to px, so that what follows stands in a column.
COLUMN = {"equip_slot": (r"[\w ]+: *", 56), "tank_stat": (r"\w+: *", 46), "hole": (r".* ", 72)}
ARMOUR = 10, 51                 # "Defense:       →    ": the label's bytes (the game writes its digits at fixed places), and its px
BLANKS = {1: engine.BLANK, 3: engine.SPACE, 4: engine.BLANK4, 6: engine.FIGURE}


def column(s, px):
    s = s.rstrip()
    rest = px - width(s)
    return s + engine.FIGURE * (rest // 6) + engine.SPACE * (rest % 6 // 3) + engine.BLANK * (rest % 3) if rest >= 0 else s + engine.SPACE


def armour(en):
    label, arrow, _ = re.split(" *(→) *", en)
    size, px = ARMOUR
    for fill in combinations_with_replacement(sorted(BLANKS, reverse=True), size - len(label)):
        if sum(fill) == px - width(label):
            return label + "".join(BLANKS[n] for n in fill) + engine.FIGURE * 5 + arrow + engine.FIGURE * 4
    raise ValueError(f"no {size - len(label)} blanks widen {label} to {px} px")


def layout(groups, en, arm9=False):
    for g in set(groups) & COLUMN.keys():
        if re.fullmatch(COLUMN[g][0], en):
            px = COLUMN[g][1]
            return column(narrow(en) if width(en.rstrip()) > px else en, px)
    if "armour" in groups and "→" in en:        # the marker build has its own text there
        return armour(en)
    if "design_line" in groups:     # each line has a place of its own; the Japanese indents under its opening bracket
        return en.lstrip()
    if "message" in groups and arm9:
        return wrap(en, WINDOW_PX)
    if "help" in groups:
        return wrap(en, HELP_PX)
    if "arcade" in groups:
        return wrap(en, ARCADE_PX)
    if "compare" in groups or en == "→":        # these panels are narrow throughout
        return narrow(en)
    tight = [boxes()[g][0] for g in groups if g not in NORMAL and g in boxes()]
    if tight and "\n" not in en and min(tight) < width(filled(groups, en)):
        small = narrow(en)
        return small if width(filled(groups, small)) <= min(tight) else en
    return en
