"""textgroups.py: the box each string is drawn in. docs/boxes.tsv has one row per group, with its size and its shot.

  python -X utf8 tools/textgroups.py [OUT]        write every string as "id, group, jp, en" (build/text.tsv), for boxes.py
  python -X utf8 tools/textgroups.py --count      strings per group
Scenes: the statement that names a string (docs/re/scene-script.md). Name tables and help: one group per file. ARM9 strings: what
points at them, a function's literal pool or a table; each function draws in one box, exceptions by string.
"""
import bisect
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "work" / "scene_kinds.json"
BASE = 0x02000000

# ---- strings that aren't translated ----
# ARM9 strings the game compares with what the player types on the computer's keyboard: the keys and the passwords. They are
# full-width Latin already and stay as they are.
KEYS = {*range(0x102248, 0x1022E4, 4), 0x1026CC}
PASSWORDS = {0xED130, 0xED140, 0xED154, 0xED168, 0xED17C, 0xED1C0, 0xED1D0, 0xED1E8, 0xED1F8, 0xED210, 0xED228}


class _Compared:
    def __contains__(self, at):
        return at in PASSWORDS or at in KEYS


COMPARED = _Compared()
KEEP_TABLES = [(0xD9144, 0xD9154)]          # the letters of the name keyboard, a grid of 12 px cells
KEEP_FUNCS = {0x02036684}                   # "(c) 2006 SUCCESS" on the title

# ---- ARM9: tables of pointers, then functions ----
TABLES = [
    (0xD4900, 0xD4918, "person"), (0xD4940, 0xD496C, "vehicle"), (0xD5DF8, 0xD6250, "place"),
    (0xDE1E0, 0xDE1F4, "battle_ammo"), (0xDF810, 0xE7300, "battle_log"), (0xE924C, 0xE9264, "status_label"),
    (0xEAE5C, 0xEAE78, "class"), (0xEAEE4, 0xEAF0C, "t_item"), (0xEAFD4, 0xEB000, "vehicle"), (0xEB000, 0xEB038, "choice"),
    (0xEB078, 0xEB0B8, "drink"), (0xEB2D0, 0xEB36C, "song"), (0xEB36C, 0xEB424, "skill"), (0xEB5F8, 0xEB9D8, "title"),
    (0x100F68, 0x100F94, "slot_enemy"), (0x102080, 0x10208C, "file_row"), (0x1050FC, 0x10510C, "rental_status"),
    (0x1052D0, 0x105330, "panel_value"), (0x1070B4, 0x1070C0, "vehicle"), (0x1071C4, 0x1071DC, "message"),
    (0x108474, 0x108480, "satellite_menu"), (0x1087C0, 0x1087CC, "satellite_menu"), (0x108CCC, 0x108D0C, "oden_part")]
FUNCS = {}
for _group, _starts in {
    "message": "2032678 2032DE8 2036E1C 2036E30 2040010 20401D0 2041D8C 2045144 20458E4 2046C38 2086024 2088EB4 2089F6C 208D8B8 "
               "208EC80 20906B0 20959D4 20B5A48 20B6D04 20BA73C 20BAF5C 20C71C8 20C9290 20CC30C 2066898",
    "choice": "2049198 207CA94 207CB70 207CC60 207CD04",
    "battle_prompt": "206BA48 206C694 206D840 206DA54 206DAB4 206DAC8 206DD1C 206E6C4 206EB04 206ED14 206F530",
    "money": "204D014 207BB08 209EBA0 20B04B8 20B0CD8",
    "vending": "204BC68", "vehicle": "20518F4 20BB670", "name_prompt": "2058CE8 2058DA4", "tab": "20831B0",
    "button": "2085274 208D150 208E1EC 208FF48 20C5A3C 20C721C", "compare": "2087664", "equip_slot": "208A2F0",
    "status_right": "208BE2C", "armour": "208F954", "price": "2096A88 20C98C0", "monster": "20974AC 20974B8",
    "hole": "209830C", "t_item": "209E7A0 209EEB4", "arcade": "20A5000 20A8440 20A9E18 20A8908 20A5760 20AA0D0",
    "slot_enemy": "20A71EC", "file_info": "20AB8FC", "delete": "20AC67C", "computer": "20ADC28 20AEFA8",
    "design_line": "20B1504", "panel_label": "20B2264 20B4DD4 20B3E4C 20B4908", "tank_stat": "20B8838",
    "person": "20BB32C", "satellite_note": "20BD92C 20BDC84 20BFEA8 20C0200", "oden_button": "20C1D40",
    "skill_menu": "20C7DE0 20C81E0", "record_head": "20CB5CC 20CC894", "help_menu": "20CC690",
    "battle_log": "2067814 2067AA4 206B804 2075E40",
}.items():
    FUNCS.update({BASE + int(s, 16) - (BASE if len(s) > 6 else 0): _group for s in _starts.split()})
# what a string says moves it to another box of the same screen
TEXTS = [
    (r"^[\s：→∞／/％%dｔＧ×.＋－-]*$", "symbol"),
    (r"^(はい|いいえ|はい\nいいえ)$", {"message": "choice", "arcade": "arcade_choice", "delete": "arcade_choice"}),
    (r"^(のる|入る|乗る|牽引する|行く)\s*\n", "choice"),
    (r"^(続きからプレイ|最初からプレイ|やめる)$", {"arcade": "arcade_choice"}),
    (r"^(積載量：|攻撃力：|守備力：|改造度：)$", {"tank_stat": "tank_stat"}),
    (r"^(重量|残り)：", {"tank_stat": "tank_weight"}),
    (r"^(正常|小破|中破|大破|鉄くず同然)$", {"panel_label": "panel_value"}),
    (r"^(大砲|機銃|Ｓ－Ｅ|固定武器|特殊砲弾|道具|エンジン|Ｃユニット|シャシー|武器|頭|体|足|腕|装備不可)$",
     {"panel_label": "panel_kind"}),
    (r"^「できあがる|^「どのタイプに|^　改造する", "design_line"),
    (r"^(シャシー|エンジン|Ｃユニット|ぶき%s)$", {"compare": "equip_slot"}),
    (r"^はずす$", {"compare": "list_row", "equip_slot": "list_row"}),
    (r"^.：$", {"equip_slot": "compare"}),
    (r"^ぶき[１２３]$", {"message": "equip_popup"}),
    (r"^セーブデータは", {"file_info": "file_row"}),
    (r"^(時間|分)$", {"file_info": "file_time"}),
    (r"^(撃破！|逃走中)$", {"record_head": "record_status"}),
    (r"^弾数:", "battle_ammo"),
]
TEXTS = [(re.compile(p), to) for p, to in TEXTS]
FILES = {"h_item_name.json": "h_item", "t_item_name.json": "t_item", "mon_name.json": "monster", "places.json": "place",
         "itemguid.json": "help", "techguid.json": "help", "appliname.json": "skill", "attackarea.json": "area",
         "chassisskills.json": "chassis_skill"}
BATTLE, BATTLE_CODE = "battle_log", range(0x0205C000, 0x02078000)      # what the battle's own functions say


def scene_kinds():
    """{scene string id: ["message"] and/or ["choice"]}, from the statements that name it (docs/re/scene-script.md).
    A string no statement names (806: most belong to code every shop scene carries a copy of) isn't listed."""
    if CACHE.is_file():
        return json.loads(CACHE.read_text("utf-8"))
    import pys
    got = {}
    for name, sc in pys.scenes():
        for k in range(len(sc.funcs)):
            stack = []
            for _, op, arg in sc.ops(k):
                if op in pys.PUSH:
                    stack.append((op, pys.signed(arg[0])))
                    continue
                if op == 0x16 and arg[0] in (0, 4, 0x18):
                    for o, v in stack[-1:]:
                        if o == 5 and sc.string(v):
                            got.setdefault(f"{name}:{v}", set()).add("message" if arg[0] == 0 else "choice")
                stack = []
    got = {k: sorted(v) for k, v in got.items()}
    CACHE.parent.mkdir(exist_ok=True)
    CACHE.write_text(json.dumps(got), "utf-8")
    return got


def arm9_groups():
    """{offset: [group, ..] or None (stays Japanese)} of the ARM9 strings."""
    import armfn
    import textfiles
    pieces = {p.at: p for p in textfiles.arm9(armfn.A9) if p.kind in ("text", "battle")}
    starts = sorted(armfn.starts())
    starts = [s if s >= BASE else BASE + 4 * s for s in starts]
    got = {at: ["battle_log"] if p.kind == "battle" else [] for at, p in pieces.items()}
    keep = set()
    for i, word in enumerate(armfn.WORDS):
        at = word - BASE
        if at not in pieces:
            continue
        here = i * 4
        if here < armfn.CODE_END:
            func = starts[bisect.bisect_right(starts, BASE + here) - 1]
            if func in KEEP_FUNCS:
                keep.add(at)
            group = FUNCS.get(func) or (BATTLE if func in BATTLE_CODE else None)
        else:
            if any(a <= here < b for a, b in KEEP_TABLES):
                keep.add(at)
            group = next((g for a, b, g in TABLES if a <= here < b), None)
        if at in keep or at in COMPARED:
            continue
        text = pieces[at].raw.decode("cp932")
        for pattern, to in TEXTS if pieces[at].kind == "text" else ():
            if pattern.search(text):
                new = to if isinstance(to, str) else to.get(group)
                if new:
                    group = new
                    break
        if pieces[at].kind == "text" and group and group not in got[at]:
            got[at].append(group)
        elif pieces[at].kind == "battle" and b"/" in pieces[at].raw:           # rounds left: [shots:..]/[count:..]
            got[at] = ["battle_ammo"]
    for at in textfiles.FIXED:
        got[at] = ["equip_slot"]
    return {at: None if at in keep or at in COMPARED else groups for at, groups in got.items()}


def groups(docs):
    """{string id: [group, ..]}; a string that stays Japanese has none, one no box is known for has "?"."""
    kinds, arm9, out, named = scene_kinds(), arm9_groups(), {}, {}
    for name, doc in docs.items():
        for e in doc["entries"] if name.startswith("scenes/") else ():
            named.setdefault(e["jp"], []).extend(kinds.get(e["id"], ()))
    for name, doc in docs.items():
        for e in doc["entries"]:
            sid = e["id"]
            if name == "banner.json":
                out[sid] = ["banner"]
            elif name.startswith("scenes/"):
                # no statement names it: as the same text elsewhere; else a short word without punctuation is a choice
                # or goes into another line
                guess = "message" if re.search("[$。！？「…]", e["jp"]) else "choice"
                out[sid] = kinds.get(sid) or sorted(set(named[e["jp"]]), reverse=True)[:1] or [guess]
            elif name == "arm9.json":
                got = arm9.get(int(sid[5:], 16), [])
                out[sid] = [] if got is None else got or ["?"]
            else:
                out[sid] = [FILES.get(name, "script_line")]
    return out


def main():
    import script
    docs = script.load()
    where = groups(docs)
    if "--count" in sys.argv:
        count = {}
        for sid, gs in where.items():
            for g in gs or ["(stays)"]:
                count.setdefault(g, []).append(sid)
        for g, ids in sorted(count.items()):
            print(f"{g:16}{len(ids):6}  {' '.join(ids[:4])}")
        return
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build" / "text.tsv"
    rows = []
    flat = lambda s: s.replace("\n", "\\n").replace("\t", " ")  # noqa: E731
    for doc in docs.values():
        for e in doc["entries"]:
            for n, g in enumerate(where[e["id"]]):
                if g == "banner":           # the DS menu draws it, not the game: tools/textfit.py checks it
                    continue
                rows.append("\t".join((e["id"] + (f"#{n + 1}" if n else ""), g, flat(e["jp"]), flat(e["en"]))) + "\n")
    out.parent.mkdir(exist_ok=True)
    out.write_text("".join(rows), "utf-8", newline="\n")
    print(out, len(rows), "rows,", sum(not g for g in where.values()), "strings stay as they are")


if __name__ == "__main__":
    main()
