"""tools/romtext.py reads the ROM's strings back under their ids."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import romtext  # noqa: E402
import script  # noqa: E402
import textfiles  # noqa: E402


def test_dump_reads_back_as_japanese():
    got = romtext.strings(textfiles.ROM)
    for doc in script.load().values():
        if doc["path"] == "banner":
            continue
        for e in doc["entries"]:
            raw = got[e["id"]]
            coded = script.TOKEN.search(e["jp"]) and e["id"].startswith("arm9:")
            assert (script.decode_battle(raw) if coded else raw.decode("cp932")) == e["jp"], e["id"]
