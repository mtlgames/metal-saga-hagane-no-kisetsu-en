"""Phase 5: the English engine, the text layout, and what tools/textfit.py lets through."""
import re
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import asm  # noqa: E402
import engine  # noqa: E402
import script  # noqa: E402
import textfiles as tf  # noqa: E402
import textfit  # noqa: E402
import textgroups  # noqa: E402
import textlayout as tl  # noqa: E402
import tour  # noqa: E402
from ndsimage import Image  # noqa: E402

needs_rom = pytest.mark.skipif(not tf.ROM.is_file(), reason="needs the dump in rom/")
pytestmark = needs_rom          # widths come from the game's font


@pytest.fixture(scope="module")
def orig():
    return tf.ROM.read_bytes()


# ---- assembler and patches ----

def test_asm():
    sections, names = asm.assemble(".org 0x02000000 0x02000010 a\n  mov r0, #size\n  bl there\n.org 0x02000100 0 b\nthere:\n"
                                   "  ldr r1, =there + 4\n  bx lr\n", {"size": 8})
    assert names["there"] == 0x02000100
    assert struct.unpack("<2I", sections[0].code) == (0xE3A00008, 0xEB00003D)
    assert struct.unpack("<3I", sections[1].code) == (0xE59F1000, 0xE12FFF1E, 0x02000104)
    with pytest.raises(ValueError):
        asm.assemble(".org 0x02000000 0x02000004 a\n  nop\n  nop\n", {})        # more than its room


def test_patch_moves_strings_and_touches_nothing_else(orig):
    arm9 = Image(orig).arm9
    at = 0xD954C                    # "name your vehicle", one pointer
    out, where, _ = engine.patch(arm9, {at: (b"Hello", 2)})
    raw = struct.pack("<I", engine.BASE + at)
    here = arm9.index(raw)
    assert struct.unpack_from("<I", out, here)[0] == where[at] >= engine.RESIDENT
    assert out[0xD9170:0xD9190] == arm9[0xD9170:0xD9190]
    sections, _ = asm.assemble((ROOT / "tools/engine/engine.s").read_text("utf-8"), {"RESIDENT": engine.RESIDENT})
    allowed = [(s.org - engine.BASE, s.end - engine.BASE) for s in sections if s.end]
    allowed += [(a - engine.BASE, b - engine.BASE) for a, (b, _) in engine.FRAMES.items()]
    allowed += [(at - engine.BASE, at - engine.BASE + 4) for at in engine.column_sites(arm9)]
    allowed += [(here, here + 4),(engine.PARAMS, engine.PARAMS + 8), (engine.ARENA_LO, engine.ARENA_LO + 4)]
    first = struct.unpack_from("<I", arm9, engine.PARAMS)[0] - engine.BASE
    changed = {i & ~3 for i in range(first) if arm9[i] != out[i]}
    assert not [hex(i) for i in changed if not any(a <= i < b for a, b in allowed)]


def test_frames_need_a_plain_stack_frame(orig):
    code = bytearray(Image(orig).arm9)
    start = next(iter(engine.FRAMES))
    for at in range(start - engine.BASE, start - engine.BASE + 0x40, 4):
        if struct.unpack_from("<I", code, at)[0] & 0x0FFFF000 == 0x024DD000:
            struct.pack_into("<I", code, at, 0xE24DDF7F)
    with pytest.raises(ValueError):
        engine._grow_frames(code)


def test_equipment_labels_stay_16_bytes_apart(orig):
    """The game loads the first label and adds 0x10 for each row (0x0208A590): Weapon 1 to 4, Head to Feet."""
    img, docs = Image(orig), script.load()
    script.insert(img, docs)
    en = {e["id"]: e["en"] for e in docs["arm9.json"]["entries"]}
    for i in range(8):
        at = 0xE9314 + 16 * i
        assert tf.cstr(img.arm9, at) == script.encode(engine.text(tl.layout(["equip_slot"], en[f"arm9:{at:06X}"]))) != b""
        assert f"arm9:{at:06X}" not in img.moved


def test_narrow_letters(orig):
    assert engine.plain(engine.narrow("Badly Damaged/99 →")) == "Badly Damaged/99 →"
    assert all(0xA7 <= c.encode("cp932")[0] <= 0xDF for c in engine.NARROW.values())
    assert engine.width(engine.narrow("Durability")) < engine.width("Durability")
    # the compare panel is narrow throughout; elsewhere only what doesn't fit, and never a code or a format
    assert tl.layout(["compare"], "Speed") == engine.narrow("Speed")
    assert tl.layout(["price"], "Good") == "Good" and tl.layout(["price"], "Badly Damaged") == engine.narrow("Badly Damaged")
    assert tl.layout(["equip_slot"], "Weapon %s") == "Weapon %s"                    # one digit goes in, no item's name
    assert tl.layout(["equip_slot"], "Old Weapon %s") == engine.narrow("Old Weapon ") + "%s"
    assert tl.layout(["price"], "x" * 90) == "x" * 90       # no help there: textfit.py must refuse it
    assert tl.layout(["choice"], "A choice far too wide for a box, as it is longer than any") .isascii()


def test_compare_labels_clear_their_values(orig):
    """Labels start at x 169; the old value ends at 220, 6 px a digit. Defense and Attack may have four digits."""
    for word, digits in (("Durability", 3), ("Manliness", 2), ("Defense", 4), ("Attack", 4), ("Speed", 3)):
        assert 169 + tl.width(tl.narrow(word)) - 1 <= 220 - 6 * digits


def test_columns():
    """What stands after a label starts at the same x on every row."""
    for group, words, px in (("equip_slot", ("Weapon 1:", "Head: ", "Body: ", "Arms: ", "Feet: "), 56),
                             ("tank_stat", ("Attack:", "Defense:", "Modified:"), 46),
                             ("hole", ("Cannon Type ", "Machine Gun Type ", "S-E Type ", "Built-In Weapon "), 72)):
        assert {tl.width(tl.layout([group], w)) for w in words} == {px}
    rows = [tl.layout(["armour"], f"{w}  →  ") for w in ("Defense:", "Attack:", "Speed:", "Manliness:")]
    raw = [script.encode(engine.text(r)) for r in rows]
    assert {(len(r), r.index("→".encode("cp932"))) for r in raw} == {(21, 15)}      # the game writes the digits at fixed bytes
    assert {tl.width(r[:10]) for r in rows} == {51}
    assert tl.layout(["armour"], "[a12]") == "[a12]"                                # the marker build's own text


def test_names_keep_together():
    gap = engine.BLANK * engine.SPACE_PX
    assert engine.text("Dr. L, or Dr. Legend") == f"Dr.{gap}L,~or~Dr.~Legend".replace("~", engine.SPACE)


def test_amounts_keep_their_unit():
    gap = engine.BLANK * engine.SPACE_PX
    assert engine.text("1,000 G, $n G, 5 Good, 10 to go") == f"1,000{gap}G,~$n{gap}G,~5~Good,~10~to~go".replace("~", engine.SPACE)


def test_help_table():
    data = engine.help_table([b"one", b"", b"one", b"two"])
    offsets = struct.unpack_from("<4I", data)
    assert offsets[0] == offsets[2] and [tf.cstr(data, o) for o in offsets] == [b"one", b"", b"one", b"two"]


# ---- widths and layout ----

def test_widths():
    assert engine.width("0123456789") == 60 and engine.width("戦車") == 24 and engine.width("“é”—…") > 5
    assert engine.width("illi") < engine.width("WMWM")
    assert tl.width("$p 100%% % 8d 100% down") == tl.PERSON + engine.width(" 100%  100% down") + 48
    assert tl.width("%s") == tl.ITEM and tl.width("%3d") == 18 and tl.width("%d") == 30


def test_drink_column():
    """engine.s pads the drinks to DRINK_PX, so that the prices line up: no name may be wider."""
    px = int(re.search(r"^DRINK_PX = (\d+)", (engine.HERE / "engine.s").read_text("utf-8"), re.M)[1])
    data = script.load()
    group = textgroups.groups(data)
    assert max(tl.width(e["en"]) for e in data["arm9.json"]["entries"] if "drink" in group[e["id"]]) == px


LONG = "The tank rolled over the ridge at dawn and nobody in the village dared to look out of a window until the noise had " \
       "died away. Then the children ran out to see the tracks it had left, and $p found the $i lying in the sand."


def test_number_formats_keep_their_space():
    """The vending machine's price is "% 8d G": the padding flag is a plain space, or printf prints "8d G"."""
    assert engine.text("% 8d G") == f"% 8d{engine.SPACE}G"
    assert engine.text("100% sure") == f"100%{engine.SPACE}sure"


def test_dialogue_is_left_to_the_engine():
    assert tl.layout(["message"], LONG) == LONG         # it wraps and stops in game: tools/boxcheck.py runs that
    laid = tl.layout(["message"], LONG, arm9=True)      # the menus' message box doesn't
    assert laid.split() == LONG.split() and all(tl.width(ln) <= tl.WINDOW_PX for ln in laid.split("\n"))


def test_pages_of():
    log = "".join(f"TYPE f{f} 218841C {x},{y} 4100\n" for f, x, y in
                  [(10, 0, 0), (11, 6, 0), (12, 0, 16), (100, 0, 32), (101, 0, 0), (200, 6, 0)])
    assert tour.pages_of(log) == [2, 2, 1]


@needs_rom
def test_battle_text_ends_in_two_nuls(orig):
    """The battle reader stops at a NUL where a token should start, so text without codes needs a second one."""
    for text in ("The tank is wrecked", "[monster] fled.", "It can't be used.[nl]"):
        img = Image(orig)
        docs = script.load()
        at = next(i for i, e in enumerate(docs["arm9.json"]["entries"]) if e["id"] == "arm9:0E7E18")
        docs["arm9.json"]["entries"][at]["en"] = text
        docs["arm9.json"]["entries"][at + 1]["en"] = "the next string"
        script.insert(img, docs)
        first, last = struct.unpack_from("<2I", img.arm9, engine.PARAMS)
        size = struct.unpack_from("<I", img.arm9, last - 8 - engine.BASE)[0]
        at = first - size - engine.BASE + img.moved["arm9:0E7E18"] - engine.RESIDENT
        want = tf.battle(script.encode_battle(engine.text(text)) + b"\0")[0]
        assert tf.battle(img.arm9, at)[0] == want       # and nothing of the string after it


def test_a_new_window_has_no_list_answer(orig):
    """Hellhole's key slot waits for a list's answer without opening a list: a new window must hold 0 there, not old memory (-1 hangs)."""
    img = Image(orig)
    script.insert(img, script.load())
    assert struct.unpack_from("<2I", img.arm9, 0x0207DCA8 - engine.BASE) == (0xE5842478, 0xE1C324B0)      # str r2, [r4, #0x478]


def test_stored_breaks():
    laid = tl.layout(["help"], LONG.replace("$p", "Dan").replace("$i", "key"))
    assert laid.count("\n") >= 2 and all(tl.width(ln) <= tl.HELP_PX for ln in laid.split("\n"))
    assert tl.layout(["button"], "Use it now") == "Use it now"


# ---- groups and the fit check ----

def test_every_string_has_a_box():
    docs = script.load()
    where, box = textgroups.groups(docs), textfit.boxes()
    used = {g for gs in where.values() for g in gs}
    assert "?" not in used and used - {"banner"} == set(box)
    stays = {k for k, v in where.items() if not v}
    assert "arm9:0ED130" in stays and all(k.startswith("arm9:") for k in stays)


@pytest.mark.parametrize("sid, group, jp, en, wrong", [
    ("h_item_name:1", "h_item", "薬", "Potion", ""),
    ("h_item_name:1", "h_item", "薬", "An extremely long potion name", "px"),
    ("itemguid:1", "help", "薬", "Heals about 100 HP.", ""),
    ("itemguid:1", "help", "薬", LONG + LONG, "lines"),
    ("arm9:0D4838", "person", "ポチ", "Pochi", ""),
    ("arm9:0D4838", "person", "ポチ", "illillillil", "bytes"),
    ("arm9:0ED238", "symbol", "%d Ｇ", "%d G", ""),
    ("arm9:0ED238", "symbol", "%d Ｇ", "%s G", "formats"),
    ("arm9:0D9598", "battle_log", "[monster]の[nl]攻撃！", "[monster] attacks!", ""),
    ("arm9:0D9598", "battle_log", "攻撃", "word " * 40, "lines"),
    ("arm9:0D9598", "battle_log", "攻撃", "A\nB\nC", "lines"),
    ("arm9:0D9598", "battle_log", "[member]は[nl][monster]を", "[monster] was beaten by [member]!", "order"),
    ("arm9:0D9598", "battle_log", "[member]は", "Someone", "order"),
    ("item/78:1", "script_line", "#TRG_NAMEは", "#TRG_NAME used it.", ""),
    ("item/78:1", "script_line", "#TRG_NAMEは", "#TRG_NAME used the #SEL_ITEM, but nothing happened at all.", "px"),
    ("item/78:1", "script_line", "#TRG_NAMEは", "#TRG_NAM used it.", "unknown"),
    ("item/78:1", "script_line", "#TRG_NAMEは", "i" * 130, "bytes"),
    ("t00suto00:1", "message", "「", "It costs 5$", "dollar"),
    ("t00suto00:1", "message", "「", "It costs $$5.", "dollar"),
    ("t00suto00:1", "message", "$pは$i", "$i? $p has it.$k Yes, $p.", ""),
    ("t00suto00:1", "message", "$pは", "$P has it.", "codes"),
    ("t00suto00:1", "message", "$pは", "Someone has it.", "codes"),
    ("t00suto00:1", "message", "１００％", "100% power, 50% down", ""),
    ("arm9:0D4A98", "message", "%d％", "%d%% of it", ""),
    ("t00suto00:1", "message", "$pは$i", LONG * 3, ""),
    ("t00suto00:1", "message", "$pは$i", LONG * 30, "bytes"),
    ("t00suto00:1", "message", "「", "W" * 40, "px"),
    ("t00suto00:1", "choice", "はい\nいいえ", "Yes\nNo", ""),
    ("t00suto00:1", "choice", "はい\nいいえ", "\n".join("1234567"), "lines")])
def test_fit(sid, group, jp, en, wrong):
    got = textfit.problems(sid, [group], jp, en, textfit.boxes())
    assert bool(got) == bool(wrong) and wrong in " ".join(got)


def test_strings_that_stay_are_refused():
    assert textfit.problems("arm9:0ED130", [], "ＡＢＣ", "ABC", textfit.boxes())
