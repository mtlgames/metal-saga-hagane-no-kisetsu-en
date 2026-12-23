"""The build differs from the dump only where it should (tools/romcheck.py), and the check sees it when it doesn't."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build  # noqa: E402
import romcheck  # noqa: E402
import script  # noqa: E402
from ndsimage import Image  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="needs the dump in rom/")


@pytest.fixture(scope="module")
def built():
    orig = build.ROM.read_bytes()
    img = Image(orig)
    build.apply(img, script.load())
    return orig, img.save(), img.moved


def broken(built, change):
    orig, new, moved = built
    img = Image(new)
    change(img)
    return romcheck.problems(orig, img.save(), moved)[0]


def test_only_what_the_build_means_to_write(built):
    errs, changed, seen = romcheck.problems(*built)
    assert errs == [] and changed > 500 and seen == len(list((ROOT / "gfx/en").glob("*.png")))


def flip(img, path, at):
    data = bytearray(img.get(path))
    data[at] ^= 1
    img.set(path, data)


@pytest.mark.parametrize("where, change", [
    ("ARM9", lambda img: setattr(img, "arm9", img.arm9[:0x5000] + b"\xEE" + img.arm9[0x5001:])),
    ("sprite palette", lambda img: flip(img, "/system/title/title_d_obj.NCLR", 0x40)),
    ("picture", lambda img: flip(img, "/system/title/title_d_obj.NCGR", 0x400)),
    ("scene code", lambda img: flip(img, "/map/dungeon/t00suto09.pys", 0x1000)),
])
def test_damage_is_seen(built, where, change):
    assert broken(built, change), where
