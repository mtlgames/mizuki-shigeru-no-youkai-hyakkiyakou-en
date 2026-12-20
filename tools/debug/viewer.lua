-- String viewer: show main-table messages VIEW_FROM..VIEW_TO through the game's own dialogue box.
-- Load after warp.lua with SCENE='opening' and NOSTOP=1. The host is the opening advisor dialogue:
--   $84:A984 LDX #0 / LDA #$014B / JSL $82A28D (print) / JSL $809453 (wait for a button, at most 300 frames)
-- Each time the print routine ($82:A34D, A = id) runs for the host call, A is swapped for the next id. When the
-- host's wait ($80:9453) starts, the last page is shot (view_<id>.png) and the wait's return address on the stack
-- is rewound from $84:A991 to $84:A983, so after the wait the host prints again with the next id; the wait is
-- ended with a press of A after VIEW_HOLD frames. Pages inside a message ({wait}) turn by themselves with FAST=1
-- (warp.lua's text auto-advance), and each one is shot as view_<id>_p<n>.png.
--   emu.py ROM --out work/qa/view --script tools/debug/warp.lua --script tools/debug/viewer.lua \
--     --var "SCENE='opening'" --var NOSTOP=1 --var FAST=1 --var VIEW_FROM=0x000 --var VIEW_TO=0x206 --frames 90000
-- Logs "VIEW <id> frame <n>" per message (for textcover). The run stops VIEW_TAIL frames after the last id.
local mem = emu.memType.snesMemory
local from, to = VIEW_FROM or 0, VIEW_TO or 0x206
local hold, tail = VIEW_HOLD or 20, VIEW_TAIL or 120
local nextId, curId, page, doneAt = from, nil, 0, nil
local function find_ret(sp, lo, hi, bank)
  for i = 1, 32 do
    local a = 0x7E0000 + ((sp + i) & 0xFFFF)
    if emu.read(a, mem) == lo and emu.read(a + 1, mem) == hi and emu.read(a + 2, mem) == bank then return a end
  end
end
local shots, pressAt = {}, nil
local function shot_at(n, name) shots[#shots + 1] = { at = n, name = name } end

L.on_exec(0x82A34D, 0x82A34D, function()  -- print: swap the host's id
  if nextId > to then return end
  local s = emu.getState()
  if not find_ret(s["cpu.sp"], 0x8D, 0xA9, 0x84) then return end  -- not the host call (JSL at $84:A98A)
  curId, page = nextId, 0
  nextId = nextId + 1
  emu.setState({ ["cpu.a"] = curId })
  L.log(string.format("VIEW %03X frame %d", curId, L.frame))
end)
L.on_exec(0x82A3A5, 0x82A3A5, function()  -- {wait} inside a message: shoot the page
  if not curId then return end
  page = page + 1
  shot_at(L.frame + 2, string.format("view_%03X_p%d.png", curId, page))
end)
L.on_exec(0x809453, 0x809453, function()  -- the host's wait after the print
  if not curId then return end
  local s = emu.getState()
  local slot = find_ret(s["cpu.sp"], 0x91, 0xA9, 0x84)  -- JSL $809453 at $84:A98E
  if not slot then return end
  shot_at(L.frame + 2, string.format("view_%03X.png", curId))
  pressAt = L.frame + hold
  if nextId <= to then emu.write(slot, 0x83, mem) else doneAt = L.frame; curId = nil end
end)
L.on_frame(function(n)
  for k = #shots, 1, -1 do
    if n >= shots[k].at then L.shot(shots[k].name); table.remove(shots, k) end
  end
  if pressAt and n >= pressAt then L.press("a", 4); L.press("-", 2); pressAt = nil end
  if doneAt and n >= doneAt + tail then L.stop() end
end)
