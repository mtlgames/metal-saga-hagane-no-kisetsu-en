"""save.py: read and edit save files. Every edit starts from a save the game wrote and ends with a new checksum.

  python -X utf8 tools/debug/save.py base                       have the game write work/saves/base.dsv (warp to a doctor, save)
  python -X utf8 tools/debug/save.py show FILE                  every field of slot 1
  python -X utf8 tools/debug/save.py set IN OUT FIELD=VALUE ..  edit a copy
  python -X utf8 tools/debug/save.py cases                      base plus the edited test saves work/saves/case_*.dsv
Fields (save_layout.json): gold, time, area, room, door, party2, driving, ..; hero.name, jessie.level, ..; vehicle1.name,
..; item.ID=COUNT (people's items below 203); flag.N=0/1 (story flag). --slot 2 or 3 for the others.
"""
import argparse
import json
import re
import struct
import subprocess
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402
from textfiles import ROM  # noqa: E402

LAYOUT = json.loads((Path(__file__).with_name("save_layout.json")).read_text(encoding="utf-8"))
SAVES = ROOT / "work" / "saves"
CODES = {"u8": "<B", "s8": "<b", "u16": "<H", "s16": "<h", "u32": "<I"}
SAVE_ROUTE = "6 t120,30;60 -;6 t229,103;300 -;6 t128,176;300 -"   # slot 1, yes, wait for "saved"
CASES = {
    "case_rich": {"gold": 9999999, "time": 359999, "hero.name": "ＷＷＷＷＷ", "hero.level": 99},
    # seat 2 is the one human companion, seat 3 the dog: a second human shows up twice
    "case_party": {"party2": 4, "party3": 3,"leoni.name": "ＷＷＷＷＷ", "vehicle1.name": "ＷＷＷＷＷＷＷ"},
    "case_items": {**{f"item.{i}": 99 for i in range(1, 60)}, "flag.10": 1},
    "case_clear": {"flag.0": 1},
}


class Save:
    def __init__(self, data, slot=1):
        self.data = bytearray(data)
        self.at = LAYOUT["slot_start"] + LAYOUT["slot_size"] * (slot - 1)
        if self.data[:4] != b"SDSM" or not 1 <= slot <= LAYOUT["slots"]:
            raise ValueError("not a save of this game")
        if self.crc() != self.u32(LAYOUT["crc"]):
            raise ValueError(f"slot {slot} is empty or damaged (checksum)")

    def crc(self):
        return zlib.crc32(self.data[self.at:self.at + LAYOUT["crc"]])

    def u32(self, off):
        return struct.unpack_from("<I", self.data, self.at + off)[0]

    def fields(self):
        """{name: (offset, type)} without items and flags."""
        out = dict(LAYOUT["fields"])
        groups = [(n, LAYOUT["people"], i) for i, n in enumerate(LAYOUT["people"]["names"])]
        groups += [(f"vehicle{i + 1}", LAYOUT["vehicles"], i) for i in range(LAYOUT["vehicles"]["count"])]
        for name, group, i in groups:
            for f, (off, kind) in group["fields"].items():
                out[f"{name}.{f}"] = (group["start"] + group["size"] * i + off, kind)
        return out

    def items(self):
        bag = LAYOUT["bag"]
        pairs = [struct.unpack_from("<2h", self.data, self.at + bag["start"] + 4 * i) for i in range(bag["entries"])]
        return {i: n for i, n in pairs if i}

    def get(self, name):
        off, kind = self.fields()[name]
        if kind in CODES:
            return struct.unpack_from(CODES[kind], self.data, self.at + off)[0]
        raw = bytes(self.data[self.at + off:self.at + off + int(kind[4:])])
        return raw.split(b"\0")[0].decode("cp932", "backslashreplace")

    def set(self, name, value):
        if name.startswith("item."):
            bag, items = LAYOUT["bag"], self.items()
            item = int(name[5:])
            if not 0 < item < 203:
                raise ValueError("only items 1-202 live in this list")
            items[item] = int(value)
            items = {i: n for i, n in items.items() if n}
            body = b"".join(struct.pack("<2h", i, n) for i, n in items.items())
            at = self.at + bag["start"]
            self.data[at:at + 4 * bag["entries"]] = body.ljust(4 * bag["entries"], b"\0")
            self.data[self.at + bag["count"]] = len(items)
        elif name.startswith("flag."):
            n = int(name[5:])
            if not 0 <= n < 8 * LAYOUT["flags"]["bytes"]:
                raise ValueError("no such flag")
            at = self.at + LAYOUT["flags"]["start"] + n // 8
            self.data[at] = self.data[at] & ~(1 << n % 8) | int(value) << n % 8
        else:
            off, kind = self.fields()[name]
            if kind in CODES:
                struct.pack_into(CODES[kind], self.data, self.at + off, int(value))
            else:
                size, raw = int(kind[4:]),str(value).encode("cp932")
                if len(raw) >= size:
                    raise ValueError(f"{name}: at most {size - 1} bytes")
                self.data[self.at + off:self.at + off + size] = raw.ljust(size, b"\0")

    def bytes(self):
        struct.pack_into("<I", self.data, self.at + LAYOUT["crc"], self.crc())
        return bytes(self.data)


def base():
    out = ROOT / "work" / "qa" / "save_base"
    r = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", str(ROM), "--out", str(out), "--frames", "2000",
                        "--script", str(ROOT / "tools/debug/warp.lua"), "--var", "SCENE='save_choose'", "--var",
                        f"PRESS='{SAVE_ROUTE}'"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    made = list(out.glob("*.dsv"))
    if r.returncode or not made:
        sys.exit(f"the game wrote no save: {(r.stdout + r.stderr)[-400:]}")
    data = made[0].read_bytes()
    Save(data)                              # the checksum is the game's own
    SAVES.mkdir(parents=True, exist_ok=True)
    (SAVES / "base.dsv").write_bytes(data)
    return data


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["base", "show", "set", "cases"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--slot", type=int, default=1)
    a = ap.parse_args()
    if a.what == "base":
        base()
        print(SAVES / "base.dsv")
    elif a.what == "show":
        s = Save(Path(a.args[0]).read_bytes(), a.slot)
        for name in s.fields():
            print(name, s.get(name), sep="\t")
        print("items", s.items(), sep="\t")
    elif a.what == "set":
        s = Save(Path(a.args[0]).read_bytes(), a.slot)
        for pair in a.args[2:]:
            name, value = re.fullmatch(r"([\w.]+)=(.*)", pair).groups()
            s.set(name, value)
        Path(a.args[1]).write_bytes(s.bytes())
    else:
        data = base()
        for name, edits in CASES.items():
            s = Save(data)
            for field, value in edits.items():
                s.set(field, value)
            (SAVES / f"{name}.dsv").write_bytes(s.bytes())
        print(len(CASES), "edited saves in", SAVES)


if __name__ == "__main__":
    main()
