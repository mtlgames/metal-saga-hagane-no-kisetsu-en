-- Log each distinct string the game's text routines get, with its RAM address and the calling address:
--   emu.py ROM --out DIR --debugger --route R --script tools/probes/drawlog.lua
-- TEXT <address> f<frame> draw|expand <caller> <x>,<y> <hex bytes>     (docs/re/text.md: draw_string, expand_string)
-- draw   0x02030BFC draw_string(font, canvas, text, align): canvas s16 x at +8, y at +10
-- expand 0x0207AE90 expand_string(window, out, text): script and message text before its $ codes are filled in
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
  log("draw", memory.getregister("arm9.r2"), memory.readwordsigned(canvas + 8), memory.readwordsigned(canvas + 10))
end)
L.on_exec(0x0207AE90, function() log("expand", memory.getregister("arm9.r2"), 0, 0) end)
