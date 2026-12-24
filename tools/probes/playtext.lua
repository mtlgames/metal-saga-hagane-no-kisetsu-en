-- Human QA: the strings the game shows while someone plays, for the skill's humanqa.py --hook. Reads only, writes no memory.
-- SAID <hex bytes>    0x0207AE90 expand_string(window, out, text): script and message text before its $ codes are filled in
-- DRAWN <hex bytes>   0x02030BFC draw_string(font, canvas, text, align): labels, names, menus
-- tools/playtext.py:convert turns these lines into the numbers of build/strings.tsv.
local seen = {}
local function log(kind, at)
  local out = {}
  for i = 0, 1023 do
    local b = memory.readbyte(at + i)
    if b == 0 then break end
    out[#out + 1] = string.format("%02X", b)
  end
  if #out == 0 then return end
  local line = kind .. " " .. table.concat(out)
  if L.event then L.event(line)             -- humanqa.py: every time, so that a report has the newest frame
  elseif not seen[line] then seen[line] = true; L.log(line) end
end
L.on_exec(0x0207AE90, function() log("SAID", memory.getregister("arm9.r2")) end)
L.on_exec(0x02030BFC, function() log("DRAWN", memory.getregister("arm9.r2")) end)
