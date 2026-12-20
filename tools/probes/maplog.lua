-- Log each rectangle tile-map copy by $80:E4A5 (source [$70], width $4C, height $4E words, dest $7F:2220+X,
-- 64-byte rows): the prologue / credit screens and other pre-built text pages.
--   emu.py ... --script tools/probes/maplog.lua
local mem = emu.memType.snesMemory
local function rw(a) return emu.read(a, mem) | emu.read(a + 1, mem) << 8 end
L.on_exec(0x80E4B6, 0x80E4B6, function()
  local s = emu.getState()
  local src = emu.read(0x72, mem) << 16 | rw(0x70)
  L.log(string.format("f%d map src=%06X off=%06X w=%d h=%d X=%04X add=%04X", L.frame, src, L.rom_off(src),
    rw(0x4C), rw(0x4E), s["cpu.x"], rw(0xA120)))
end)
