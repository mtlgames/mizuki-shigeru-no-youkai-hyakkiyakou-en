-- Experiment: make every landing run one event by patching the landing dispatch $81:CD95 (in the emulator's ROM
-- copy only) to "JMP $<LAND>" (bank $81). Pair with msglog.lua to see which messages the event prints.
--   emu.py ... --script tools/probes/forceland.lua --var LAND=0xD105
local prg = emu.memType.snesPrgRom
local off = 0x0CD95  -- LoROM file offset of $81:CD95
emu.write(off, 0x4C, prg)
emu.write(off + 1, LAND & 0xFF, prg)
emu.write(off + 2, (LAND >> 8) & 0xFF, prg)
L.log(string.format("forceland JMP $%04X (%02X %02X %02X)", LAND, emu.read(off, prg), emu.read(off + 1, prg),
  emu.read(off + 2, prg)))
