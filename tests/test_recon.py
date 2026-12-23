"""Phase 1: the notes in docs/re/ hold for the ROM."""
import re
import struct
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import nitro  # noqa: E402
import sjscan  # noqa: E402
import textfiles  # noqa: E402
from ndsimage import Image  # noqa: E402

pytestmark = pytest.mark.skipif(not textfiles.ROM.is_file(), reason="needs the dump in rom/")
TEXT = (ROOT / "docs/re/text.md").read_text("utf-8")
GRAPHICS = (ROOT / "docs/re/graphics.md").read_text("utf-8")


@pytest.fixture(scope="module")
def img():
    return Image(textfiles.ROM.read_bytes())


@pytest.fixture(scope="module")
def text(img):
    return dict(textfiles.containers(img))


def test_containers_match_the_notes(text):
    """Every row of text.md's container table: files, strings, strings with Japanese, their bytes."""
    rows = re.findall(r"^\| `(/[^`]+)`[^|]*\| (\d+) \| (\d+)[^|]*\| (\d+) \| (\d+) \|", TEXT, re.M)
    arm9 = re.search(r"^\| ARM9 [^|]*\| (\d+) \| (\d+) \| (\d+) \| (\d+) \|", TEXT, re.M)
    assert len(rows) == 12 and arm9
    left = set(text)
    for name, *want in [*rows, ("arm9", *arm9.groups())]:
        folder, star, ending = name.partition("*")
        paths = [p for p in text if p == name or star and p.startswith(folder) and p.endswith(ending)]
        jp = [raw for p in paths for _, raw in text[p] if textfiles.JP.search(raw)]
        assert [len(paths), sum(len(text[p]) for p in paths), len(jp), sum(map(len, jp))] == [*map(int, want)], name
        left -= set(paths)
    assert not left


def test_no_japanese_outside_the_containers(img, text):
    for path, i in img.paths():
        if path in text or path.rsplit(".", 1)[-1].lower() in sjscan.BINARY or path == "/combat/text/Txcommand.bin":
            continue
        assert not list(sjscan.runs(img.files[i], 6)), path


def test_every_string_decodes(text):
    for path, got in text.items():
        for at, raw in got:
            if path != "arm9":          # battle messages hold argument codes
                raw.decode("cp932")


def test_arm9_strings_have_pointers(img):
    """All but the three labels of the fixed table."""
    pointed = {w - textfiles.ARM9 for w, in struct.iter_unpack("<I", img.arm9[:len(img.arm9) & ~3])}
    assert {at for at, _ in textfiles.arm9_text(img.arm9)} - pointed == {0xE9364, 0xE9374, 0xE9384}


def test_battle_message_end():
    data = "は".encode("cp932") + b"\0\x01\x08\xff\x0a" + "た！".encode("cp932") + b"\0\0next\0"
    tokens, end = textfiles.battle(data)
    assert data[end:] == b"next\0"
    assert [raw for code, raw in tokens if code] == [b"\x01", b"\x08\xff", b"\x0a"]


def test_survey_rows_exist(img):
    rows = re.findall(r"^\| `(/[^`]+)` \| ([^|]+) \| ([^|]+) \| (loaded[^|]*|not loaded: leave) \|$", GRAPHICS, re.M)
    assert len(rows) == len(re.findall(r"^\| `/", GRAPHICS, re.M)) > 60
    assert max(Counter(r[0] for r in rows).values()) == 1
    files = nitro.groups(img)
    code = img.arm9.lower().replace(b"\\", b"/")
    for stem, _, _, state in rows:
        assert stem in files, stem
        name = re.sub(r"bst_\d+$", "bst_%02d%d", stem.lstrip("/")).lower().encode()
        assert (re.search(re.escape(name) + rb"[.\0]", code) is not None) == state.startswith("loaded"), stem
