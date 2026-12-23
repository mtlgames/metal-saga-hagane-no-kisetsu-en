"""scenes.py: the debug tool's scene list. Writes scene_list.lua (what warp.lua does) and scenes.tsv (what
scene_states.py checks); tests/test_debug.py checks both are current.

  python -X utf8 tools/debug/scenes.py            write both files
  python -X utf8 tools/debug/scenes.py --check    exit 1 when either is stale

A scene: room = scene file to stand in; at = word of its main script to start from (tools/pys.py numbers); code = script
words to run instead; screen = screen request to leave in the script machine (15: name the vehicle one sits in); vars = script
variables set first; mode = main-loop mode when there is no room; full = three-person party, vehicles, items and gold;
ride = vehicle number to sit in; damage = points of that vehicle's parts, below 0 broken; keys = touches, "FRAMES SPEC;..".
Proof (each checked every frame by warp.lua, all must hold at the last frame): the main-loop mode, the room, and one of
  file   a file matching this Lua pattern was opened after the script or warp started
  wait   the main script is waiting on this kind of input (WAITS below)
  paused the room's script step has stopped: a menu is open on top
  room   nothing else given: the room's script has run for a second
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parents[0]))
import pys  # noqa: E402

FLAG = 0x023F9420           # stub.py BOX + 0x20: the proof byte
FRAMES = 1200
AREAS = {
    "d00made": 1, "d01chij": 2, "d02redb": 3, "t00suto": 4, "t01deki": 5, "t02toro": 6, "t03fura": 7, "t04sabu": 8,
    "t06kuat": 10, "t08sant": 12, "d03osen": 13, "d04inun": 14, "d05biru": 15, "d07umin": 17, "d08roke": 23,
    "d09seki": 24, "d10ibun": 25, "d11mute": 26, "d12ohro": 27, "d13heru": 28, "d15furi": 30, "d16deru": 31,
    "d17last": 32, "h00nohj": 33, "h01oasi": 34, "h02raku": 35, "h03baro": 36, "h04tens": 37, "h05tets": 38,
    "h06mabo": 39, "h07ssmi": 40, "h08kohj": 41, "h09ariz": 42, "h10tore": 49, "h11taki": 50, "h12kira": 51,
    "h13teik": 52, "e00elev": 53}
WAITS = {"message": 0, "choice": 2, "list": 9, "number": 10}
END = 0x1C
TAP = "6 t128,176;"         # on a message: next page
MENU = "150 -;6 t16,8;60 -;"
HALL = "t00suto09"          # a room that gives control at once
SCENES = {}


def add(name, **kw):
    assert name not in SCENES, name
    SCENES[name] = kw


def stmt(op, *args):
    """Script words: push the arguments, run statement `op`, end."""
    return [w for a in args for w in (5, a)] + [0x16, op, END]


def flow():
    add("title", mode=0, file="title/title_d", frames=900)
    add("file_select", mode=1, frames=900)
    add("opening", room="t00suto00", frames=2400)
    add("name_entry", mode=6, file="name/nme_bg", frames=900)
    for k, x in (("lower", 60), ("hiragana", 91), ("katakana", 122)):
        add("name_entry_" + k, mode=6, file="name/nme_bg", keys=f"60 -;6 t{x},79;60 -", frames=900)
    add("save_list", mode=8, frames=900)
    add("world_map", mode=4, room="d00made00", proof_mode=4, file="world/fld", frames=900)
    add("world_map_menu", mode=4, room="d00made00", full=True, proof_mode=4, file="world/fld", keys="90 -;6 t16,8;60 -", frames=900)
    add("world_map_tank", mode=4, room="d00made00", full=True, ride=1, proof_mode=4, file="world/fld", frames=900)
    # the world map's own script (world00.pys): story talks, the sea route, the raft breaking up, the bounty warning
    for tag, at in (("jessie", 327), ("depart", 495), ("mother", 591), ("tania", 655), ("tania_end", 726), ("raft_leoni", 1463),
                    ("raft_meg", 1487), ("raft_marion", 1511), ("raft_surge", 1535), ("raft_lost", 1551), ("wanted", 1927)):
        add("world_event_" + tag, mode=4, room="d00made00", proof_mode=4, at=at, full=True,
            wait="choice" if tag == "jessie" else "message")
    add("credits_plain", mode=9, file="ending/ending", frames=1500)
    add("credits_main", mode=10, file="ending/ending", frames=1500)
    add("event_ending_tania", room="t03fura04", at=2029, wait="message", frames=1200)
    add("event_ending_finale", room="h00nohj01", at=9406, wait="message", frames=1200)


def menus():
    rows = (("items", 36), ("equip", 61), ("skills", 85), ("status", 110), ("record", 133), ("ride", 157), ("help", 181))
    for ride in (0, 1):
        tag, base = ("menu_tank", {"ride": 1}) if ride else ("menu", {})
        add(tag, room=HALL, full=True, keys=MENU, paused=True, **base)
        for name, y in rows:
            add(f"{tag}_{name}", room=HALL, full=True, paused=True, keys=MENU + f"30 -;6 t32,{y};60 -", **base)


    for tag, who in (("meg", 4), ("surge", 6)):
        add("menu_skills_" + tag, room=HALL, party=[who], paused=True, keys=MENU + "30 -;6 t32,85;60 -;6 t186,8;90 -")
    # comparing armour before putting it on: the bag's equipment tab, tap, tap again, "equip"
    add("menu_armour", room=HALL, items=[82, 115], paused=True,
        keys=MENU + "30 -;6 t32,36;60 -;6 t58,8;60 -;6 t90,43;60 -;6 t90,43;60 -;6 t128,115;90 -")
    # bounties: flag 0x1A4 + n = poster seen (still at large), 0x244 + n = defeated
    add("menu_record_wanted", room=HALL, full=True, paused=True, flags=[0x1A4, 0x1A5, 0x1A6, 0x1AB, 0x244, 0x24B],
        keys=MENU + "30 -;6 t32,133;60 -")
    # items that open a screen of their own (the bag's second row: the first is a capsule): tap, tap again, "use"
    use = MENU + "30 -;6 t32,36;60 -;6 t90,59;60 -;6 t90,59;60 -;6 t128,115;200 -"
    add("satellite_room", room="d02redb06", items=[0xCC], keys=use, paused=True)
    add("satellite_world", mode=4, room="d00made00", items=[0xCC], proof_mode=4, file="bsctrler/", keys=use.replace("150 -", "90 -", 1), frames=1300)


def screens():
    # three messages without a wait between them join in the window (strings 1-3 of the room): the engine must stop by itself
    add("message_joined", room=HALL, code=[5, 1, 0x16, 0, 5, 2, 0x16, 0, 5, 3, 0x16, 0, 8, 0, END], wait="message")
    # the same, but each comes when the one before is typed, the last while the window waits for a touch
    add("message_late", room=HALL, wait="message",
        code=[5, 1, 0x16, 0, 5, 150, 8, 5, 5, 2, 0x16, 0, 5, 60, 8, 5, 5, 3, 0x16, 0, 8, 0, END])
    # pictures with text: opening credits and text, "next day", the ending's password, "To be continued" (h00nohj01, t03fura04)
    for n in (*range(100, 110), *range(260, 269), *range(270, 274)):
        add(f"picture_{n}", room=HALL, code=stmt(2, 1, n // 10, n % 10, 128), file=f"bst_{n}")
    add("name_vehicle",room="t06kuat03", full=True, ride=1, code=[END], screen=15, file="name/nme_")
    for n in (*range(1, 15), 18, 19, 20, 21, 22, 23, 27, 28, 29, 33, 34, 35, 36, 37, 42, 43, 44):
        add(f"vending_{n:02}", room=HALL, full=True, code=stmt(0x0F, n), file="vendor/bg")
    for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 14, 16, 17):
        add(f"computer_{n:02}", room="d08roke01", code=stmt(0x32, n), file="system/computer")
    for n in (*range(1, 12), *range(13, 21)):
        add(f"poster_{n:02}", room=HALL, code=stmt(0x46, n), file="poster/")
    for n in range(1, 12):
        add(f"jukebox_{n:02}", room=HALL, code=stmt(0x47, n), file="jukebox/")
    add("shooting_game", room=HALL, full=True, code=stmt(0x33, 250), file="minigame/mg_bang")
    add("slot_machine", room=HALL, full=True, code=stmt(0x34, 500), file="minigame/mg_slot")


def shops():
    add("shop_list", room="d02redb00", at=2190, vars={0x10: 51}, full=True, wait="list")
    add("shop_bye", room="d02redb00", at=2211, full=True, wait="message")
    add("shop_equip_who", room="d15furi01", at=206,vars={1: 1}, full=True, wait="choice")
    add("shop_equip_where", room="d15furi01", at=299, vars={1: 1, 2: 1}, full=True, wait="choice")
    add("shop_buy_count", room="d15furi01", at=393, vars={1: 1}, full=True, wait="number")
    add("shop_sell_count", room="d15furi01", at=623, vars={1: 1}, full=True, wait="number")
    add("shop_tank_list", room="d15furi02", at=402, vars={5: 38}, full=True, ride=1, wait="list")
    add("shop_tank_sell", room="d15furi02", at=663, full=True, ride=1, keys="60 -;" + TAP + "60 -")
    add("bar_drinks", room="d15furi06", at=1318, vars={0x10: 1}, full=True, wait="choice")
    add("bar_who", room="d15furi06", at=1394, full=True, wait="choice")
    add("inn", room="t00suto09", at=3259, full=True, wait="message")
    add("haggle", room="h03baro00", at=646, full=True, keys="60 -;" + TAP + "60 -", wait="number")
    add("restaurant_count", room="h11taki01", at=905, full=True, keys="60 -;" + TAP + "60 -", wait="number")
    add("repair_list", room="d15furi02", at=3275, full=True, ride=1, wait="list")
    add("repair_broken", room="d15furi02", at=3275, full=True, ride=1, damage=[1, -20, -45, -75, -100], wait="list")
    add("ammo_worn", room="d15furi02", at=1680, full=True, ride=1, damage=[1] * 5, wait="list")   # "Durability/Ammo"
    add("ammo_list",room="d15furi02", at=1680, full=True, ride=1, wait="list")
    add("ammo_count", room="d15furi02", at=2616, full=True, ride=1, wait="number")
    add("tank_design",room="t06kuat03", at=1981, full=True, ride=1, keys="60 -;" + TAP + "120 -")
    add("boat_hint", room="d01chij00", at=743, full=True, wait="message")
    add("rental_tanks",room="d15furi06", at=1843, full=True, file="cmd/tnk_shp")
    add("key_item", room="d13heru05", at=563, full=True, keys="60 -;" + TAP + "60 -", paused=True)
    add("save_doctor", room="d15furi03", at=360, full=True, wait="message")
    add("save_choose", room="d15furi03", at=370, full=True, keys="60 -;" + TAP + "120 -")
    add("chassis_work", room="t03fura08", at=6612, vars={0x10: 1}, full=True, ride=1)
    add("weapon_work", room="t06kuat02", at=1845, full=True, ride=1, keys="60 -;" + TAP + "60 -;" + TAP + "60 -")
    add("engine_work", room="t02toro06", at=3572, full=True, ride=1, keys="60 -;" + TAP + "60 -;" + TAP + "60 -")
    # statement 0x11 names the item for $i: with none chosen the game reads memory before its name table
    add("storage_count", room="t00suto09", code=[5, 1, 0x16, 0x11], at=3409, vars={0x10: 1}, full=True, wait="number")
    add("storage_take", room="t00suto09", at=3885, full=True, wait="list")
    add("storage_tank", room="t00suto09", at=3684, full=True, ride=1, keys="60 -;" + TAP + "60 -")
    add("oden_gun_parts", room="t06kuat03", at=1584, full=True, ride=1, flags=list(range(0x11E, 0x12E)),   # with every part
        keys="200 -;" + TAP + "120 -;" + TAP + "120 -")
    add("oden_gun", room="t06kuat03", at=1584, full=True, ride=1, keys="200 -;" + TAP + "120 -;" + TAP + "120 -")


def battles():
    used = {}
    for name, sc in SCRIPTS.items():
        for i, op, arg in sc.ops(0):
            if op == pys.PUSH[1]:
                last = arg[0]
            elif op == 0x16 and arg[0] == 7:
                used.setdefault(last, name)
    for n in sorted(used):
        add(f"battle_{n:03}", room=HALL, full=True, code=stmt(7, n), file="combat/", frames=1300)
    base = {"room": HALL, "full": True, "code": stmt(7, 5), "file": "combat/"}
    menu = "430 -;6 t128,176;80 -;"
    rows = (("attack", 155, 41), ("ride", 155, 65), ("skills", 155, 90), ("items", 155, 114), ("weapon", 220, 7))
    for tag, extra in (("foot", {}), ("tank", {"ride": 1})):
        add(f"fight_{tag}", keys=menu, frames=1300, **base, **extra)
        for name, x, y in rows:
            add(f"fight_{tag}_{name}", keys=menu + f"6 t{x},{y};50 -", frames=1400, **base, **extra)
    attack = menu + "6 t155,41;50 -;6 t60,75;40 -;6 t60,75;60 -;"
    add("fight_escape", keys=menu + "6 t155,161;50 -", frames=1550, **base)
    add("fight_win", keys=attack, win=True, frames=1450, **base)
    add("fight_level_up", keys=attack + "400 -;" + "6 t128,176;100 -;" * 2, win=True, frames=2100, **base)
    add("fight_lose", keys=menu + "6 t155,138;300 -;" * 5, lose=True, frames=2000, **base)
    add("game_over", room=HALL, full=True, code=stmt(7, 5), keys=menu + "6 t155,138;300 -;" * 5,
        lose=True, leaves=True, wait="message", frames=3000)


def rooms():
    for name in SCRIPTS:
        if name[:7] in AREAS:
            add("room_" + name, room=name)


SCRIPTS = dict(pys.scenes())
for part in (flow, menus, screens, shops, battles, rooms):
    part()


def lua(v):
    if isinstance(v, bool):
        return str(v).lower()
    if isinstance(v, str):
        return f'"{v}"'
    if isinstance(v, dict):
        return "{ " + ", ".join(f"[{k}] = {lua(x)}" for k, x in v.items()) + " }"
    if isinstance(v, (list, tuple)):
        return "{ " + ", ".join(map(lua, v)) + " }"
    return str(v)


def render():
    out = ["-- Generated by tools/debug/scenes.py: do not edit.", "local scenes = {}"]
    tsv = ["# Generated by tools/debug/scenes.py: do not edit. scene, proof byte (warp.lua) = 1, frames"]
    for name, kw in SCENES.items():
        kw = {k: WAITS[v] if k == "wait" else v for k, v in kw.items()}
        frames = kw.pop("frames", FRAMES)
        out.append(f"scenes.{name} = {{ " + ", ".join(f"{k} = {lua(v)}" for k, v in kw.items()) + " }")
        tsv.append(f"{name}\t{FLAG:08X}=01\t{frames}")
    out += ["local areas = { " + ", ".join(f"{k} = {v}" for k, v in AREAS.items()) + " }",
            "return { areas = areas, scenes = scenes, items = { 1, 2, 3, 20, 60, 100, 140, 180, 220, 260, 300, 340 } }", ""]
    return {HERE / "scene_list.lua": "\n".join(out), HERE / "scenes.tsv": "\n".join(tsv) + "\n"}


if __name__ == "__main__":
    stale = [p.name for p, text in render().items() if not p.exists() or p.read_text(encoding="utf-8") != text]
    if "--check" in sys.argv:
        sys.exit(f"stale: {', '.join(stale)}: run tools/debug/scenes.py" if stale else 0)
    for p, text in render().items():
        p.write_text(text, encoding="utf-8", newline="\n")
    print(len(SCENES), "scenes")
