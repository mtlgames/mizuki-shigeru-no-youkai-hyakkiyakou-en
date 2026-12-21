-- Capture the G10 hour banner for HOUR_OVERRIDE (0..11) during turn_start.
-- Load after tools/debug/warp.lua with SCENE='turn_start', NOSTOP=1, and HOUR_OVERRIDE=0..11.
-- $82:9067 reads $7F:70F4 and loads the banner asset (0x221 + hour), then slides/displays the 27x6 BG3 window.
local shotAt, doneAt = nil, nil

L.on_exec(0x829067, 0x829067, function()
  if not shotAt then
    shotAt = L.frame + 45
    doneAt = L.frame + 60
    L.log(string.format("HOUR %d frame %d", HOUR_OVERRIDE or 0, L.frame))
  end
end)

L.on_frame(function(n)
  if shotAt and n >= shotAt then
    L.shot("hour.png")
    shotAt = nil
  end
  if doneAt and n >= doneAt then L.stop() end
end)
