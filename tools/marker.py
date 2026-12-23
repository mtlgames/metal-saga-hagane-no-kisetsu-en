"""marker.py: English for the marker build (build.py --marker): each string shows its own tag and a ruler.

Tag: a letter for the container and the entry's number in base 36 (a = arm9, h/t = human/tank items, m = monsters, p = places,
i/k = item/skill help, x/y = item/skill scripts, n = skill names, r = attack areas, c = chassis skills); a scene line shows its
own number, `t00suto00:19` -> `19`. Then digits, 6 px each, up to twice the Japanese width: the last digit on screen measures
the box. Codes, line breaks and %-formats stay where they are.

  python -X utf8 tools/marker.py TAG..     which string a tag on a screenshot is
"""
import re
import sys

import engine

LETTER = {"arm9.json": "a", "h_item_name.json": "h", "t_item_name.json": "t", "mon_name.json": "m", "places.json": "p",
          "itemguid.json": "i", "techguid.json": "k", "appliname.json": "n", "attackarea.json": "r",
          "chassisskills.json": "c"}
CODE = re.compile(r"(\$[a-zA-Z$]|\[[^\]]*\]|%[-0-9.]*[a-z]|#[A-Z_]+|#v|\n)")
PANGRAM = "The quick brown fox jumps over the lazy dog and packs my box with five dozen liquor jugs. "
DIGITS = "36"


def base36(n):
    s = ""
    while n or not s:
        n, d = divmod(n, 36)
        s = "0123456789abcdefghijklmnopqrstuvwxyz"[d] + s
    return s


def tags(docs):
    """{tag: id} for everything outside the scenes."""
    out, line = {}, {"x": 0, "y": 0}
    for name, doc in docs.items():
        if name.startswith("scenes/") or name == "banner.json":
            continue
        for i, e in enumerate(doc["entries"]):
            letter = LETTER.get(name)
            if letter:
                out[letter + base36(i)] = e["id"]
            else:
                letter = "x" if name.startswith("item_") else "y"
                out[letter + base36(line[letter])] = e["id"]
                line[letter] += 1
    return out


def ruler(tag, px):
    """tag, then 1234567890.. up to px pixels."""
    n = max(0, (px - engine.width(tag + " ")) // engine.DIGIT_PX)
    return tag + " " + "".join(str((i + 1) % 10) for i in range(n))


def fill_text(jp, tag, prose=False, most=0, grow=2.0):
    """jp with its longest run of text replaced by the marker, other runs by dots."""
    parts = CODE.split(jp)
    if prose:
        out, used = [], 0
        for i, part in enumerate(parts):
            if i % 2:
                out.append("" if part == "\n" else part)
            elif part.strip("　 "):
                want = max(8, int(len(part.encode("cp932")) * 1.4))
                text = (PANGRAM * (1 + (used + want) // len(PANGRAM)))[used % len(PANGRAM):][:want]
                out.append((tag + " " if not used else " ") + text.strip())
                used += want
        return "".join(out)
    longest = max(range(0, len(parts), 2), key=lambda i: engine.width(parts[i]))
    for i in range(0, len(parts), 2):
        if parts[i]:
            px = int(engine.width(parts[i]) * grow)
            parts[i] = ruler(tag, max(px, engine.width(tag + " ") + 24)) if i == longest else ruler("." + tag[-1:], px)
    out = "".join(parts)
    return out[:most] if most else out


def fill(docs):
    import script
    import textgroups
    groups = textgroups.groups(docs)
    by_id = {v: k for k, v in tags(docs).items()}
    for name, doc in docs.items():
        for e in doc["entries"]:
            sid, jp = e["id"], e["jp"]
            if name == "banner.json" or not groups[sid]:
                continue
            if name.startswith("scenes/"):
                e["en"] = fill_text(jp, sid.split(":")[1], prose="choice" not in groups[sid], grow=1.5)
                continue
            most = 0
            if name == "arm9.json":
                at = int(sid[5:], 16)
                most = script.SAVED.get(at, 15 if 0xE9354 <= at < 0xE9394 else 0)
            grow = 1.5 if groups[sid] == ["script_line"] else 2.0           # the game's buffer for these is 128 bytes
            e["en"] = fill_text(jp, by_id[sid], most=most, grow=grow)


if __name__ == "__main__":
    import script
    table = tags(script.load())
    jp = {e["id"]: e["jp"] for d in script.load().values() for e in d["entries"]}
    for t in sys.argv[1:]:
        print(t, table.get(t), repr(jp.get(table.get(t))))
