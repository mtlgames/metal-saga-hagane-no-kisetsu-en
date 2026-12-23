import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build  # noqa: E402
from ndsimage import Image  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="needs the dump in rom/")


@pytest.fixture(scope="module")
def orig():
    return build.ROM.read_bytes()


def test_identity(orig):
    assert Image(orig).save() == orig


def test_grown_file_and_arm9_survive(orig):
    img = Image(orig)
    path = "/system/bs/" + img.names.subfolder("system/bs").files[0]
    grown = img.get(path) + b"\x5a" * 0x1234
    img.set(path, grown)
    img.arm9 += b"\x00" * 0x1000
    new = Image(img.save())
    assert new.get(path) == grown and len(new.arm9) == len(img.arm9) and new.footer == img.footer
    assert all(new.files[i] == img.files[i] for i in range(len(img.files)))
    assert new.orig[0x15E:0x160] == orig[0x15E:0x160]
