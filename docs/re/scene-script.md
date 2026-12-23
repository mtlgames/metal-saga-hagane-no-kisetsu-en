# Main loop, saves and the scene script

Addresses: ARM9 RAM. "Verified" = the debug tool depends on it and `tools/debug/regen.py` passes. The rest is read from
code (**guess** where marked).

## Main loop (verified)

0x020A0C28: title 0x02036684 (called at 0x020A0C38) returns a mode, then `mode = dispatch(mode)` (0x0203626C, called at
0x020A0C44) until it is 0 or less. Modes (table 0x020D4918, 1-based):

| 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|
| file select | vending machine | battle 0x020726A4 | world map 0x0204AB60 | room 0x02041D8C | name entry | new game 0x0203458C, then 6 | save screen | plain credits | main ending, then the clear save |

Leaving a room for area 255 rolls the credits: room 0 -> mode 9 (`t03fura04`, marrying Tania), else mode 10 (`h00nohj01`).
0x02030334 `load_file(path, size out)` is the only way the game opens a file.

## Save data in RAM (verified): 0x02165070, size 0x3554, pointer at 0x020D4830

- +8 play time, +0xC gold, +0x10 s16 area, +0x12 room, +0x13 door, +0x14/+0x18 position, +0x1C three pointers to the party's
  people, +0x28 pointer to the vehicle being driven.
- +0x30 people, 7 x 0x6C: hero, Jessie, Pochi, Leoni, Meg, Marion, Surge. +0 name (11 bytes with NUL), +0x29 condition,
  +0x2B level, +0x2C experience, +0x30 HP, +0x32 max HP.
- +0x324 vehicles, 11 x 0x15C (the last is the rental): +4 name (16 bytes), +0x14 area (9 = not found yet), +0x16 room.
- +0x121A number of items, +0x171C the bag: 0xD8 pairs of s16 item, s16 count (items below 203).
- +0x33D4 story flags, 1 bit each (set: 0x0209ED98(flag, on)); +0x34D4 scratch flags (0x0209ECFC).
- 0x0209DEB8(item) adds an item.
- The party is the hero, one human companion and the dog: with a second human in it the game shows the last one twice
  (seen with 5 combinations).

Area numbers are the index in the table at 0x020D75A8 plus 1 (`AREAS` in `tools/debug/scenes.py`); a room's file is
`/map/dungeon/<area name><room, 2 digits>.pys`. Area 53 is the elevator. The world map runs `world00.pys`, which has story
talk of its own.

## Save file (verified; fields in `tools/debug/save_layout.json`)

64 KB: header 0x20 ("SDSM"), three slots of 0x3020, quick-save marks at 0x9080. A slot is the RAM copy from +8 packed at
offset RAM - 0x14 (story flags at 0x2F1C), then CRC-32 (the zlib one) of the first 0x301C bytes at 0x301C.
Loader 0x02035914, writer 0x02035144.

## Script machine (verified by `tools/pys.py --check` on all 291 files, and by the scenes)

One step a frame: 0x020569A4(ctx). ctx: +0 function table, +0x10 string table (pointers, ids start at 1), +0x28 frames of
0x10 bytes (+0 pc, +4 state: 1/2 run, 3 wait, 4 end, +8 what it waits for), +0x74/+0x78 screen request and its argument.
Code is 32-bit words on a stack machine; `tools/pys.py SCENE` prints it.

- 5 pushes a number, 2 jumps, 3 jumps if zero, 1 calls, 0x1C ends, 0x29 sets a variable, 0xA warps (area, room, door), 0xD
  gold, 0xE item, 0x18 story flag, 0x17 reads a value.
- 8 waits: 0 message, 2 choice, 5 frames, 9 list, 0xA number entry.
- Screen request 15 names a vehicle (read at 0x020422F8). The next script step clears it, so `warp.lua` writes it right there.
- A vehicle's parts: record + 0x30 + 12 x part: +2 id, +4 points (0 and below: damaged to scrap), +10 shells.
- 0x16 runs a statement: 0 message, 1 close the box, 2 portrait or picture (`bst_NNd`; slot, NN, d, x), 0x11 sets the item of `$i`, 4 and 0x18 choice, 7 battle (group), 0xF vending machine,
  0x19 shop list, 0x1B-0x1D equip who / where / how many, 0x1F pick an item, 0x20 how many to sell, 0x21 vehicle parts,
  0x24-0x25 bar, 0x26 save slot, 0x28 repair, 0x29 ammo, 0x32 computer, 0x33 shooting game, 0x34 slot machine, 0x38 tank
  rental, 0x3F/0x41/0x43 chassis / weapon / engine work, 0x44 tank design, 0x46 poster, 0x47 jukebox, 0x48 storage, 0x4D oden gun.

## Message window (verified by the string viewer)

Pointer at 0x0216CE58 (0 until a room or the world map is entered). +2 state (3 = waiting for a touch), +0x20 read pointer,
+0x24 write pointer; equal = all drawn. A touch sets the state to 1 and moves the read pointer on by 1 (0x0207B30C).

## Battle units (verified: god mode, win, lose)

[0x0216CF70] -> 18 x 0xA8: +0xC max HP, +0x10 HP. 0-2 the party on foot, 5-16 enemies. The pointer is stale outside battles.
Room encounters: the roll ends in `ble` at 0x02042750. The world map rolls its own; not found. 0x02095668 = is anyone in
the party still standing; if not, Dr. Minchi's lab, which is this game's game over.

## Free RAM

0x023F8FCC, 0x6834 bytes, is zero at the title and in rooms, and the debug tool lives there (0x023F9000-0x023FCFFF) through
538 scenes without trouble. **Guess:** the game never uses it.
