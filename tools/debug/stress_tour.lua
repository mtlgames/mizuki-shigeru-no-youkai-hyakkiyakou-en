-- Stress-save menu tour: boot cold with --sav work/saves/stress_<case>.srm, capture the Continue
-- load screen and every in-game menu/status/party/talismans/settings/look-around screen.
--   emu.py build/hyakkiyakou_en.sfc --sav work/saves/stress_widest.srm --out work/qa/stress_widest \
--     --script tools/debug/stress_tour.lua --frames 12000
local WAIT_PCS = { 0x809193, 0x809196, 0x80940E, 0x809411, 0x80941A, 0x80941D, 0x809479, 0x84DA59, 0x80EC8B }
local lastWait, streakStart, lastPress = -100, -100, -100
local msgSeen, execSeen = {}, {}
for _, pc in ipairs(WAIT_PCS) do
  L.on_exec(pc, pc, function()
    if L.frame - lastWait > 1 then streakStart = L.frame end
    lastWait = L.frame
  end)
end
local function on_msg() msgSeen[emu.getState()["cpu.a"] & 0xFFFF] = L.frame end
L.on_exec(0x82A34D, 0x82A34D, on_msg)
L.on_exec(0x829DB2, 0x829DB2, on_msg)

local steps = {
  -- Boot to title menu
  { "press", "start" }, { "until", "start", 0x84DA59 },
  -- Title -> Continue -> File select screen (shoot load screen with names!)
  { "press", "down" }, { "press", "a" }, { "msg", 0x072 }, { "wait", 50 }, { "shot", "01_load.png" },
  -- Load File 1 -> board turn start -> board menu
  { "press", "a" }, { "msg", 0x0CF }, { "wait", 50 }, { "shot", "02_turn.png" },
  { "until", "a", { msg = 0x00A } }, { "exec", 0x84DA59 }, { "wait", 30 }, { "shot", "03_board_menu.png" },
  -- Board status (B from board menu -> HP, Spirit Power, Goal, Days Left, Attack/Defense)
  { "press", "b" }, { "exec", 0x81E578 }, { "wait", 60 }, { "shot", "04_status.png" },
  { "press", "b" }, { "wait", 30 }, { "exec", 0x84DA59 }, { "wait", 20 },
  -- Allies -> Use (party list + Allies count + LV/Assists + Ability)
  { "press", "down" }, { "press", "a" }, { "wait", 20 }, { "exec", 0x84DA59 }, { "wait", 20 }, { "shot", "05_party_menu.png" },
  { "press", "a" }, { "exec", 0x829D16 }, { "wait", 60 }, { "shot", "06_party_use.png" },
  -- B returns straight to board_menu (cursor on Move)
  { "press", "b" }, { "wait", 40 }, { "exec", 0x84DA59 }, { "wait", 20 },
  -- Allies -> View -> Detail (yokai detail: Domain, Assist, Attack/Defense, Spirit Power, Other Yokai/Back)
  { "press", "down" }, { "press", "a" }, { "wait", 20 }, { "exec", 0x84DA59 }, { "wait", 15 },
  { "press", "down" }, { "press", "a" }, { "exec", 0x829D16 }, { "wait", 40 },
  { "until", "a", 0x81A83E }, { "wait", 20 }, { "exec", 0x84DA59 }, { "wait", 40 }, { "shot", "07_party_detail.png" },
  -- Back out of party detail -> returns straight to board_menu (cursor on Move)
  { "press", "down" }, { "press", "a" }, { "wait", 40 }, { "exec", 0x84DA59 }, { "wait", 20 },
  -- Talismans -> Use (equipped charm + full inventory + charm stat panel)
  { "press", "down" }, { "press", "down" }, { "press", "a" }, { "wait", 20 }, { "exec", 0x84DA59 }, { "wait", 20 }, { "shot", "08_ofuda_menu.png" },
  { "press", "a" }, { "wait", 70 }, { "shot", "09_ofuda_use.png" },
  { "press", "b" }, { "wait", 40 }, { "exec", 0x84DA59 }, { "wait", 20 },
  -- Look around (prefecture nameplate)
  { "press", "down" }, { "press", "down" }, { "press", "down" }, { "press", "a" }, { "wait", 60 }, { "shot", "10_look.png" },
  { "press", "b" }, { "wait", 40 }, { "exec", 0x84DA59 }, { "wait", 20 },
  -- Settings
  { "press", "down" }, { "press", "down" }, { "press", "down" }, { "press", "down" }, { "press", "a" },
  { "wait", 20 }, { "exec", 0x84DA59 }, { "wait", 30 }, { "shot", "11_settings.png" },
  { "wait", 15 },
}

local execHooks = {}
local function want_exec(a)
  if not execHooks[a] then execHooks[a] = true; L.on_exec(a, a, function() execSeen[a] = L.frame end) end
end
for _, s in ipairs(steps) do
  if s[1] == "exec" then want_exec(s[2]) elseif s[1] == "until" and type(s[3]) ~= "table" then want_exec(s[3]) end
end

local i, stepStart, readyAt = 1, 0, 0
local GAP, PRESS_TIMEOUT = 12, 60

local function run_step(n)
  local s = steps[i]
  if not s then return false end
  local k = s[1]
  if k == "press" then
    if n < readyAt then return false end
    local fresh = n - lastWait <= 1 and streakStart > lastPress and n - streakStart >= 4
    if not fresh and n - stepStart < (s[3] or PRESS_TIMEOUT) then return false end
    L.press(s[2], 4); L.press("-", 2)
    lastPress = n + 5
    readyAt = n + 6 + GAP
  elseif k == "until" then
    local seen = type(s[3]) == "table" and msgSeen[s[3].msg] or execSeen[s[3]]
    if not (seen and seen >= stepStart) then
      if n >= readyAt then L.press(s[2], 4); L.press("-", 2); lastPress = n + 5; readyAt = n + 45 end
      return false
    end
    readyAt = n + GAP
  elseif k == "wait" then if n - stepStart < s[2] then return false end
  elseif k == "msg" then if not (msgSeen[s[2]] and msgSeen[s[2]] >= stepStart) then return false end
  elseif k == "exec" then if not (execSeen[s[2]] and execSeen[s[2]] >= stepStart) then return false end
  elseif k == "shot" then L.shot(s[2])
  end
  L.log(string.format("stress %d %s %s frame %d", i, k, tostring(s[2] or ""), n))
  i = i + 1
  stepStart = n
  return true
end

L.on_frame(function(n)
  while run_step(n) do end
  if i > #steps then
    L.log("STRESS_DONE frame " .. n)
    L.stop()
  end
end)
