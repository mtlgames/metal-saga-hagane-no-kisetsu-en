"""textlayout.py: line breaks the build adds, and how wide a string gets on screen (docs/re/engine.md).

  layout(groups, en, arm9)    English as the build stores it: boxes without a wrap of their own get their line breaks. Dialogue
                              stays as it is: the engine wraps it and waits for a touch before unread lines scroll away
  width(s)                    pixels of one line, variables at their widest
Works on the text of script/*.json, before engine.text().
"""
import re

import engine

WINDOW_PX, HELP_PX, ARCADE_PX = 222, 240, 240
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


def layout(groups, en, arm9=False):
    if "message" in groups and arm9:
        return wrap(en, WINDOW_PX)
    if "help" in groups:
        return wrap(en, HELP_PX)
    if "arcade" in groups:
        return wrap(en, ARCADE_PX)
    return en
