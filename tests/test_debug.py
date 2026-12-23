"""Phase 2: the debug tool's generated files are current and its readers hold for the ROM (no emulator here:
tools/debug/regen.py proves the scenes)."""
import subprocess
import sys
import zlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.append(str(ROOT / "tools" / "debug"))

import textfiles  # noqa: E402

pytestmark = pytest.mark.skipif(not textfiles.ROM.is_file(), reason="needs the dump in rom/")


@pytest.mark.parametrize("args", [["tools/pys.py", "--check"], ["tools/debug/stub.py", "--check"],
                                  ["tools/debug/scenes.py", "--check"]], ids=lambda a: a[0])
def test_current(args):
    r = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout + r.stderr


def test_every_scene_file_has_a_scene():
    import scenes
    files = {name for name, _ in scenes.pys.scenes()} - {"world00"}  # the world map: world_map*, world_event_*
    assert {n for n in files if n[:7] not in scenes.AREAS} == set(), "scene files in no known area"
    assert {f"room_{n}" for n in files} <= set(scenes.SCENES)


def blank_save():
    import save
    data = bytearray(b"\xff" * 0x10000)
    data[:4] = b"SDSM"
    at, crc = save.LAYOUT["slot_start"], save.LAYOUT["crc"]
    data[at:at + crc] = bytes(crc)
    data[at + crc:at + crc + 4] = zlib.crc32(bytes(crc)).to_bytes(4, "little")
    return bytes(data)


def test_save_edits_only_what_they_name():
    import save
    old = blank_save()
    s = save.Save(old)
    for name, value in {"gold": 1234, "hero.name": "ハンタ", "vehicle11.name": "レンタル", "item.5": 7, "flag.9": 1}.items():
        s.set(name, value)
    new = s.bytes()
    again = save.Save(new)                  # checks the checksum
    assert (again.get("gold"), again.get("hero.name"), again.get("vehicle11.name"), again.items()) == \
        (1234, "ハンタ", "レンタル", {5: 7})
    base = save.LAYOUT["slot_start"]
    changed = {i - base for i in range(len(old)) if old[i] != new[i]}
    allowed = {*range(4, 8), *range(28, 39), *range(784 + 348 * 10 + 4, 784 + 348 * 10 + 20), 4614, *range(5896, 5900),
               12060 + 1, *range(12316, 12320)}
    assert changed <= allowed


def test_save_refuses_a_damaged_slot_and_long_names():
    import save
    data = bytearray(blank_save())
    data[0x24] ^= 1
    with pytest.raises(ValueError):
        save.Save(data)
    with pytest.raises(ValueError):
        save.Save(blank_save()).set("hero.name", "ＷＷＷＷＷＷ")


def test_viewer_ids_are_unique_addresses():
    import viewer
    table = viewer.strings(textfiles.ROM)
    assert len({addr for addr, _ in table.values()}) == len(table) > 11000
