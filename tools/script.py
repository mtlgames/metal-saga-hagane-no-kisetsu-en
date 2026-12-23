"""script.py: the game's text <-> script/*.json, and the containers rebuilt from it (docs/re/text.md).

  python -X utf8 tools/script.py dump      write script/ from the dump; English and other added fields already there stay
  python -X utf8 tools/script.py --check   phase 4: script/ is current, rebuilds the ROM byte for byte, misses no text
Entries: id, jp, en ("" = not translated). A file's "path" is the container it goes back to. Ids:
  t00suto00:19 scene string number     h_item_name:5 table index       itemguid:12 record
  item/102_0:3 line of an item script  arm9:0D4850 address in ARM9     banner:0 title
Empty strings are left out. In battle messages `[target]`, `[nl]`.. are the codes in CODES; an argument is hex.
"""
import json
import re
import struct
import sys
from pathlib import Path

from ndspy import _common

import check_rom
import engine
import textfiles as tf
from ndsimage import Image

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
CODES = {1: "monster", 2: "member", 3: "target", 4: "weapon", 5: "05", 6: "06", 7: "item", 8: "weapon:", 9: "shots:",
         10: "nl", 11: "count:", 12: "skill:"}
BYTES = {name: code for code, name in CODES.items()}
TOKEN = re.compile(r"\[([^\]]*)\]")
TITLES, TITLE_SIZE = range(0x240, 0x840, 0x100), 0x100
# ARM9 strings that the game copies into a field of fixed size: {address: most bytes}
SAVED = {
    # a new game copies people's names, then vehicles', into the save data
    **dict.fromkeys((0xD4880, 0xD4838, 0xD488C, 0xD4840, 0xD4898, 0xD4848), 10),
    **dict.fromkeys((0xD48A4, 0xD4850, 0xD4874, 0xD48DC, 0xD4860, 0xD48EC, 0xD4868, 0xD48CC, 0xD4858, 0xD48B0,
                     0xD48BC, 0xD9130, 0xEA75C, 0xEA77C, 0xEA7BC, 0xEA7CC, 0xEA61C, 0xEA7AC, 0xEA78C, 0xEA7DC), 15),
    **dict.fromkeys((0x108364, 0x108374, 0x108380, 0x108388, 0x108390), 15),             # guests in battle (0x020BB32C)
    **dict.fromkeys((0x1026D0, 0x1026F0, 0x102704, 0x102718, 0x102728), 31),    # computer prompts (work area +0x44)
    **dict.fromkeys((0xE9B20, 0xE9B28, 0xE9B30), 31),                           # weapon slots (0x0216F854, 0x24 each)
    # song titles (jukebox list, 0x24-byte slots)
    **dict.fromkeys((0xEA230, 0xEA38C, 0xEA398, 0xEA434, 0xEA500, 0xEA56C, 0xEA5CC, 0xEA69C, 0xEA8FC, 0xEADF8, 0xEAE10,
                     0xEAE28, 0xEAE40), 35),
    0xED190: 127, 0xED274: 11, 0xED32C: 15, 0x100810: 31, 0x100808: 4, 0x109C0C: 31}
# Titles that are English in the original, so script/ doesn't have them: stored again for the engine's narrow space
JUKEBOX = {0xEA278: "Get It!", 0xEADCC: "The Season of Steel", 0x1086F4: "No Track"}


# ---- one string ----

def encode(text):
    """cp932, with the engine's narrow space as byte 0xA0 (which Python's cp932 doesn't know)."""
    return b"\xa0".join(part.encode("cp932") for part in text.split(engine.SPACE))


def decode_battle(raw):
    out = []
    for code, b in tf.battle(raw + b"\0")[0]:
        if not code:
            out.append(b.decode("cp932"))
        elif b == b"\xff\x01":
            out.append("[num]")
        elif b[0] in CODES:
            out.append(f"[{CODES[b[0]]}{b[1:].hex().upper()}]")
        else:
            raise ValueError(f"battle code {b.hex()}")
    return "".join(out)


def encode_battle(text):
    """Without the message's last NUL; every text run has its own."""
    out = b""
    for i, part in enumerate(TOKEN.split(text)):
        if i % 2 == 0:
            out += encode(part) + b"\0" if part else b""
        elif part == "num":
            out += b"\xff\x01"
        else:
            m = re.fullmatch(r"(\w+:)([0-9A-F]{2})", part)
            name, arg = m.groups() if m else (part, "")
            if name not in BYTES or name.endswith(":") and not m:
                raise ValueError(f"unknown code [{part}] in {text!r}")
            out += bytes([BYTES[name]]) + bytes.fromhex(arg)
    return out


# ---- one container: read(data) -> {key: text}, write(data, {key: text}) -> data ----

def texts(got):
    """{key: text} of (key, raw) pairs, without the empty ones."""
    return {str(k): raw.decode("cp932") for k, raw in got if raw}


def pool(data, offsets, new):
    """(string pool, new offsets) for the strings at `offsets`, kept in the order the dump stores them; strings
    sharing an offset go on sharing it. new: {index: bytes} for the ones that aren't empty."""
    first = {}
    for i, at in enumerate(offsets):
        if at:
            first.setdefault(at, i)
    out, moved, base = bytearray(), {0: 0}, min(first, default=0)
    for at in sorted(first):
        moved[at] = base + len(out)
        out += new.get(first[at], b"") + b"\0"
    return bytes(out), [moved[at] for at in offsets]


def numbered(got):
    """(index, raw) of the strings that exist; of those sharing an offset, the first."""
    seen = {0}
    return [(i, raw) for i, (at, raw) in enumerate(got) if not (at in seen or seen.add(at))]


def by_index(new, step=0):
    return {int(k) - step: encode(v) for k, v in new.items()}


def read_scene(data):
    return texts((i + 1, raw) for i, raw in numbered(tf.scene(data)))


def write_scene(data, new):
    offsets = [at for at, _ in tf.scene(data)]
    if not offsets:
        return data
    out, moved = pool(data, offsets, by_index(new, 1))
    head = bytearray(data[:min(at for at in offsets if at)])
    struct.pack_into(f"<{len(moved)}I", head, struct.unpack_from("<I", data, 0x18)[0], *moved)
    return bytes(head) + out


def read_table(data):
    return texts(numbered(tf.table(data)))


def write_table(data, new):
    out, moved = pool(data, [at for at, _ in tf.table(data)], by_index(new))
    if max(moved) > 0xFFFF:
        raise ValueError("name table over 64 KB")
    return struct.pack(f"<{len(moved)}H", *moved) + out


def record_io(size):
    def write(data, new):
        out = bytearray(len(data))
        for i, raw in by_index(new).items():
            if len(raw) >= size:
                raise ValueError(f"record {i}: {len(raw)} bytes, room for {size - 1}")
            out[i * size:i * size + len(raw)] = raw
        return bytes(out)
    return lambda data: texts(enumerate(raw for _, raw in tf.records(data, size))), write


def read_places(data):
    return texts(numbered(tf.places(data)))


def write_places(data, new):
    """The names sit before more data (zones), so names that grow past their space move to the file's end."""
    offsets = [at for at, _ in tf.places(data)]
    first = struct.unpack_from("<I", data, 8)[0]
    size = len(pool(data, offsets, dict(numbered(tf.places(data))))[0])
    raw, moved = pool(data, offsets, by_index(new))
    out, base = bytearray(data), min(offsets)
    out[base:base + size] = bytes(size)
    if len(raw) > size:
        out += b"\0" * (-len(out) % 4)
        moved, base = [at + len(out) - base for at in moved], len(out)
    out[base:base + len(raw)] = raw
    for i, at in enumerate(moved):
        struct.pack_into("<I", out, first + 16 * i + 4, at)
    return bytes(out)


def read_lines(data):
    """The lines the game shows: `$` lines are commands, `\\` lines comments."""
    return texts((n, raw) for n, raw in enumerate(data.split(b"\r\n"))
                 if raw[:1] not in (b"$", b"\\") and tf.JP.search(raw))


def write_lines(data, new):
    out = data.split(b"\r\n")
    for n, raw in by_index(new).items():
        if not raw or b"\n" in raw or raw[:1] in (b"$", b"\\"):
            raise ValueError(f"line {n}: a text line can't be empty, hold a break or start with $ or \\")
        out[n] = raw
    return b"\r\n".join(out)


def read_banner(data):
    return {str(i): data[at:at + TITLE_SIZE].decode("utf-16-le").rstrip("\0") for i, at in enumerate(TITLES)}


def write_banner(data, new):
    out = bytearray(data)
    for i, text in new.items():
        raw = text.encode("utf-16-le")
        if len(raw) > TITLE_SIZE - 2:
            raise ValueError(f"banner title {i} is too long")
        out[TITLES[int(i)]:TITLES[int(i)] + TITLE_SIZE] = raw.ljust(TITLE_SIZE, b"\0")
    struct.pack_into("<H", out, 2, _common.crc16(bytes(out[0x20:0x840])))
    return bytes(out)


def read_arm9(data):
    return {f"{p.at:06X}": decode_battle(p.raw) if p.kind == "battle" else p.raw.decode("cp932")
            for p in tf.arm9(data) if p.kind in ("text", "battle")}


def write_arm9(data, new):
    """In place only: moving a string that outgrows its space is the engine work of phase 5."""
    out, over = bytearray(data), []
    for p in tf.arm9(data):
        if p.kind not in ("text", "battle"):
            continue
        text = new[f"{p.at:06X}"]
        raw = encode_battle(text) if TOKEN.search(text) else encode(text)
        # A plain string with two NULs may be read as a battle message, which needs both
        room = p.end - p.at - min(2 if p.kind == "text" else 1, p.end - p.at - len(p.raw))
        if len(raw) > room:
            over.append(f"arm9:{p.at:06X} is {len(raw)} bytes, room for {room}")
        else:
            out[p.at:p.end] = raw.ljust(p.end - p.at, b"\0")
    if over:
        raise ValueError(f"{len(over)} ARM9 strings too long: " + "; ".join(over[:5]))
    return bytes(out)


def english_arm9(img, en):
    """The ARM9 with the English engine, and the strings of en {address: text} in the new RAM block, any length but
    SAVED's. Sets img.moved: {string id: RAM address}."""
    data, strings = bytearray(img.arm9), {}
    for p in tf.arm9(img.arm9):
        text = en.get(f"{p.at:06X}") or JUKEBOX.get(p.at)
        if p.kind not in ("text", "battle") and p.at not in JUKEBOX or not text:
            continue
        raw = encode_battle(engine.text(text)) if TOKEN.search(text) else encode(engine.text(text))
        room = SAVED.get(p.at, p.end - p.at - 1 if p.at in tf.FIXED else len(raw))
        if len(raw) > room:
            raise ValueError(f"arm9:{p.at:06X} is {len(raw)} bytes, room for {room}")
        if p.at in tf.FIXED:
            data[p.at:p.end] = raw.ljust(p.end - p.at, b"\0")
        else:       # a battle message ends in two NULs, and encode_battle writes the first; any plain string may be read as one
            strings[p.at] = raw, 1 if TOKEN.search(text) else 2
    img.arm9, moved, report = engine.patch(bytes(data), strings, getattr(img, "reserve", 0))
    img.moved = {f"arm9:{at:06X}": to for at, to in moved.items()}
    return report


# ---- the whole game ----

def sources(img):
    """(file under script/, id prefix, container, read, write) for every container that can hold text."""
    for path, _ in img.paths():
        stem = path.rsplit("/", 1)[1].rsplit(".", 1)[0].lower()
        if path.endswith(".pys"):
            yield f"scenes/{stem}.json", stem, path, read_scene, write_scene
        elif path in tf.TABLES:
            yield f"{stem}.json", stem, path, read_table, write_table
        elif path in tf.RECORDS:
            yield f"{stem}.json", stem, path, *record_io(tf.RECORDS[path])
        elif path == tf.PLACES:
            yield "places.json", "places", path, read_places, write_places
        elif path.startswith(tf.SCRIPT_DIRS) and path.endswith(".bin"):
            kind = "skill" if "/skill/" in path else "item"
            yield f"{kind}_scripts/{stem}.json", f"{kind}/{stem}", path, read_lines, write_lines
    yield "arm9.json", "arm9", "arm9", read_arm9, write_arm9
    yield "banner.json", "banner", "banner", read_banner, write_banner


def get(img, path):
    return getattr(img, path) if path in ("arm9", "banner") else img.get(path)


def put(img, path, data):
    if path in ("arm9", "banner"):
        setattr(img, path, data)
    else:
        img.set(path, data)


def extract(img):
    """{file under script/: document} with no English."""
    out = {}
    for name, prefix, path, read, _ in sources(img):
        if got := read(get(img, path)):
            out[name] = {"path": path, "entries": [{"id": f"{prefix}:{k}", "jp": v, "en": ""} for k, v in got.items()]}
    return out


def load():
    return {p.relative_to(SCRIPT).as_posix(): json.loads(p.read_text("utf-8")) for p in SCRIPT.rglob("*.json")}


def insert(img, docs, english=True):
    """Write script/ into the image; an entry with no English keeps its Japanese. Returns the number translated.
    english: with the English engine, its font and its containers; without it the bytes are the dump's."""
    done = 0
    img.report = ""
    if english:
        import textgroups
        import textlayout
        groups = textgroups.groups(docs)
    for name, prefix, path, read, write in sources(img):
        old = get(img, path)
        want = read(old)
        entries = docs[name]["entries"] if name in docs else []
        en = {e["id"][len(prefix) + 1:]: e["en"] for e in entries if english and e["en"]}
        if path != "banner":
            en = {k: textlayout.layout(groups[f"{prefix}:{k}"], v, path == "arm9") for k, v in en.items()}
        if path not in ("arm9", "banner"):
            en = {k: engine.text(v) for k, v in en.items()}
        new = {e["id"][len(prefix) + 1:]: en.get(e["id"][len(prefix) + 1:], e["jp"]) for e in entries}
        if english and path.endswith(".pys"):   # eleven scenes print the Japanese indent before a joined line ("Glug...")
            new = {k: engine.SPACE if v == "\u3000" else v for k, v in new.items()}
        if new.keys() != want.keys() or len(entries) != len(want):
            raise ValueError(f"script/{name} doesn't list the strings of {path}")
        done += len(en)
        try:
            if english and path == "arm9":
                img.report = english_arm9(img, en)
            elif english and path in tf.RECORDS:
                raw = by_index(new)
                put(img, path, engine.help_table([raw.get(i, b"") for i in range(len(old) // tf.RECORDS[path])]))
            else:
                put(img, path, write(old, new))
        except ValueError as e:
            raise ValueError(f"script/{name}: {e}") from None
    if english:
        put(img, engine.FONT, engine.font(get(img, engine.FONT)))
    return done


def dump(img):
    old = load()
    for name, doc in extract(img).items():
        before = {e["id"]: e for e in old.get(name, {"entries": []})["entries"]}
        for e in doc["entries"]:
            changed = before.get(e["id"], e)["jp"] != e["jp"]
            if changed and before[e["id"]].get("en"):
                print("Japanese changed under a translation:", e["id"])
            e.update({k: v for k, v in before.get(e["id"], {}).items() if k != "jp"})
        lost = [i for i in before if i not in {e["id"] for e in doc["entries"]} and before[i].get("en")]
        if lost:
            raise SystemExit(f"script/{name}: these translated ids no longer exist: {lost}")
        path = SCRIPT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
        print(name, len(doc["entries"])) if "/" not in name else None


# ---- proof ----

SHOWN = re.compile("[\u3000-\u3002\u300c\u300d\u3041-\u3093\u30a1-\u30f6\u30fb\u30fc\u4e00-\u9fff\uff01-\uff5e\u2026]+")
# ARM9 bytes that read as Shift-JIS and aren't text
NOT_TEXT = {0xD9123: "name-entry key codes", 0xE06A0: "floats", 0xE06C4: "floats", 0x10AB87: "autoload table",
            0x10ABBD: "autoload table"}


def leftovers(data, least):
    """(offset, text) of every run of `least` or more Japanese characters."""
    for m in tf.JP.finditer(data):
        try:
            text = m.group().decode("cp932")
        except UnicodeDecodeError:
            continue
        if len(text) >= least and SHOWN.fullmatch(text):
            yield m.start(), text


def uncovered(img):
    """Japanese in a text container that script/ doesn't list, as (where, text)."""
    pieces = tf.arm9(img.arm9)
    if [p.at for p in pieces] + [len(img.arm9)] != [tf.ARM9_STRINGS] + [p.end for p in pieces]:
        raise ValueError("the ARM9 pieces leave a gap")
    rest = bytearray(img.arm9)
    for p in pieces:
        if p.kind in ("text", "battle"):
            rest[p.at:p.end] = bytes(p.end - p.at)
    out = [("arm9", at, text) for at, text in leftovers(bytes(rest[tf.ARM9_STRINGS:]), 2)]
    out = [(w, at + tf.ARM9_STRINGS, t) for w, at, t in out if at + tf.ARM9_STRINGS not in NOT_TEXT]
    # In the code only what is laid out like a string: aligned, ending in a NUL. Two kanji are any `cmp`/`ldr` pair.
    code = bytes(rest[:tf.ARM9_STRINGS])
    out += [("arm9 code", at, t) for at, t in leftovers(code, 2) if at % 4 == 0 and not code[at + 2 * len(t)]
            and (len(t) > 2 or re.search("[\u3041-\u30fc]", t))]
    for name, _, path, read, write in sources(img):
        if path in ("arm9", "banner"):
            continue
        # Blank out what script/ lists: anything Japanese still there was missed
        data = get(img, path)
        if read is read_lines:
            left = b"\r\n".join(raw for raw in data.split(b"\r\n") if raw[:1] not in (b"$", b"\\")
                                and raw.decode("cp932") not in read(data).values())
        else:
            left = write(data, {})
        out += [(path, at, t) for at, t in leftovers(left, 2)]
    return out


def check():
    check_rom.check()
    orig = tf.ROM.read_bytes()
    img, docs = Image(orig), load()
    fresh = extract(img)
    if fresh.keys() != docs.keys():
        raise SystemExit(f"script/ files differ from the dump: {sorted(fresh.keys() ^ docs.keys())[:5]}")
    stale = [n for n in fresh if [(e["id"], e["jp"]) for e in fresh[n]["entries"]]
             != [(e["id"], e["jp"]) for e in docs[n]["entries"]]]
    if stale:
        raise SystemExit(f"script/ is not what the dump holds (run script.py dump): {stale[:5]}")
    ids = [e["id"] for d in docs.values() for e in d["entries"]]
    if len(ids) != len(set(ids)):
        raise SystemExit("an id is used twice")
    if missed := uncovered(img):
        raise SystemExit(f"Japanese that script/ misses: {missed[:10]}")
    insert(img, docs, english=False)
    if img.save() != orig:
        raise SystemExit("the ROM rebuilt from script/ is NOT identical")
    print(f"script/: {len(ids)} strings in {len(docs)} files; rebuilt ROM identical; no text outside them")


def main():
    if sys.argv[1:] == ["dump"]:
        check_rom.check()
        dump(Image(tf.ROM.read_bytes()))
    elif sys.argv[1:] == ["--check"]:
        check()
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
