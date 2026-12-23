-- warp.lua to a scene that isn't in scene_list.lua: --var "CHAPTER={room='h10tore00',flags={..},party={1},ride=1}" (tools/debug/chapters.py).
-- The scene goes into the list as it is loaded, so warp.lua stays as phase 8 reviewed it.
local load = dofile
function dofile(path)
  local got = load(path)
  if path:find("scene_list") then got.scenes.chapter = CHAPTER end
  return got
end
SCENE = "chapter"
load(ROOT .. "tools/debug/warp.lua")
