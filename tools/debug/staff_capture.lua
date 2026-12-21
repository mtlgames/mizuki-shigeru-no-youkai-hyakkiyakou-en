-- Capture all 10 G9 staff credit pages in one cold boot.
-- Load after tools/debug/warp.lua with SCENE='ending_staff' and NOSTOP=1.
-- $84:E2A4 (JSL $84E301) runs right after each page fades in (10 pages, X = 0,4,8..36).
local page, shots, doneAt = 0, {}, nil

L.on_exec(0x84E2A4, 0x84E2A4, function()
  page = page + 1
  if page <= 10 then
    shots[#shots + 1] = { at = L.frame + 15, name = string.format("staff_p%02d.png", page) }
    L.log(string.format("STAFF page %d frame %d", page, L.frame))
    if page == 10 then doneAt = L.frame + 30 end
  end
end)

L.on_frame(function(n)
  for k = #shots, 1, -1 do
    if n >= shots[k].at then
      L.shot(shots[k].name)
      table.remove(shots, k)
    end
  end
  if doneAt and n >= doneAt then L.stop() end
end)
