-- Type a 7-letter player name with the pad and check what the game stores (D14).
--   emu.py build/hyakkiyakou_en.sfc --out DIR --script tools/debug/warp.lua --script tools/debug/name_capture.lua
--     --var "SCENE='name_entry'" --var NOSTOP=1 --frames 4000
-- The scene ends with "A" typed. Shots: name_1.png ("AABBCCD", after one letter was erased and retyped and an 8th was
-- refused), name_2.png (setup confirm screen). Logs NAME_DONE only when slot 0 holds the code and those 7 letters.
local START, STEP = 1040, 75
local KEYS = "a right a a right a a b a right a a SHOT1 start - - - - left a - - a - - - start - - - - a - - a - - - SHOT2"
local WANT = "E9 CA CA CB CB CC CC CD"
local seq, step, nextAt = {}, 0, START
for k in string.gmatch(KEYS, "%S+") do seq[#seq + 1] = k end

L.on_frame(function(n)
  if n < nextAt then return end
  nextAt = n + STEP
  step = step + 1
  local k = seq[step]
  if k == "SHOT1" then
    L.shot("name_1.png")
  elseif k == "SHOT2" then
    L.shot("name_2.png")
    local hex = {}
    for a = 0x7F9F50, 0x7F9F57 do hex[#hex + 1] = string.format("%02X", emu.read(a, emu.memType.snesMemory)) end
    local got = table.concat(hex, " ")
    L.log("NAME slot0 " .. got)
    if got == WANT then L.log("NAME_DONE") end
    L.stop()
  elseif k ~= "-" then
    L.press(k, 4)
    L.press("-", 2)
  end
end)
