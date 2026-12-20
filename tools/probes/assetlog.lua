-- Log every asset load through the $8C:8000 directory (entries $80:D2CF via $FC, $80:D2FF via A) with the
-- destination word ($0604 is set from entry +2). Exec hooks only: wide write hooks make Mesen crawl.
--   emu.py ... --script tools/probes/assetlog.lua [--var DUMP_AT=1700]   (DUMP_AT: write WRAM to ram.bin)
local mem = emu.memType.snesMemory
local function rw(a) return emu.read(a, mem) | emu.read(a + 1, mem) << 8 end
L.on_exec(0x80D2CF, 0x80D2CF, function()
  L.log(string.format("f%d load_fc id=%03X", L.frame, rw(0xFC) & 0x0FFF))
end)
L.on_exec(0x80D2FF, 0x80D2FF, function()
  local s = emu.getState()
  L.log(string.format("f%d load_a id=%03X", L.frame, s["cpu.a"] & 0xFFFF))
end)
local lastf = -1
L.on_exec(0x80D6DC, 0x80D6DC, function()  -- WRAM-target decompressor store: log its source pointer once a frame
  if L.frame == lastf then return end
  lastf = L.frame
  local s = emu.getState()
  L.log(string.format("f%d d6dc src=%02X%04X X=%04X Y=%04X", L.frame, emu.read(0x72, mem), rw(0x70),
    s["cpu.x"], s["cpu.y"]))
end)
if DUMP_AT then
  L.on_frame(function()
    if L.frame == DUMP_AT then L.dump_ram("ram.bin") end
  end)
end
