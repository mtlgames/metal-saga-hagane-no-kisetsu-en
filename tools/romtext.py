"""romtext.py: the strings of a built ROM under the ids of script/, read back from its bytes.

  python -X utf8 tools/romtext.py ID ..  [--rom build/metalsaga_en.nds]      print them
  strings(rom)    {id: bytes as the game gets them}; the DS menu's banner is left out
Beside the ROM lies <rom>.strings.json, where the ARM9 strings went (tools/build.py writes it); for the dump there is none.
"""
import argparse
import json
import struct
from pathlib import Path

import engine
import script
import textfiles as tf
from ndsimage import Image

ROOT = Path(__file__).resolve().parents[1]
BUILT = ROOT / "build" / "metalsaga_en.nds"


def arm9_at(img, moved):
    """RAM address or old offset -> offset in the ARM9 file. The build's own RAM block lies right before the autoload table."""
    if not moved:
        return lambda sid: int(sid[5:], 16)
    first, last = struct.unpack_from("<2I", img.arm9, engine.PARAMS)
    base, size = struct.unpack_from("<2I", img.arm9, last - engine.BASE - 12)
    if base != engine.RESIDENT:
        raise ValueError("the last autoload block isn't the English engine's")
    start = first - engine.BASE - size
    return lambda sid: moved[sid] - base + start if sid in moved else int(sid[5:], 16)


def strings(rom=BUILT):
    rom = Path(rom)
    img, beside = Image(rom.read_bytes()), rom.with_suffix(".strings.json")
    where = arm9_at(img, json.loads(beside.read_text("utf-8")) if beside.exists() else {})
    out = {}
    for doc in script.load().values():
        path, ids = doc["path"], [e["id"] for e in doc["entries"]]
        if path == "banner":
            continue
        if path == "arm9":
            for e in doc["entries"]:
                at = where(e["id"])         # a battle message is a row of tokens with NULs inside
                coded = script.TOKEN.search(e["jp"])
                out[e["id"]] = img.arm9[at:tf.battle(img.arm9, at)[1] - 1] if coded else tf.cstr(img.arm9, at)
            continue
        data = img.get(path)
        if path.endswith(".pys"):
            got = [b""] + [raw for _, raw in tf.scene(data)]
        elif path in tf.TABLES:
            got = [raw for _, raw in tf.table(data)]
        elif path in tf.RECORDS:
            got = [raw for _, raw in tf.records(data, tf.RECORDS[path])]
        elif path == tf.PLACES:
            got = [raw for _, raw in tf.places(data)]
        else:
            got = data.split(b"\r\n")
        for sid in ids:
            out[sid] = got[int(sid.rsplit(":", 1)[1])]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--rom", default=BUILT)
    a = ap.parse_args()
    got = strings(a.rom)
    for sid in a.ids:
        print(sid, got[sid], sep="\t")


if __name__ == "__main__":
    main()
