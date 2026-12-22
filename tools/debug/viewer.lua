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
-- Skip shooting BUFFER slots and 232px keyboard grids (074-076, tested in name_entry* scenes) inside the 192px box.
local SKIP_SHOT = { [0x002]=true, [0x010]=true, [0x011]=true, [0x013]=true, [0x06F]=true,
  [0x074]=true, [0x075]=true, [0x076]=true, [0x12D]=true, [0x12E]=true, [0x12F]=true,
  [0x130]=true, [0x131]=true, [0x14A]=true, [0x1DA]=true, [0x1DB]=true }
local function write_str(addr, bytes)
  for k, b in ipairs(bytes) do emu.write(addr + k - 1, b, mem) end
end
local function seed_buffers()
  -- Clean short $FF-terminated Latin placeholders so stale multi-line/overlong WRAM strings don't wrap in view_*.
  write_str(0x7F9DEC, { 0xE2, 0x75, 0x6B, 0x69, 0xFF })  -- Yuki
  write_str(0x7F9E00, { 0xD1, 0x69, 0x74, 0x6F, 0xFF })  -- Hito
  write_str(0x7F9E14, { 0xC1, 0xC0, 0xC0, 0xFF })        -- 100
  write_str(0x7F9E28, { 0xC1, 0xC0, 0xC0, 0xFF })        -- 100
  write_str(0x7FA36A, { 0xC1, 0xC0, 0xC0, 0xFF })        -- 100
  write_str(0x7F7028, { 0xE2, 0x75, 0x6B, 0x69, 0xFF })  -- Yuki
  write_str(0x7F9F50, { 0xE2, 0x75, 0x6B, 0x69, 0xFF })  -- {str8:00} Yuki
  write_str(0x7F9F58, { 0xD1, 0x69, 0x74, 0x6F, 0xFF })  -- {str8:01} Hito
  write_str(0x7F9F60, { 0xD4, 0x61, 0x70, 0x61, 0xFF })  -- {str8:02} Kapa
  write_str(0x7F9F68, { 0xD4, 0x61, 0x73, 0x61, 0xFF })  -- {str8:03} Kasa
  -- English build ($BD:8800 = the default-name strings, tools/insert.py): the full default names, one code each.
  if emu.read(0xBD8800, mem) == 0x08 and emu.read(0xBD8801, mem) == 0x88 then
    write_str(0x7F7028, { 0xE6, 0xFF })                  -- Hitotsume, the widest
    write_str(0x7F9F50 + 8 * 0x3A, { 0xE6, 0xFF })       -- {str8:3A} of 82:013A14
    for p = 0, 3 do write_str(0x7F9F50 + 8 * p, { 0xE4 + p, 0xFF }) end
  end
end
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
  seed_buffers()
  emu.setState({ ["cpu.a"] = curId })
  L.log(string.format("VIEW %03X frame %d", curId, L.frame))
end)
L.on_exec(0x82A3A5, 0x82A3A5, function()  -- {wait} inside a message: shoot the page
  if not curId or SKIP_SHOT[curId] then return end
  page = page + 1
  shot_at(L.frame + 2, string.format("view_%03X_p%d.png", curId, page))
end)
L.on_exec(0x809453, 0x809453, function()  -- the host's wait after the print
  if not curId then return end
  local s = emu.getState()
  local slot = find_ret(s["cpu.sp"], 0x91, 0xA9, 0x84)  -- JSL $809453 at $84:A98E
  if not slot then return end
  if not SKIP_SHOT[curId] then shot_at(L.frame + 2, string.format("view_%03X.png", curId)) end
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
