"""textfit.py: does the English fit its box? Pixels, lines and bytes, per string, against docs/boxes.tsv.

  python -X utf8 tools/textfit.py [ID..]     exit 1 lists every string that doesn't fit (ID: only these)
Strings are measured as the build stores them (tools/textlayout.py), variables at their widest. Formats and battle codes must be
the Japanese ones in the same order (the game fills them from a list), `$` codes the same ones in any order.
"""
import re
import sys
from pathlib import Path

import engine
import script
import textgroups
import textlayout

ROOT = Path(__file__).resolve().parents[1]
WINDOW_BYTES = 0xF80            # engine.s: LIMIT; a variable counts as 31 bytes
BATTLE_BYTES = 0xFF             # a battle message expands into 0x100 bytes on the stack (0x0207E28C); a name counts as 30
SCRIPT_BYTES = 127              # an item or skill script's line, filled in (0x020CAC70)
TOKEN = script.TOKEN
FREE = {"nl", "05", "06"}       # battle codes that take nothing from the list
# battle codes at their widest
BATTLE = {"monster": 104, "member": 62, "target": 104, "weapon": 118, "item": 118, "weapon:": 118, "shots:": 12, "count:": 12,
          "skill:": 112, "num": 36}


# Lines whose $i is a slip in the original, so the English writes the words out: the script loads no item (the names stand in brackets
# after it, and the box shows pages of garbage), or it loads the sum of money as an item number ("got Big Rafflesia Leaf G").
NO_ITEM = {"d07umin03:2", "t04sabu01:34"}
# strings whose %s is no item name: what the game puts there
FILLED = {"arm9:0ED394": ""}    # the text already in the line
boxes = textlayout.boxes


def size(text):
    return len(script.encode(engine.text(text)))


def formats(text):
    return re.findall(textlayout.FORMAT, text.replace("%%", ""))


def codes(text):
    """The `$` codes that show a value: any order, any number of times. `$k` and `$d` are free."""
    return set(re.findall(r"\$[A-Za-z]", text)) - {"$k", "$d"}


def battle_codes(text):
    return [c for c in TOKEN.findall(text) if c not in FREE]


def battle_width(code):
    name = re.sub(r":[0-9A-F]{2}$", ":", code)
    return 0 if name in FREE else BATTLE[name]


def battle_lines(en, px):
    """Lines the battle log makes of one message: it breaks between words."""
    used = 0
    for line in re.split(r"\[nl\]|\n", en):
        x, used = 0, used + 1
        parts = TOKEN.split(line)
        words = "".join(p if i % 2 == 0 else chr(0xE000 + battle_width(p)) for i, p in enumerate(parts))
        wide = lambda w: sum(ord(c) - 0xE000 if "\ue000" <= c < "\uf000" else engine.width(c) for c in w)  # noqa: E731
        for word in words.split(" "):
            if x and x + engine.SPACE_PX + wide(word) > px:
                x, used = 0, used + 1
            x += wide(word) + (engine.SPACE_PX if x else 0)
    return used


def battle_problems(group, jp, en, px, most):
    out = []
    if battle_codes(jp) != battle_codes(en):
        out.append(f"codes {battle_codes(en)}, the game fills {battle_codes(jp)} in this order")
        return out
    if (n := battle_lines(en, px)) > max(most, battle_lines(jp, px)):
        out.append(f"{group}: {n} lines, room for {most}")
    n = size(TOKEN.sub("", en)) + 30 * len(battle_codes(en))
    if n > BATTLE_BYTES:
        out.append(f"{group}: up to {n} bytes, the game's buffer holds {BATTLE_BYTES}")
    return out


def problems(sid, groups, jp, en, box):
    """What is wrong with one string, as text."""
    out, arm9 = [], sid.startswith("arm9:")
    if not groups:
        return ["this string stays as it is (textgroups.py)"]
    if groups == ["banner"]:
        lines = en.split("\n")
        return [] if len(lines) <= 3 and len(en) <= 127 else ["the DS menu shows 3 lines, 127 characters"]
    if arm9 and formats(jp) != formats(en):
        out.append(f"formats {formats(en)}, the game fills {formats(jp)}")
    if "$" in re.sub(r"\$[A-Za-z]", "", en):
        out.append("a dollar sign can't be shown: `$` starts a code")
    want = codes(jp) - ({"$i"} if sid in NO_ITEM else set())
    if want != codes(en):
        out.append(f"codes {sorted(codes(en))}, the Japanese has {sorted(want)}")
    if unknown := set(re.findall(r"#[A-Z_]+", en)) - textlayout.HASH.keys():
        out.append(f"unknown codes {sorted(unknown)}")
    laid = textlayout.filled(groups, textlayout.layout(groups, en, arm9))
    if sid in FILLED:
        laid = laid.replace("%s", FILLED[sid])
    for group in groups:
        px, most = box[group]
        if group in ("battle_log", "battle_ammo") and TOKEN.search(jp + en) or group == "battle_log":
            out += battle_problems(group, jp, en, px, most)
            continue
        lines = [re.sub(r"\$[kd]", "", ln) for ln in laid.split("\n")]
        n = max(p.strip("\n").count("\n") + 1 for p in re.split(r"\$k|\$d", laid))
        if group == "message" and not arm9:         # the engine wraps and stops: only a word can be too wide
            lines, n = re.split(r"[ \n]|\$k|\$d", laid), 1
            most_bytes = size(laid) + 29 * len(re.findall(r"\$[^kd$]", laid))
            if most_bytes > WINDOW_BYTES:
                out.append(f"message: {most_bytes} bytes, the window takes {WINDOW_BYTES}")
        if group == "script_line":
            filled = size(re.sub(r"#[A-Z_]+", "", en)) + 30 * len(re.findall(r"#[A-Z_]+", en))
            if filled > SCRIPT_BYTES:
                out.append(f"script_line: {filled} bytes when filled in, the game's buffer holds {SCRIPT_BYTES}")
        hidden = group == "choice" and n == jp.strip("\n").count("\n") + 1  # more than fit: the scene shows some of them
        if n > most and not hidden:
            out.append(f"{group}: {n} lines, room for {most}")
        wide = max(lines, key=textlayout.width)
        if textlayout.width(wide) > px:
            out.append(f"{group}: {textlayout.width(wide)} px, room for {px}: {wide!r}")
    if arm9:
        at = int(sid[5:], 16)
        room = script.SAVED.get(at, 15 if at in script.tf.FIXED else None)
        if room and size(laid) > room:
            out.append(f"{size(laid)} bytes, the game copies {room}")
    return out


def main():
    docs, box, only = script.load(), boxes(), set(sys.argv[1:])
    where = textgroups.groups(docs)
    unknown = sorted({g for gs in where.values() for g in gs} - box.keys() - {"banner"})
    if unknown:
        sys.exit(f"groups without a row in docs/boxes.tsv: {unknown}")
    if missing := only - where.keys():
        sys.exit(f"no such ids: {sorted(missing)}")
    done = bad = 0
    for doc in docs.values():
        for e in doc["entries"]:
            if not e["en"] or only and e["id"] not in only:
                continue
            done += 1
            got = problems(e["id"], where[e["id"]], e["jp"], e["en"], box)
            bad += bool(got)
            for p in got:
                print(f"{e['id']}: {p}")
    print(f"{done} English strings, {bad} don't fit")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
