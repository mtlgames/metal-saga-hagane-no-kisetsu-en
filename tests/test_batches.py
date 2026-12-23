"""Phase 6: the translation gate finds what it is there to find (tools/batches.py), and so does the graphics survey check."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import batches  # noqa: E402
import translated  # noqa: E402


@pytest.fixture(scope="module")
def check():
    entries, terms = batches.index(), batches.glossary()
    return lambda eid, en: batches.problems(entries[eid], en, terms)


def find(jp):
    return next(i for i, e in batches.index().items() if jp in e["jp"])


def test_good_line_passes(check):
    good = "Jesse: Sick...?$k$d"
    assert batches.index()["h00nohj00:4"]["jp"].endswith("$k$d")
    assert check("h00nohj00:4", good) == []


@pytest.mark.parametrize("en, problem", [
    ("Jesse: Sick...?$k", "$k/$d differ"),
    ("Sick...?$k$d", "speaker label"),
    ("Jessie: Sick...?$k$d", "speaker label"),
    ("Jesse: Sick...?$k$d\\n", "line break at the end"),
    ("Jesse: $i sick...?$k$d", "control codes differ"),
    ("Jesse: ジェシィ...?$k$d", "Japanese left"),
    ("Jesse: Is he\\nsick...?$k$d", "middle of a sentence"),
    ("Jesse: \u0416...?$k$d", "unencodable"),
])
def test_bad_line_is_found(check, en, problem):
    assert any(problem in p for p in check("h00nohj00:4", en)), check("h00nohj00:4", en)


def test_glossary_name_is_enforced(check):
    eid = find("溺死街")
    assert any("glossary: 溺死街 -> Drowntown" in p for p in check(eid, "Drowned Town"))


def test_choices_keep_their_lines(check):
    assert any("list has 1 lines" in p for p in check("h00nohj00:7", "Save, Talk"))


def test_japanese_without_a_box_needs_a_reason(capsys, monkeypatch, tmp_path):
    """The keyboard pages have no box in textgroups; lint must still ask about them."""
    entries, terms = {i: e for i, e in batches.index().items() if not batches.boxes_of(e)}, batches.glossary()
    assert batches.check_all(entries, terms, strict=True) == 0
    monkeypatch.setattr(batches, "SCRIPT", tmp_path)
    capsys.readouterr()
    assert batches.check_all(entries, terms, strict=True) == 1
    found = [line.split(": ")[0] for line in capsys.readouterr().out.splitlines() if ": no English" in line]
    assert found == ["arm9:0D91FC", "arm9:0D9264", "arm9:0D92CC"]


def test_survey_rows_need_a_picture():
    text = "| `/a/b_01` | x | もどる | loaded |\n| `/a/c` | x | copy | not loaded: leave |\n| `/a/d` | x | はい | loaded (NCBR) |\n"
    assert translated.survey(text) == ["a__b_01", "a__d"]
    assert translated.missing_pictures(["a__b_01", "a__d"], ["a__b_01@03.png"]) == ["a__d"]
