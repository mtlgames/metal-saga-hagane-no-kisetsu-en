-- Cheats for a playtest session (play.py --script tools/debug/cheat.lua, set up by tools/debug/chapters.py). Unlike warp.lua it moves nobody.
-- --var: GOD=1 (the party's HP stays full), WIN=1 (enemies fight at 1 HP), NOENC=1 (no random encounters in rooms). Addresses: docs/re/scene-script.md.

local r16, r32, w32 = memory.readword, memory.readdword, memory.writedword
local PEOPLE, PERSON = 0x02165070 + 0x30, 0x6C
local UNITS, UNIT = 0x0216CF70, 0xA8

L.on_frame(function()
  if NOENC and r32(0x02042750) ~= 0xEA00000E and r32(0x02042750) ~= 0 then w32(0x02042750, 0xEA00000E) end
  local units = r32(UNITS)
  -- outside a battle the pointer is stale: the hero's max HP must match
  local fight = units >= 0x02180000 and units < 0x023F0000 and r32(units + 0xC) == r16(PEOPLE + 0x32)
  if GOD then
    for i = 0, 6 do
      local p = PEOPLE + PERSON * i
      memory.writeword(p + 0x30, r16(p + 0x32))
    end
  end
  for i = 0, fight and 16 or -1 do
    local hp = units + UNIT * i + 0x10
    local now, max = r32(hp), r32(hp - 4)
    if i < 5 and GOD and max > 0 and now > 0 then w32(hp, 30000) end
    if i >= 5 and WIN and now > 1 then w32(hp, 1) end
  end
end)
