-- Trace the two bitmap printers after window setup. Log the inner tile dimensions, origin and slot.
local function word(a)
  return emu.read16(0x7F0000 + a, emu.memType.snesMemory)
end
local function hook(pc, kind)
  L.on_exec(pc, pc, function()
    local a = emu.getState()["cpu.a"] & 0xFFFF
    L.log(string.format("BOX %s %03X %dx%d +%d,%d w%02X f%d", kind, a, word(0xD814), word(0xD816),
      word(0xD810), word(0xD812), word(0xD820) & 0xFFF, L.frame))
  end)
end
hook(0x82A34D, "type")
hook(0x829DB2, "draw")
hook(0x829D13, "effect")
hook(0x82A30E, "event")
hook(0x829C78, "stat")
-- Keep timed lettering at the fastest in-game setting for the marker tour.
if MARKER then
  L.on_frame(function()
    emu.write(0x7F70F0, 0, emu.memType.snesMemory)
  end)
  if SCENE == "ev_shop_buy" or SCENE == "ev_battle_attack" or SCENE == "turn_start" or SCENE == "ending_staff" then
    local done = false
    L.on_frame(function()
      if not done and emu.read(0x7E1FFC, emu.memType.snesMemory) == 1 then
        L.dump_ppu("panel")
        done = true
      end
    end)
  end
end
