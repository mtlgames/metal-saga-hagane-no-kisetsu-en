"""tools/debug/story.py and chapters.py: the flags a playtest starts with. Needs the ROM."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[1:1] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
from textfiles import ROM  # noqa: E402

pytestmark = pytest.mark.skipif(not ROM.exists(), reason="no ROM")


def test_branches():
    import story
    val, no, jz, jmp = (0x17, (1,)), (0x1B, (0,)), 3, 2
    # if flag 7: [6..9] else [10..12]; if not flag 8: [20..]
    ops = [(0, *val, [7]), (2, jz, (6,), []), (4, 0x18, (0,), [1]), (6, jmp, (4,), []), (9, 0x18, (0,), [2]), (12, *val, [8]), (14, *no, []),
           (16, jz, (4,), []), (18, 0x18, (0,), [3]), (21, 0x1C, (), [])]
    parts = story.branches(ops)
    assert story.wants(parts, 4) == {7: True}
    assert story.wants(parts, 9) == {7: False}
    assert story.wants(parts, 18) == {8: False}
    assert story.wants(parts, 21) == {}


def test_raid_on_the_farm_comes_in_order():
    import story
    order = [flag for flag, _ in story.need([128])]
    assert order[-5:] == [120, 125, 126, 127, 128]


def unloaded_names():
    """Messages whose English prints $i in a function that loads no item before it (the box then shows pages of garbage).
    Statements that pick or name an item: 0x11 sets it, 0x19-0x20 and 0x24-0x25 are the shop, bag and bar lists."""
    import pys
    import story
    names = {0x11, *range(0x19, 0x21), 0x24, 0x25}
    out = []
    for room, sc in pys.scenes():
        for k in range(len(sc.funcs)):
            loaded = False
            for i, op, arg, pushed in story.walk(sc, k):
                if op != story.STMT:
                    continue
                loaded |= arg[0] in names
                if arg[0] == 0 and pushed and not loaded and "$i" in story.english().get((room, pushed[-1]), ""):
                    out.append(f"{room}:{pushed[-1]}")
    return out


def test_no_message_prints_an_item_that_was_never_loaded():
    assert unloaded_names() == []


def test_no_message_runs_into_the_one_before_it():
    import joins
    assert joins.tight("Repair it?", "But there was") and joins.tight("Bye!$k", "Anything else?")
    assert not joins.tight("Repair it?\n", "But there was") and not joins.tight("Bye!$k", "$dAnything else?")
    listed = {ln for ln in joins.LIST.read_text("utf-8").splitlines() if ln[0] != "#"}
    assert set(joins.seams()) == listed                 # else: tools/joins.py --write
    assert joins.main() == 0


def test_a_start_has_no_flag_its_own_chapter_sets():
    import chapters
    import story
    for name, (chapter, room, party, extra) in chapters.STARTS.items():
        flags = chapters.before(chapter, extra)
        assert set(chapters.OPENED) <= set(flags), name
        if chapter > 1:
            own = {r[3] for r in story.places()[0] if r[0].startswith(chapters.scripts(chapter)) and r[4]}
            assert not (own - set(chapters.OPENED)) & set(flags), name
        assert len([p for p in party if p != chapters.POCHI]) < 2, name
