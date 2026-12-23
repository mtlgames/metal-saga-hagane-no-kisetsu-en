-- Debug warp: a cold boot straight to any room, menu, shop, battle, minigame or ending (docs/re/debug-tool.md).
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='shop_weapons'" --frames 1200 --sheet
-- SCENE is a name in tools/debug/scene_list.lua, or a scene file ("t00suto09"), optionally with a start word in its
-- main script ("t00suto09:914", the word numbers tools/pys.py prints).
-- Other --var: GOD=1 (HP refilled every frame), WIN=1 / LOSE=1 (the enemies / the party fight at 1 HP), NOENC=1 (no random
-- encounters in rooms), COND=1 (the first three people: acid, paralysed, dead), AILMENTS={a,b,c} (the
-- labels on the upper screen, 1-8: poison, cold, fire, acid, confused, asleep, numb, dead), FLAGS={n,..} (story flags), PARTY={n,..} (companions, 1 Jesse to 6 Surge), LOOK=N (every enemy looks like monster N),RICH=1 (gold), FULL=1 (party, vehicles, items), RIDE=N (drive vehicle N), PRESS="route" (after
-- the scene's own), AUTO=1 (touch on through the script, see autoplay), WIDE=1 (the widest names, level 99, the most gold), WAIT=N (frames in the room before the script starts, default 60), LOGFILES=1 (files opened).
-- scene_states.py passes SCENE_FLAG/SCENE_VAL. The flag is the proof byte at BOX+0x20: 1 while every check below holds.
-- No ROM change: tools/debug/stub.lua is written to RAM before the title runs.

local S = dofile(ROOT .. "tools/debug/stub.lua")
local LIST = dofile(ROOT .. "tools/debug/scene_list.lua")
local r8, r16, r32, w32 = memory.readbyte, memory.readword, memory.readdword, memory.writedword
local G = 0x02165070                     -- the save data: +0xC gold, +0x10 area, +0x12 room, +0x13 door, +0x30 people
local PEOPLE, PERSON = G + 0x30, 0x6C    -- +0x29 condition, +0x2B level, +0x2C exp, +0x30 HP, +0x32 max HP, +0x34 strength
-- Battle units: [UNITS] -> 18 x 0xA8, +0xC max HP, +0x10 HP. 0-2 the party on foot, 5-16 the enemies.
local UNITS, UNIT = 0x0216CF70, 0xA8
local MON_FILES = 0x020E27B8             -- combat/mon/mNNN by monster number (mon_name:N)
local NO_ENCOUNTER = { 0x02042750, 0xEA00000E }  -- the room's encounter roll: ble -> b (the world map has its own)
local VEHICLES, VEHICLE = G + 0x324, 0x15C -- +0x14 area, +0x16 room where it stands (area 9: not found yet)
local SET_FLAG, SET_SCRATCH, ADD_ITEM = 0x0209ED98, 0x0209ECFC, 0x0209DEB8

local function scene_of(name)
  if LIST.scenes[name] then return LIST.scenes[name] end
  local room, at = name:match("^(%w+):(%d+)$")
  return { room = room or name, at = tonumber(at) }
end
local scene = SCENE and SCENE ~= "" and scene_of(SCENE) or nil

local function room_ids(name)
  local area = LIST.areas[name:sub(1, 7)]
  if not area then error("warp.lua: no scene or room " .. name) end
  return area, tonumber(name:sub(8))
end

-- Script words for the VM: optional setvar prelude, then a jump into the room's own script, or free code.
local function script_words(ctx)
  local code = {}
  local function add(...) for _, w in ipairs({ ... }) do code[#code + 1] = w end end
  for var, val in pairs(scene.vars or {}) do add(5, val, 0x29, var) end
  for _, w in ipairs(scene.code or {}) do add(w) end
  if scene.at then
    local target = r32(r32(ctx)) + 4 * scene.at
    add(2)
    add((target - (S.code + 4 * #code)) / 4 % 0x100000000)
  end
  return code
end

local area, room
if scene then
  if scene.room then area, room = room_ids(scene.room) end
  for i, w in ipairs(S.words) do w32(S.org + 4 * (i - 1), w) end
  for a, w in pairs(S.patch) do w32(a, w) end
  for i = 0, 63 do w32(S.box + 4 * i, 0) end
  w32(S.box, scene.mode or 5)
  if scene.mode == 0 then w32(S.box + 4, 1) end   -- the real title screen, no warp
  local at = S.calls
  local function call(fn, ...)
    local a = { ... }
    if at + 40 > S.code then error("warp.lua: call list full") end
    w32(at, fn)
    for i = 1, 4 do w32(at + 4 * i, (a[i] or 0) % 0x100000000) end
    at = at + 20
  end
  if area then
    call(S.poke16, G + 0x10, area)
    call(S.poke8, G + 0x12, room)
    call(S.poke8, G + 0x13, scene.door or 1)
  end
  if RICH or scene.full or FULL then call(S.poke32, G + 0xC, 500000) end
  for i, b in ipairs({ 0x48, 0x75, 0x6E, 0x74, 0x65, 0x72, 0 }) do   -- the name the player would have typed (Hunter)
    call(S.poke8, PEOPLE + i - 1, b)
  end
  local party = PARTY or scene.party or (scene.full or FULL) and { 1, 2 } or {}
  for i, who in ipairs(party) do           -- 1 Jessie, 2 Pochi, 3 Leoni, 4 Meg, 5 Marion, 6 Surge
    call(S.poke32, G + 0x1C + 4 * i, PEOPLE + PERSON * who)
  end
  if WIDE then                             -- stress: the widest names (62 and 84 px), level 99, 4 digits of HP, the most gold
    local function text(at, s)
      for i = 1, #s, 4 do
        local a, b, c, d = s:byte(i, i + 3)
        call(S.poke32, at + i - 1, a + (b or 0) * 0x100 + (c or 0) * 0x10000 + (d or 0) * 0x1000000)
      end
    end
    for i = 0, 6 do
      local p = PEOPLE + PERSON * i
      text(p, "WMWMWMWi"); call(S.poke8, p + 8, 0)
      call(S.poke8, p + 0x2B, 99); call(S.poke16, p + 0x30, 9999); call(S.poke16, p + 0x32, 9999)
    end
    for i = 0, 10 do text(VEHICLES + VEHICLE * i + 4, "WMWMWMWMWMi") end
    call(S.poke32, G + 0xC, 9999999)
  end
  if NOENC then w32(NO_ENCOUNTER[1], NO_ENCOUNTER[2]) end
  if LOOK then                             -- two file names (body, other pose) a monster
    for i = 1, 271 do
      for k = 0, 4, 4 do w32(MON_FILES + 8 * i + k, r32(MON_FILES + 8 * LOOK + k)) end
    end
  end
  if scene.full or FULL then
    for i = 0, 9 do                        -- every vehicle parked in this room
      call(S.poke16, VEHICLES + VEHICLE * i + 0x14, area or 4)
      call(S.poke8, VEHICLES + VEHICLE * i + 0x16, room or 0)
    end
  end
  if scene.ride or RIDE then call(S.poke32, G + 0x28, VEHICLES + VEHICLE * ((scene.ride or RIDE) - 1)) end
  for _, id in ipairs(scene.items or (scene.full or FULL) and LIST.items or {}) do call(ADD_ITEM, id) end
  for _, f in ipairs(scene.flags or {}) do call(SET_FLAG, f, 1) end
  for _, f in ipairs(scene.scratch or {}) do call(SET_SCRATCH, f, 1) end
  for _, c in ipairs(scene.calls or {}) do call(unpack(c)) end
  w32(at, 0)
end

local function opened(pattern, from)
  local n = r32(S.box + 28)
  for i = math.max(from, n - 32), n - 1 do
    local p, at = {}, S.files + 64 * (i % 32)
    for k = 0, 63 do
      local b = r8(at + k)
      if b == 0 then break end
      p[#p + 1] = string.char(b)
    end
    p = table.concat(p):gsub("\\", "/"):lower()
    if LOGFILES then L.log("FILE " .. p) end
    if pattern and p:find(pattern) then return true end
  end
  return false
end

local logged, seen_file, steps, steps_at = 0, false, 0, 0
local entered, last, lastmode
local function proof(n)
  if scene.mode == 0 then return seen_file and r32(S.box + 24) == 0 end
  if r32(S.box + 24) == 0 then return false end                              -- still in the logos
  if (scene.proof_mode or scene.mode or 5) ~= r32(S.box + 20) then return false end
  -- the world map (mode 4) clears the area
  if area and scene.mode ~= 4 and not scene.leaves and (r16(G + 0x10) ~= area or r8(G + 0x12) ~= room) then return false end
  if scene.started == nil and (scene.at or scene.code) then return false end  -- the script hasn't run yet
  if scene.file and not seen_file then return false end
  if scene.wait then                                                          -- the script waits on this input
    local ctx = r32(S.box + 8)
    local frame0 = ctx ~= 0 and r32(ctx + 0x28) or 0
    return frame0 ~= 0 and r32(frame0 + 4) == 3 and r32(frame0 + 8) == scene.wait
  end
  if scene.paused then return entered ~= nil and n - steps_at > 15 and steps > 30 end
  if area and not (scene.mode or scene.file or scene.at or scene.code) then return steps > 60 end
  return true
end

local function hold_battle_hp(win, lose)
  local units = r32(UNITS)
  -- outside a battle the pointer is stale: the hero's max HP must match
  if units < 0x02180000 or units >= 0x023F0000 or r32(units + 0xC) ~= r16(PEOPLE + 0x32) then return end
  for i = 0, 16 do
    local hp = units + UNIT * i + 0x10
    local now, max = r32(hp), r32(hp - 4)
    if i < 5 and GOD and max > 0 and now > 0 then w32(hp, 30000) end  -- more than any one hit takes
    if (i < 5 and lose or i >= 5 and win) and now > 1 then w32(hp, 1) end
  end
end

local function route(text)                -- "30 -;6 t128,54;60 -"
  for step in (text or ""):gmatch("[^;]+") do
    local frames, spec = step:match("^%s*(%d+)%s+(%S+)%s*$")
    if not frames then error("warp.lua: bad route step " .. step) end
    L.press(spec, tonumber(frames))
  end
end
local function press_keys() route(scene.keys); route(PRESS) end

if AILMENTS then
  memory.registerexec(0x020A1948, function()    -- (person, label): loads the letters and shows them
    local v = AILMENTS[memory.getregister("arm9.r0") + 1]
    if v then memory.setregister("arm9.r1", v) end
  end)end

-- AUTO=1: once the touches above are through, play the script on: touch at each full page, answer each choice (the last answer but one:
-- Yes; ANSWERS={0,1,..} counts from the last one up, in order), enter 1 where a number is asked. A shot of each stop, a<frame>.png.
local WINDOW = 0x0216CE58                 -- the message window (viewer.lua)
local auto_at, answers, tries = 0, 0, 0
local function autoplay(n)
  if n < auto_at or not L.route_done() then return end
  local ctx, win = r32(S.box + 8), r32(WINDOW)
  local frame0 = ctx ~= 0 and r32(ctx + 0x28) or 0
  local waits = frame0 ~= 0 and r32(frame0 + 4) == 3 and r32(frame0 + 8) or -1
  local touch
  if waits ~= 2 then tries = 0 end
  if win ~= 0 and r8(win + 2) == 3 then touch = { "t128,176" }
  elseif waits == 2 then
    if tries == 0 then answers = answers + 1 end
    tries = tries + 1
    local k = (ANSWERS or {})[answers] or 1
    -- the box stands on the message window at the right, or hangs in the upper left corner: there k counts from the top
    touch = { tries % 2 == 1 and "t240," .. 124 - 16 * k or "t20," .. 24 + 16 * k }
  elseif waits == 10 then touch = { "t140,56", "t150,112" }
  end
  if not touch then return end
  L.shot(string.format("a%06d.png", n))
  for _, t in ipairs(touch) do L.press(t, 6); L.press("-", 14) end
  auto_at = n + 20 * #touch + 6
end

L.on_frame(function(n)
  if not scene then
    if SCENE_FLAG then
      local ok = r8(SCENE_FLAG) == SCENE_VAL
      if ok ~= last then L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. "- frame " .. n); last = ok end
    end
    return
  end
  local mode = r32(S.box + 20) * 1000 + r32(S.box + 24)
  if mode ~= lastmode then
    L.log(string.format("MODE %d (#%d) frame %d area %d room %d", r32(S.box + 20), r32(S.box + 24), n, r16(G + 0x10), r8(G + 0x12)))
    lastmode = mode
  end
  local count = r32(S.box + 28)
  if count > logged then
    if scene.started or not (scene.at or scene.code) then
      if opened(scene.file, logged) and scene.file then seen_file = true end
    end
    logged = count
  end
  if r32(S.box + 16) ~= steps then steps, steps_at = r32(S.box + 16), n end
  if not entered and (steps > 0 or not area and r32(S.box + 24) > 0) then
    entered = n
    L.log("WARP " .. SCENE .. " frame " .. n)
    if not (scene.at or scene.code) then press_keys() end
  end
  if entered and (scene.at or scene.code) and not scene.started and n >= entered + (WAIT or 60) then
    for i, points in ipairs(scene.damage or {}) do   -- parts of the vehicle one sits in: below 0 broken (-30, -60, -90: worse)
      local part = r32(G + 0x28) + 0x30 + 12 * (i - 1)
      memory.writeword(part + 4, points % 0x10000)
      memory.writebyte(part + 10, 0)                 -- and no shells left
    end
    for _, f in ipairs(FLAGS or {}) do
      local at = G + 0x33D4 + math.floor(f / 8)
      memory.writebyte(at, bit.bor(r8(at), bit.lshift(1, f % 8)))
    end
    local words = script_words(r32(S.box + 8))
    for i, w in ipairs(words) do w32(S.code + 4 * (i - 1), w) end
    w32(S.box + 12, S.code)
    scene.started = n
    L.log("SCRIPT " .. SCENE .. " frame " .. n .. " words " .. #words)
    press_keys()
  end
  if scene.screen and scene.started and n == scene.started + 10 then
    memory.registerexec(0x020422F8, function()    -- where the room reads the request the script step has just left
      if not scene.asked then w32(r32(S.box + 8) + 0x74, scene.screen) end
      scene.asked = true
    end)
  end
  if entered then
    if GOD then
      for i = 0, 6 do
        local p = PEOPLE + PERSON * i
        memory.writeword(p + 0x30, r16(p + 0x32))
      end
    end
    if COND then
      for i = 0, 2 do memory.writebyte(PEOPLE + PERSON * i + 0x29, i + 1) end    -- 4 and up: a black screen, in the original too
    end
    local win, lose = WIN or scene.win, LOSE or scene.lose
    if GOD or win or lose then hold_battle_hp(win, lose) end
    if AUTO and (scene.started or not (scene.at or scene.code)) then autoplay(n) end
  end
  local ok = proof(n)
  memory.writebyte(S.box + 32, ok and 1 or 0)
  if SCENE_FLAG then ok = r8(SCENE_FLAG) == SCENE_VAL end
  if ok ~= last then
    L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. SCENE .. " frame " .. n)
    last = ok
  end
end)
