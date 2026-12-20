-- Which code polls the joypad copy and when: one line per PC and run of frames ("pad pc=.. first=.. last=.."),
-- logged when a run ends and at the last frame. Finds the input-wait loops warp.lua gates on.
-- The copy is one word per player at $E4-$EB; code reads it both through the direct page ($00:00E4) and as
-- "LDA $00E4,x" with DB=$7F ($7F:00E4), so both ranges are hooked.
--   emu.py ... --script tools/probes/padread.lua --frames N
local runs = {}  -- pc -> {first, last}
local function hit()
  local pc = L.pc()
  local r = runs[pc]
  if r and L.frame - r.last <= 2 then r.last = L.frame
  else
    if r then L.log(string.format("pad pc=%06X first=%d last=%d", pc, r.first, r.last)) end
    runs[pc] = { first = L.frame, last = L.frame }
  end
end
L.on_read(0x0000E4, 0x0000EB, hit)
L.on_read(0x7F00E4, 0x7F00EB, hit)
L.on_frame(function(n)
  if FRAMES and n == FRAMES - 1 then
    for pc, r in pairs(runs) do L.log(string.format("pad pc=%06X first=%d last=%d", pc, r.first, r.last)) end
  end
end)
