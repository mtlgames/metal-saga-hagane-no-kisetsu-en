-- Log each distinct string the game's text routines get, with its RAM address and the calling address:
--   emu.py ROM --out DIR --debugger --route R --script tools/probes/drawlog.lua
-- TEXT <address> f<frame> draw<align>|expand <caller> <x>,<y> <hex bytes>     (docs/re/text.md: draw_string, expand_string)
-- draw   0x02030BFC draw_string(font, canvas, text, align): canvas s16 x at +8, y at +10; align 0 left, 1 centre, 2 right of x
-- expand 0x0207AE90 expand_string(window, out, text): script and message text before its $ codes are filled in
-- PEN DEAD f<frame>: the ARM7 stopped reading the touch screen, and nothing starts it again (docs/re/engine.md, "Touch"). The word it
-- writes several times a frame is cleared here every frame; tour.py fails the scene
local dead = 0
L.on_frame(function(n)
  if n < 300 or dead < 0 then return end
  dead = memory.readword(0x027FFFAC) == 0x1234 and dead + 1 or 0
  if dead == 60 then L.log("PEN DEAD f" .. n - 59); dead = -1 end      -- a battle's loading stops it for a moment
  memory.writeword(0x027FFFAC, 0x1234)
end)

local seen = {}
local function bytes(at)
  local out = {}
  for i = 0, 1023 do
    local b = memory.readbyte(at + i)
    if b == 0 then break end
    out[#out + 1] = string.format("%02X", b)
  end
  return table.concat(out)
end
local function log(kind, at, x, y)
  local hex, from = bytes(at), memory.getregister("arm9.r14")
  local key = kind .. hex .. from
  if hex == "" or seen[key] then return end
  seen[key] = true
  L.log(string.format("TEXT %07X f%d %s %07X %d,%d %s", at, L.frame, kind, from, x, y, hex))
end
L.on_exec(0x02030BFC, function()
  local canvas = memory.getregister("arm9.r1")
  log("draw" .. memory.getregister("arm9.r3"), memory.getregister("arm9.r2"),memory.readwordsigned(canvas + 8), memory.readwordsigned(canvas + 10))
end)
-- typed  0x02030850 draw_char(font, canvas, text) called by a typewriter: TYPE f<frame> <caller> <x>,<y> <first two bytes>
L.on_exec(0x02030850, function()
  local from = memory.getregister("arm9.r14")
  if from >= 0x02030498 and from < 0x02030D3C then return end      -- draw_string's own
  local at, canvas = memory.getregister("arm9.r2"), memory.getregister("arm9.r1")
  local pair = string.format("%02X%02X", memory.readbyte(at), memory.readbyte(at + 1))
  local x, y = memory.readwordsigned(canvas + 8), memory.readwordsigned(canvas + 10)
  local key = at .. pair .. from .. "," .. x .. "," .. y
  if seen[key] then return end
  seen[key] = true
  L.log(string.format("TYPE f%d %07X %d,%d %s", L.frame, from, x, y, pair))
end)
L.on_exec(0x0207AE90, function() log("expand", memory.getregister("arm9.r2"), 0, 0) end)
