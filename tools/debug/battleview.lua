-- Battle-log viewer, Lua half (tools/debug/viewer.py --box battle starts it after warp.lua, in the scene fight_foot): the script
-- keeps the fight going, and every message of the log is swapped for the next string of BLOCK before the game counts its lines, with
-- arguments of the right kind. The weapon bar and the prompts use the same function but fill nothing in (+0x600 = 0): they stay.
-- BLOCK returns { { id = "..", addr = "HEX", hex = "bytes" }, .. }. PAGES=1: a shot of each, once it is typed (s<row>_1.png).
-- V_MONSTER, V_ITEM, V_SKILL: the names to fill in. V_RIDE=1 in the scene fight_tank (a vehicle's weapon needs one).
-- Log: "TEXT <addr>" (textcover.py) and "SHOWN id", then "DONE n".
--   0x0209EEB4 expand(message, log, 1 = only count the lines): message +0x5FC text, +0x604 list of arguments (docs/re/text.md)

local ROWS = dofile(BLOCK)
local rl, wl = memory.readdword, memory.writedword
local RING, SLOTS, SIZE = 0x023FC800, 8, 0x100     -- free RAM behind the stub's file ring
-- on foot everyone defends; in a vehicle: attack, the first enemy, yes
local TOUCH = V_RIDE and { "t155,41", "t60,75", "t60,75" } or { "t155,138" }

local taken, shown, queue, mine = 0, 0, {}, {}

local function place(message)
  taken = taken + 1
  local row, at = ROWS[taken], RING + SIZE * (taken % SLOTS)
  local bytes = {}
  for b in row.hex:gmatch("%x%x") do bytes[#bytes + 1] = tonumber(b, 16) end
  if #bytes + 2 > SIZE then L.fail("battleview: too long: " .. row.id) end
  for i, b in ipairs(bytes) do memory.writebyte(at + i - 1, b) end
  for i = 0, 1 do memory.writebyte(at + #bytes + i, 0) end
  local i, args = 1, 0
  local function give(v) wl(message + 0x604 + 4 * args, v); args = args + 1 end
  while i <= #bytes do
    local c, n = bytes[i], bytes[i + 1]
    if c == 1 then give(V_MONSTER or 1)
    elseif c == 2 then give(0)                     -- the hero
    elseif c == 3 then give(5)                     -- the first enemy
    elseif c == 4 then give(1)
    elseif c == 7 then give(V_ITEM or 1)
    elseif c == 8 or c == 9 or c == 11 then give(0); i = i + 1
    elseif c == 12 then if n == 255 then give(V_SKILL or 1) end; i = i + 1
    elseif c == 255 then give(99999); i = i + 1
    elseif c > 12 then while bytes[i] and bytes[i] ~= 0 do i = i + 1 end end
    i = i + 1
  end
  wl(message + 0x5FC, at)
  mine[at] = taken
  row.typed = #bytes + 19 * args + 4               -- it types a letter a frame, and may scroll soon after
end

L.on_exec(0x0209EEB4, function()
  local message = memory.getregister("arm9.r0")
  local at = rl(message + 0x5FC)
  local ours = at >= RING and at < RING + SIZE * SLOTS
  if not ours and taken < #ROWS and rl(message + 0x600) > 0 then     -- it has arguments: a line of the log, no bar
    place(message)
    at, ours = rl(message + 0x5FC), true
  end
  if ours and memory.getregister("arm9.r2") == 0 then
    for a in ROWS[mine[at]].addr:gmatch("%x+") do L.log("TEXT " .. a) end
    queue[#queue + 1] = { row = mine[at], due = L.frame + ROWS[mine[at]].typed }
  end
end)

L.on_frame(function(n)
  if n > 900 and L.route_done() then
    for _, t in ipairs(TOUCH) do L.press(t, 6); L.press("-", 34) end
  end
  if queue[1] and n >= queue[1].due then
    local row = table.remove(queue, 1).row
    if PAGES then L.shot(string.format("s%05d_1.png", row)) end
    L.log("SHOWN " .. ROWS[row].id .. " pages 1")
    shown = shown + 1
    if shown >= #ROWS then L.log("DONE " .. shown); L.finish(0) end
  end
end)
