"""tools/playtext.py names the strings a person playing the build saw."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import playtext  # noqa: E402

STRINGS = {"a:1": b"Yes\nNo", "a:2": b"$dGood morning!$k\nSleep well?", "b:1": b"Yes\nNo", "b:2": b"Welcome!", "c:1": b""}


def test_match():
    match = playtext.matcher(STRINGS)
    assert match("DRAWN", b"Welcome!") == ["b:2"]
    assert match("SAID", b"Sleep well?") == ["a:2"]         # a message from its second page on
    assert match("DRAWN", b"Sleep well?") == []             # a drawn line is a whole string or nothing
    assert match("SAID", b"o") == match("SAID", b"") == []


def test_shared_text_goes_to_the_scene_around_it():
    match = playtext.matcher(STRINGS)
    shared, other = ("SAID", b"Yes\nNo"), ("SAID", b"Welcome!")
    assert playtext.name([shared, other], match) == {shared: "b:1", other: "b:2"}
    assert playtext.name([shared, ("SAID", STRINGS["a:2"])], match)[shared] == "a:1"
