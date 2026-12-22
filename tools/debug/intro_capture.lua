-- Shoot each of the 15 intro story pages (G4/G14) in one cold boot with no input: intro_p01.png .. intro_p15.png.
--   emu.py build/hyakkiyakou_en.sfc --out DIR --script tools/debug/intro_capture.lua --frames 6700
-- $BD:8400 is intro_page (tools/vwf.asm): it runs once per page, just before the page fades in for 150 frames.
local HOOK, HOLD, PAGES = 0xBD8400, 100, 15
local page, due = 0, nil

L.on_exec(HOOK, HOOK, function()
  page = page + 1
  due = L.frame + HOLD
  L.log(string.format("INTRO page %d frame %d", page, L.frame))
end)

L.on_frame(function()
  if due and L.frame >= due then
    due = nil
    L.shot(string.format("intro_p%02d.png", page))
    if page == PAGES then
      L.log("INTRO_DONE")
      L.stop()
    end
  end
end)
