-- String viewer, Lua half (tools/debug/viewer.py starts it after warp.lua): shows each string of BLOCK in the game's own
-- dialogue box through the scene script's message statement, going on at every stop.
-- BLOCK is a Lua file returning { { id = "path:0xOFF", addr = "HEX [HEX..]", hex = "bytes" }, .. }. PAGES=1 saves a shot of each page.
-- CHOICES=1: each string is a list of answers instead, shown by the choice statement over a short question; the last one is touched.
-- Log: "TEXT <addr>" (tools read by textcover.py) and "SHOWN id pages N", or "STUCK id" when a string never ends.

local S = dofile(ROOT .. "tools/debug/stub.lua")
local ROWS = dofile(BLOCK)
local rb, rl, wl = memory.readbyte, memory.readdword, memory.writedword
local WINDOW = 0x0216CE58                  -- -> window: +2 state (3 = waiting for a touch), +0x20 read, +0x24 write
local TABLE, TEXT = 0x023FC800, 0x023FC810 -- free RAM behind the stub's file ring
local LIMIT = 1800                         -- frames one page may take
local QUESTION, NAME = TABLE + 0x700, TABLE + 0x740    -- CHOICES: "What now?"; the text `$S` shows, a made-up long place name

local row, state, since, pages, ready = 0, "boot", 0, 0, 0

local function put(at, hex)
  for b in hex:gmatch("%x%x") do memory.writebyte(at, tonumber(b, 16)); at = at + 1 end
  memory.writebyte(at, 0)
end

local function show(ctx, r)
  put(TEXT, r.hex)
  wl(TABLE, TEXT)
  wl(ctx + 0x10, TABLE)
  -- message(string 1); wait for it; close the window; end
  local code = { 5, 1, 0x16, 0, 8, 0, 0x16, 1, 0x1C }
  if CHOICES then
    put(QUESTION, "57686174A06E6F773F")
    wl(TABLE + 4, QUESTION)
    -- message(string 2); wait; choice(string 1); wait for a touch; close the choice; close the window; end
    code = { 5, 2, 0x16, 0, 8, 0, 5, 1, 0x16, 4, 8, 2, 0x16, 5, 0x16, 1, 0x1C }
  end
  local win = rl(WINDOW)                   -- what the `$` codes show: +0x18 a number (item, vehicle, amount), +0x1C a text ($S)
  put(NAME, "426F6E656D656179617264A057617374656C616E64")
  wl(win + 0x18, r.value or 1)
  wl(win + 0x1C, NAME)
  for i, w in ipairs(code) do wl(S.code + 4 * (i - 1), w) end
  wl(S.box + 12, S.code)
end

local function shown(r)
  for a in r.addr:gmatch("%x+") do L.log("TEXT " .. a) end
end

L.on_frame(function(n)
  if state == "boot" then
    ready = rb(S.box + 32) == 1 and ready + 1 or 0
    if ready < 60 then return end
    state, since = "next", n
  end
  local ctx = rl(S.box + 8)
  local win, frame0 = rl(WINDOW), rl(ctx + 0x28)
  if state == "next" then
    row = row + 1
    if row > #ROWS then L.log("DONE " .. #ROWS); L.finish(0) end
    show(ctx, ROWS[row])
    state, since, pages = "taken", n, 0
  elseif state == "taken" then             -- the script step has picked the code up
    if rl(S.box + 12) == 0 then state = "page" end
  elseif state == "page" then
    local choosing = CHOICES and rl(frame0 + 4) == 3 and rl(frame0 + 8) == 2
    if rb(win + 2) == 3 or choosing then
      local pc = rl(frame0)
      if pc < S.code or pc > S.code + 80 then
        L.log("STUCK " .. ROWS[row].id .. " another script took over")
        L.finish(3)
      end
      if not CHOICES or choosing then
        pages = pages + 1
        if pages == 1 then shown(ROWS[row]) end
      end
      state, since = choosing and "choice" or "settle", n
    elseif rl(frame0 + 4) == 4 then
      L.log("SHOWN " .. ROWS[row].id .. " pages " .. pages)
      state = "next"
    end
  elseif state == "choice" then
    if n == since + 20 then
      if PAGES then L.shot(string.format("s%05d_%d.png", row, pages)) end
      L.press("t240,124", 6)               -- the last answer: the box stands on the dialogue window, at the right
      L.press("-", 6)
    elseif rl(frame0 + 8) ~= 2 or rl(frame0 + 4) ~= 3 then
      state, since = "page", n
    end
  elseif state == "settle" and n >= since + 2 then
    if PAGES and not CHOICES then L.shot(string.format("s%05d_%d.png", row, pages)) end
    -- what the window does on a touch (0x0207B30C). A real touch would outlive the box and move the party.
    memory.writebyte(win + 2, 1)
    wl(win + 0x20, rl(win + 0x20) + 1)
    state, since = "page", n
  end
  if n > since + LIMIT then
    L.log("STUCK " .. ROWS[row].id .. " in " .. state .. " window " .. rb(win + 2) .. " script " .. rl(frame0 + 4))
    L.finish(3)
  end
end)
