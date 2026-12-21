-- Render every entry of each non-main text table through the game's real rendering routines.
-- Load after tools/debug/warp.lua with NOSTOP=1 and FAST=1:
--   TMODE='event'      : 82:F311 (27 non-empty slots 0x00..0x1B excl 0x17) via $82:A2D3 on SCENE='opening'
--   TMODE='charm_stat' : 82:F53E (47 slots 0x00..0x2E) via $82:9C3D on SCENE='opening'
--   TMODE='ability'    : A5:E35C (72 slots 0x00..0x47) via $82:9CD0 on SCENE='opening'
--   TMODE='item'       : 84:D09D (45 slots 0x00..0x2C) via $81:F0F4 + msg 0x12E on SCENE='opening'
--   TMODE='charm'      : 84:D26C (47 slots 0x80..0xAE) via $81:F0F4 + msg 0x12E on SCENE='opening'
--   TMODE='skill'      : 84:D73A (80 slots 0x00..0x4F) via $84:D73A copy + msg 0x12D on SCENE='opening'
--   TMODE='party_all'  : 84:8EBC (72 details) + 84:8E80 (4 elements) + 81:F9AF (46 prefectures) on SCENE='party_detail'
-- Optional VIEW_FROM / VIEW_TO to subset indices; SHOOT=1 (default) takes per-entry PNGs.
local mem = emu.memType.snesMemory
local prg = emu.memType.snesPrgRom
local function poke(a, v) emu.write(a, v & 0xFF, mem) end
local function poke16(a, v) poke(a, v); poke(a + 1, v >> 8) end
local function patch(cpu, bytes)
  local off = ((cpu >> 16) & 0x7F) * 0x8000 + (cpu & 0x7FFF)
  for i, b in ipairs(bytes) do emu.write(off + i - 1, b, prg) end
end
local function find_ret(sp, lo, hi, bank)
  for i = 1, 32 do
    local a = 0x7E0000 + ((sp + i) & 0xFFFF)
    if emu.read(a, mem) == lo and emu.read(a + 1, mem) == hi and emu.read(a + 2, mem) == bank then return a end
  end
end

local mode = assert(TMODE, "set --var TMODE='event|charm_stat|ability|item|charm|skill|party_all'")
local shoot = (SHOOT == nil) or (SHOOT ~= 0)
local hold = VIEW_HOLD or 16
local tail = VIEW_TAIL or 60
local shots, pressAt, doneAt = {}, nil, nil
local function shot_at(n, name) if shoot then shots[#shots + 1] = { at = n, name = name } end end

if mode == "party_all" then
  -- All 46 valid (region, sub) domain bytes covering every entry of $81:F9AF subtables.
  local DOMAINS = {}
  local COUNTS = { [0] = 7, [1] = 7, [2] = 8, [3] = 7, [4] = 8, [5] = 8, [6] = 1 }
  for r = 0, 6 do
    for s = 0, COUNTS[r] - 1 do
      DOMAINS[#DOMAINS + 1] = (s << 5) | r
    end
  end
  -- Patch $81:AAC0 (JMP $A7DB on "Other Yokai") -> JMP $A826 to redraw next yokai directly.
  patch(0x81AAC0, { 0x4C, 0x26, 0xA8 })
  local from, to = VIEW_FROM or 0, VIEW_TO or 71
  local cur, setupDone = from, false
  L.on_exec(0x81A826, 0x81A826, function()
    if not setupDone then
      setupDone = true
      for y = 0, 71 do
        local dom = DOMAINS[y + 1] or 0x06
        poke(0x7F7886 + 8 * y, dom)
        poke(0x7F788B + 8 * y, 0)
        poke(0x7F9E7E + y, y)
      end
      poke(0x7F9E7E + 72, 0xFF)
      poke16(0x7F9ECE, 72)
    end
    poke16(0x7F7000, cur)
    L.log(string.format("TABLE party_all %02X frame %d", cur, L.frame))
  end)
  L.on_exec(0x81AA9D, 0x81AA9D, function()
    if doneAt then return end
    shot_at(L.frame + 8, string.format("party_%02X.png", cur))
    if cur < to then
      cur = cur + 1
      pressAt = L.frame + 12
    else
      doneAt = L.frame + 30
    end
  end)
else
  -- Host is opening advisor call at $84:A98A (JSL $82A28D) followed by $84:A98E (JSL $809453).
  local ids = {}
  local defFrom, defTo = 0, 0
  if mode == "event" then
    defFrom, defTo = 0, 0x1B
    patch(0x84A98A, { 0x22, 0xD3, 0xA2, 0x82 })  -- JSL $82A2D3
  elseif mode == "charm_stat" then
    defFrom, defTo = 0, 0x2E
    patch(0x84A98A, { 0x22, 0x3D, 0x9C, 0x82 })  -- JSL $829C3D
  elseif mode == "ability" then
    defFrom, defTo = 0, 0x47
    patch(0x84A98A, { 0x22, 0xD0, 0x9C, 0x82 })  -- JSL $829CD0
  elseif mode == "item" or mode == "charm" then
    defFrom, defTo = (mode == "item") and 0 or 0x80, (mode == "item") and 0x2C or 0xAE
    patch(0x82FC40, { 0x22, 0xF4, 0xF0, 0x81, 0xA9, 0x2E, 0x01, 0x22, 0x8D, 0xA2, 0x82, 0x6B })
    patch(0x84A98A, { 0x22, 0x40, 0xFC, 0x82 })
  elseif mode == "skill" then
    defFrom, defTo = 0, 0x4F
    local bank = emu.read(0x001CB5, prg)  -- $80:9CB5 bank immediate ($B1 EN, $84 JP)
    patch(0x82FC40, {
      0x0A, 0xAA, 0xBF, 0x3A, 0xD7, 0x84, 0x85, 0x70, 0xA9, bank, 0x00, 0x85, 0x72,
      0xA0, 0x00, 0x00, 0xE2, 0x20,
      0xB7, 0x70, 0x99, 0x6A, 0xA3, 0xC9, 0xFF, 0xF0, 0x03, 0xC8, 0x80, 0xF4,
      0xC2, 0x20, 0xA9, 0x2D, 0x01, 0x22, 0x8D, 0xA2, 0x82, 0x6B,
    })
    patch(0x84A98A, { 0x22, 0x40, 0xFC, 0x82 })
  else
    error("table_viewer: unknown TMODE " .. tostring(mode))
  end
  local from, to = VIEW_FROM or defFrom, VIEW_TO or defTo
  for v = from, to do
    if not (mode == "event" and v == 0x17) then ids[#ids + 1] = v end
  end
  local idx, curId = 1, nil
  local hookPc = ({ event = 0x82A2D3, charm_stat = 0x829C3D, ability = 0x829CD0 })[mode] or 0x82FC40

  L.on_exec(hookPc, hookPc, function()
    if idx > #ids then return end
    local s = emu.getState()
    if not find_ret(s["cpu.sp"], 0x8D, 0xA9, 0x84) then return end
    -- Seed compact $FF-terminated player name into $7F:7028 (opening leaves unpacked 16-bit name-entry words there).
    local nm = { 0xE2, 0x75, 0x6B, 0x69, 0xFF }  -- Yuki
    for k, b in ipairs(nm) do poke(0x7F7028 + k - 1, b) end
    curId = ids[idx]
    idx = idx + 1
    emu.setState({ ["cpu.a"] = curId })
    L.log(string.format("TABLE %s %02X frame %d", mode, curId, L.frame))
  end)

  L.on_exec(0x809453, 0x809453, function()
    if not curId then return end
    local s = emu.getState()
    local slot = find_ret(s["cpu.sp"], 0x91, 0xA9, 0x84)
    if not slot then return end
    shot_at(L.frame + 2, string.format("%s_%02X.png", mode, curId))
    pressAt = L.frame + hold
    if idx <= #ids then emu.write(slot, 0x83, mem) else doneAt = L.frame; curId = nil end
  end)
end

L.on_frame(function(n)
  for k = #shots, 1, -1 do
    if n >= shots[k].at then
      L.shot(shots[k].name)
      table.remove(shots, k)
    end
  end
  if pressAt and n >= pressAt then L.press("a", 4); L.press("-", 2); pressAt = nil end
  if doneAt and n >= doneAt + tail then L.stop() end
end)
