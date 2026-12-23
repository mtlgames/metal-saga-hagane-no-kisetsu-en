"""Phase 4: script/ rebuilds the ROM, covers its text, and edits come back out of the containers they go into."""
import json
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import engine  # noqa: E402
import script  # noqa: E402
import textfiles as tf  # noqa: E402
import textgroups  # noqa: E402
import textlayout  # noqa: E402
from ndsimage import Image  # noqa: E402

needs_rom = pytest.mark.skipif(not tf.ROM.is_file(), reason="needs the dump in rom/")


@pytest.fixture(scope="module")
def orig():
    return tf.ROM.read_bytes()


def test_battle_codec():
    raw = b"\x01" + "から".encode("cp932") + b"\0\x0a\x0c\xff\xff\x01" + "点".encode("cp932") + b"\0"
    assert script.decode_battle(raw) == "[monster]から[nl][skill:FF][num]点"
    assert script.encode_battle("[monster]から[nl][skill:FF][num]点") == raw
    for bad in ("[Monster]", "[skill]", "[nl:01]", "[shots:1]"):
        with pytest.raises(ValueError):
            script.encode_battle(bad)


def test_pool_keeps_sharing_order_and_missing_strings():
    data = b"...." + b"bb\0a\0"
    assert script.pool(data, [7, 0, 4, 7], {0: b"xyz", 2: b"b"}) == (b"b\0xyz\0", [6, 0, 4, 6])


def test_dump_keeps_english(tmp_path, monkeypatch):
    monkeypatch.setattr(script, "SCRIPT", tmp_path)
    monkeypatch.setattr(script, "extract", lambda img: {"t.json": {"path": "p", "entries": [
        {"id": "t:1", "jp": "あ", "en": ""}, {"id": "t:2", "jp": "い", "en": ""}]}})
    (tmp_path / "t.json").write_text(json.dumps({"path": "p", "entries": [
        {"id": "t:1", "jp": "あ", "en": "A", "box": "menu"}]}), "utf-8")
    script.dump(None)
    assert script.load()["t.json"]["entries"] == [{"id": "t:1", "jp": "あ", "en": "A", "box": "menu"},
                                                  {"id": "t:2", "jp": "い", "en": ""}]
    monkeypatch.setattr(script, "extract", lambda img: {"t.json": {"path": "p", "entries": []}})
    with pytest.raises(SystemExit):
        script.dump(None)


@needs_rom
def test_check(capsys):
    script.check()
    assert "identical" in capsys.readouterr().out


@needs_rom
def test_edits_come_back(orig):
    """One longer string in every container; everything else reads as before. The ARM9's strings move to the new RAM block and
    help gets a table of offsets: those two are read the way the game does."""
    img, docs = Image(orig), script.load()
    groups, want = textgroups.groups(docs), {}
    for name, doc in docs.items():
        for e in doc["entries"]:
            e["en"] = ""
        e = doc["entries"][len(doc["entries"]) // 2]
        e["en"] =e["jp"] + " and more" * 3
        stored = e["en"] if name == "banner.json" else textlayout.layout(groups[e["id"]], e["en"], name == "arm9.json")
        want[e["id"]] = stored if name == "banner.json" else engine.text(stored).replace(engine.SPACE, "\uf8f0")
    assert script.insert(img, docs) == len(docs) == len(want)
    indents = [e["id"] for doc in docs.values() for e in doc["entries"] if e["jp"] == "\u3000"]
    assert len(indents) == 11                               # the Japanese indent as a string of its own: a space in English
    want.update(dict.fromkeys(indents, "\uf8f0"))
    again = Image(img.save())
    assert again.get(engine.FONT) == engine.font(Image(orig).get(engine.FONT))
    read = script.extract(again)
    for name, doc in docs.items():
        if name == "arm9.json":
            (sid, to), = [(k, v) for k, v in img.moved.items() if int(k[5:], 16) not in script.JUKEBOX]
            got = {sid: tf.cstr(again.arm9, block_start(again.arm9) + to - engine.RESIDENT).decode("cp932")}
            assert got == {sid: want[sid]}
            before = Image(orig).arm9
            where = [o for o in range(0, len(before) & ~3, 4)
                     if struct.unpack_from("<I", before, o)[0] == engine.BASE + int(sid[5:], 16)]
            assert where and all(struct.unpack_from("<I", again.arm9, o)[0] == to for o in where)
            continue
        path = doc["path"]
        if path in tf.RECORDS:
            data = again.get(path)
            count = len(Image(orig).get(path)) // tf.RECORDS[path]
            raw = [tf.cstr(data, at) for at in struct.unpack_from(f"<{count}I", data)]
            got = {f"{doc['entries'][0]['id'].split(':')[0]}:{i}": r.decode("cp932") for i, r in enumerate(raw) if r}
        else:
            got = {e["id"]: e["jp"] for e in read[name]["entries"]}
        assert got == {e["id"]: want.get(e["id"], e["jp"]) for e in doc["entries"]}, name


def block_start(arm9):
    """Where the new RAM block sits in the ARM9 file: it's the last autoload block, right before the table."""
    first, last = struct.unpack_from("<2I", arm9, engine.PARAMS)
    ram, size, _ = struct.unpack_from("<3I", arm9, last - 12 - engine.BASE)
    assert ram == engine.RESIDENT
    return first - size - engine.BASE


@needs_rom
def test_grown_places_leave_the_data_after_them(orig):
    data = Image(orig).get(tf.PLACES)
    names = script.read_places(data)
    out = script.write_places(data, {k: v + "!" * 40 for k, v in names.items()})
    offsets = [at for at, _ in tf.places(data)]
    after = max(offsets) + len(tf.cstr(data, max(offsets))) + 1
    assert out[after:len(data)] == data[after:]
    assert script.read_places(out) == {k: v + "!" * 40 for k, v in names.items()}


@needs_rom
def test_too_long_is_refused(orig):
    img = Image(orig)
    for path, read, write in (("arm9", script.read_arm9, script.write_arm9),
                              ("/itemdata/itemguid.bin", *script.record_io(128))):
        data = script.get(img, path)
        new = read(data)
        new[next(iter(new))] = "x" * 128
        with pytest.raises(ValueError):
            write(data, new)


@needs_rom
def test_arm9_blind_spots(orig):
    """Forms the first extractor lost, and the ones that must stay out."""
    text = script.read_arm9(Image(orig).arm9)
    assert text["0D4850"] == "装甲車"                     # kanji only
    assert text["0E7858"] == "[target]の攻撃！"           # starts with a code
    assert text["0E9364"] == "からだ："                   # no pointer
    assert text["108AB0"] == "Ｎ－キンチャクＧ" and "108A90" not in text     # numbers before a name
    assert text["0E0210"] == "は　辺りをみまわしている。"  # numbers that look like pointers into it
    assert text["0D4838"] == "ポチ" and "0D4834" not in text   # after the save magic SDSm


@needs_rom
def test_a_missed_string_is_reported(orig, monkeypatch):
    real = tf.arm9
    monkeypatch.setattr(tf, "arm9", lambda d: [p._replace(kind="data") if p.at == 0xD4850 else p for p in real(d)])
    assert script.uncovered(Image(orig)) == [("arm9", 0xD4850, "装甲車")]
