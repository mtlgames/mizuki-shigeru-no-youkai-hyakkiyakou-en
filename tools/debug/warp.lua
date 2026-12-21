-- Debug warp for Mizuki Shigeru no Youkai Hyakkiyakou (SNES): from a cold boot, drive the game to one scene.
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='shop'" --frames 20000 --sheet
--   scene list: SCENES below; flags and frame budgets: tools/debug/scenes.tsv (scene_states.py regen).
--   options, each --var NAME=1: FAST (text pages advance by themselves), GOD (spirit power pinned high).
--
-- The game has no scene/mode byte: its flow is straight-line code in cooperative tasks (docs/re/debug.md). So a
-- scene is a list of steps run from the cold boot: button presses gated on the game's own input-wait loops (a
-- press only goes in while the game is polling for one), waits for a message id or a code address, RAM pokes,
-- and emulator-only ROM patches (the landing dispatch $81:CD95 is rewritten to jump straight to one event).
-- Players are CPU ("おまかせ") unless a scene needs a person: CPU turns play themselves, and the "human" step
-- clears the CPU flags so the game then waits for a button on the scene's own screen (the proof shot).
-- When a scene's last step runs, MARK ($7E:1FFC, never written by the game: docs/re/debug.md) is set to 1 and
-- the run stops HOLD frames later; scene_states.py checks SCENE_FLAG=MARK.

local mem = emu.memType.snesMemory
local prg = emu.memType.snesPrgRom
local function peek(a) return emu.read(a, mem) end
local function poke(a, v) emu.write(a, v & 0xFF, mem) end
local function poke16(a, v) poke(a, v); poke(a + 1, v >> 8) end
local function patch(cpu, bytes)  -- LoROM bank:addr -> PRG offset; changes only the emulator's copy
  local off = ((cpu >> 16) & 0x7F) * 0x8000 + (cpu & 0x7FFF)
  for i, b in ipairs(bytes) do emu.write(off + i - 1, b, prg) end
end

local MARK = 0x7E1FFC
-- RAM (docs/re/debug.md)
local CPU_FLAG = { 0x7F8C80, 0x7F8C82, 0x7F8C84, 0x7F8C86 }  -- per player: nonzero = CPU plays this player
local HOUR = 0x7F70F4        -- 0..11, the hour of the current day (子ノ刻 ..)
local TEXT_AUTO = 0x7F7BBA   -- nonzero: a text page waits this many frames instead of a button
-- Input-wait loops (tools/probes/padread.lua): a press is fed only while one of these ran this frame or last.
-- ($84:B424: the name-entry keyboard's per-frame input helper, which also reads the mouse)
local WAIT_PCS = { 0x809193, 0x809196, 0x80940E, 0x809411, 0x80941A, 0x80941D, 0x809479, 0x84DA59, 0x80EC8B,
  0x84B424 }
-- Landing events: targets inside the landing code (bank $81) for "land" (docs/re/debug.md)
local LAND = {
  yokai = 0xD105, shop = 0xD5F8, pit = 0xD2CE, sleep = 0xD2D5, poison = 0xD321, ofuda = 0xCEC9,
  power_down = 0xD36D, power_up = 0xD4BB,
}

-- Step helpers -------------------------------------------------------------------------------------------------
local function cat(...)
  local out = {}
  for _, t in ipairs({ ... }) do for _, s in ipairs(t) do out[#out + 1] = s end end
  return out
end
local function P(...)  -- gated presses: P("a", "down", "a")
  local t = {}
  for _, b in ipairs({ ... }) do t[#t + 1] = { "press", b } end
  return t
end

-- Boot to the title menu (じょうれん / つづき / しょしんしゃ / ハイスコア). Start skips the boot pages.
-- ("until": press start every 45 frames until the menu's input loop runs; the title ignores start while it fades in)
local TITLE_MENU = { { "press", "start" }, { "until", "start", 0x84DA59 } }
-- The name-entry keyboard has no input loop in WAIT_PCS: wait for its setup ($84:B5DE runs once the keyboard is
-- drawn), type one kana, end with start (each press after PRESS_TIMEOUT).
local NAME = { { "exec", 0x84B5DE }, { "press", "a" }, { "press", "start" } }
-- New-game setup, one stage per screen, in order. AT(stage, o) = the steps that arrive at that stage's screen.
-- o.p1: "human" (にんげん) or CPU level 1 (default); o.mode: title menu row (0 じょうれん, 2 しょしんしゃ);
-- o.save: file 1 instead of セーブしない. 2 players, p2 is always CPU level 1; 1 day.
local STAGES = { "mode", "count", "p1char", "p1type", "p1level", "p1name", "p2char", "p2type", "p2level", "p2name",
  "days", "file", "confirm", "game" }
local function stage_steps(name, o)
  if name == "mode" then
    local t = {}
    for _ = 1, (o.mode or 0) do t[#t + 1] = { "press", "down" } end
    t[#t + 1] = { "press", "a" }
    return t
  elseif name == "count" then return cat({ { "msg", 0x001 } }, P("a"))          -- 2人
  elseif name == "p1char" then return cat({ { "msg", 0x003 } }, P("a"))
  elseif name == "p1type" then return o.p1 == "human" and P("a") or P("down", "a")
  elseif name == "p1level" then return o.p1 == "human" and {} or P("a")        -- レベル１
  elseif name == "p1name" or name == "p2name" then return NAME
  elseif name == "p2char" then return cat({ { "msg", 0x004 } }, P("right", "a"))
  elseif name == "p2type" then return P("down", "a")
  elseif name == "p2level" then return P("a")
  elseif name == "days" then return cat({ { "msg", 0x008 } }, o.days == 2 and P("up", "a") or P("a"))  -- 01/02
  elseif name == "file" then return cat({ { "msg", 0x073 } }, o.save and P("a") or P("down", "down", "a"))
  elseif name == "confirm" then return { { "msg", 0x00F }, { "press", "a", 180 } } -- three full lines
  end
  return {}
end
local function AT(stage, o)
  o = o or {}
  local t = cat(TITLE_MENU)
  for _, s in ipairs(STAGES) do
    if s == stage then return t end
    t = cat(t, stage_steps(s, o))
  end
  error("warp.lua: no stage " .. stage)
end
local function NEWGAME(o) return AT("game", o) end
-- After NEWGAME with a human p1: A through the opening dialogue to p1's board menu (いどう なかま おふだ まわり せってい)
local BOARD = { { "until", "a", { msg = 0x00A } }, { "exec", 0x84DA59 } }
-- Give yokai 1 (Mizuchi) to player 1 with a valid domain byte ($7F:788E = 0x20, region 0 sub 1).
-- $84:8231 derives the party list from the owner byte (+5) of each 8-byte record at $7F:7886+8*id.
local PARTY = { { "poke", 0x7F788E, 0x20 }, { "poke", 0x7F7893, 0 } }
-- Four yokai covering all four elements (Earth=15, Water=60, Wind=28, Fire=24) for G11 element panels ($81:81E3).
local PARTY4 = {
  { "poke", 0x7F78FE, 0x00 }, { "poke", 0x7F7903, 0 },  -- 15 Ichimokuren (Earth)
  { "poke", 0x7F7A66, 0x21 }, { "poke", 0x7F7A6B, 0 },  -- 60 Sunakake-baba (Water)
  { "poke", 0x7F7966, 0x42 }, { "poke", 0x7F796B, 0 },  -- 28 Hitotsume-nyudo (Wind)
  { "poke", 0x7F7946, 0x63 }, { "poke", 0x7F794B, 0 },  -- 24 Oboro-guruma (Fire)
}

-- A human-p1 new game with p1 moved to (area, x, y) as soon as the game's player init ($84:A9B4-AA29: hour 0,
-- everyone in hell at fixed squares) has run, before the first board loads.
local function PLACED(area, x, y, o)
  o = o or { p1 = "human" }
  return cat(NEWGAME(o), { { "until", "a", 0x84AA29 }, { "place", 0, area, x, y } })
end

local function H(steps, hold) return { steps = steps, hold = hold or 90 } end

-- the shop's 買う/売る/やめる menu: the greeting (0x0F1) stops at two {wait}s (tools/probes/textwait.lua), each
-- taking A; then the menu comes up with its cursor on 買う
local SHOP_MENU = { { "msg", 0x0F1 }, { "twait" }, { "wait", 20 }, { "tap", "a" },
                    { "twait" }, { "wait", 20 }, { "tap", "a" }, { "wait", 90 } }
-- Landing event on the first landing (a CPU turn); the players become people as the landing code starts
-- ($81:CD95), so the event's own prompts wait for a button. extra: more steps (presses inside the event).
local function event(kind, msgid, extra, hold)
  local force = kind == "shop" and { "square", 7, 4 } or { "land", LAND[kind] }  -- hell's shop at (7, 4)
  return H(cat(NEWGAME(), { force, { "exec", 0x81CD95 }, { "human" } }, extra or {},
    msgid and { { "msg", msgid } } or {}), hold)
end

-- The same event left to the CPU until message msgid, then the players become people: for screens that come
-- after a prompt the CPU answers (battle after 0x155, slot result after 0x0CC, power change after 0x018/0x019).
local function cpu_event(kind, msgid)
  return H(cat(NEWGAME(), { { "land", LAND[kind] }, { "msg", msgid }, { "human" } }))
end

-- PROJECT 2: scenes -------------------------------------------------------------------------------------------
local SCENES = {
  boot_kss         = H({ { "wait", 100 } }, 1),
  boot_credit_kss  = H({ { "wait", 400 } }, 1),
  boot_credit_mizuki = H({ { "wait", 680 } }, 1),
  boot_prologue    = H({ { "wait", 1080 } }, 1),
  title            = H({ { "press", "start" }, { "wait", 300 } }, 1),
  title_menu       = H(TITLE_MENU, 60),
  highscore        = H(cat(TITLE_MENU, P("down", "down", "down", "a")), 120),
  continue_empty   = H(cat(TITLE_MENU, P("down", "a")), 120),
  -- a battery save (emu.py --sav): title > つづきから > ファイル1 until the board's first message (0x0CF). A slot
  -- whose checksum fails is wiped at boot ($84:C9AC), shows ---- and never gets there.
  continue_file1   = H(cat(TITLE_MENU, P("down", "a"), { { "msg", 0x072 } }, P("a"), { { "msg", 0x0CF } }), 60),
  continue_file2   = H(cat(TITLE_MENU, P("down", "a"), { { "msg", 0x072 } }, P("down", "a"), { { "msg", 0x0CF } }), 60),
  beginner         = H(cat(TITLE_MENU, P("down", "down", "a")), 200),
  player_count     = H(cat(AT("count"), { { "msg", 0x001 } }), 60),
  char_select      = H(cat(AT("p1char"), { { "msg", 0x003 } }), 60),
  human_cpu        = H(cat(AT("p1type"), { { "exec", 0x84DA59 } }), 60),
  cpu_level        = H(cat(AT("p1level"), { { "exec", 0x84DA59 } }), 60),
  name_entry       = H(cat(AT("p1name"), { { "exec", 0x84B5DE }, { "wait", 100 } }, P("a")), 60),
  name_entry_kata  = H(cat(AT("p1name"), { { "exec", 0x84B5DE }, { "wait", 120 } }, P("select")), 80),
  name_entry_daku  = H(cat(AT("p1name"), { { "exec", 0x84B5DE }, { "wait", 120 } }, P("select"),
                       { { "wait", 80 } }, P("select")), 80),
  char_select_p2   = H(cat(AT("p2char"), { { "msg", 0x004 } }), 60),
  play_days        = H(cat(AT("days"), { { "msg", 0x008 } }), 60),
  file_select      = H(cat(AT("file"), { { "msg", 0x073 } }), 60),
  -- all-CPU game on file 1: the game writes the battery save as it plays (run with NOSTOP=1 to let it go on)
  saved_game       = H(cat(NEWGAME({ save = true }), { { "msg", 0x0CF } }), 60),
  confirm          = H(cat(AT("confirm"), { { "msg", 0x00F } }), 150),
  opening          = H(cat(NEWGAME({ p1 = "human" }), { { "msg", 0x14B } }), 120),
  opening_page2    = H(cat(NEWGAME({ p1 = "human" }), { { "msg", 0x14B }, { "twait" },
                       { "wait", 16 }, { "tap", "a" } }), 150),
  turn_start       = H(cat(NEWGAME({ p1 = "human" }), { { "until", "a", { msg = 0x0CF } } }), 60),
  board_menu       = H(cat(NEWGAME({ p1 = "human" }), BOARD), 60),
  move_menu        = H(cat(NEWGAME({ p1 = "human" }), BOARD, P("a"), { { "msg", 0x147 } }), 60),
  slot             = H(cat(NEWGAME({ p1 = "human" }), BOARD, P("a"), { { "msg", 0x147 } }, P("a")), 60),
  party_menu       = H(cat(NEWGAME({ p1 = "human" }), BOARD, P("down", "a")), 60),
  party_effect     = H(cat(NEWGAME({ p1 = "human" }), BOARD, PARTY, P("down", "a", "a"),
                           { { "exec", 0x829D16 } }), 80),
  party_detail     = H(cat(NEWGAME({ p1 = "human" }), BOARD, PARTY, P("down", "a", "down", "a"),
                           { { "exec", 0x829D16 }, { "wait", 60 }, { "until", "a", 0x81A83E } }), 100),
  level_event      = H(cat(NEWGAME(), { { "land", 0xB05F }, { "exec", 0x82A311 } }), 42),
  board_status     = H(cat(NEWGAME({ p1 = "human" }), BOARD, P("b"), { { "exec", 0x81E578 } }), 80),
  ofuda_menu       = H(cat(NEWGAME({ p1 = "human" }), BOARD, P("down", "down", "a")), 60),
  look_around      = H(cat(NEWGAME({ p1 = "human" }), BOARD, P("down", "down", "down", "a")), 60),
  settings         = H(cat(NEWGAME({ p1 = "human" }), BOARD, P("down", "down", "down", "down", "a")), 60),
  ev_yokai         = event("yokai", 0x137),
  ev_yokai_choice  = event("yokai", 0x155),
  ev_battle        = cpu_event("yokai", 0x0E8),
  ev_shop          = event("shop", 0x0F1),
  ev_pit           = event("pit", 0x10C),
  ev_sleep         = event("sleep", 0x1E3),
  ev_poison        = event("poison", 0x1E2),
  ev_ofuda_slot    = cpu_event("ofuda", 0x114),
  ev_power_down    = cpu_event("power_down", 0x116),
  ev_power_up      = cpu_event("power_up", 0x115),
  -- Japan: p1 placed on a square of area 0-5 right after the new game's player init, before the board loads
  japan_area0      = H(cat(PLACED(0, 5, 3), BOARD), 60),
  japan_area1      = H(cat(PLACED(1, 8, 1), BOARD), 60),
  japan_area2      = H(cat(PLACED(2, 14, 5), BOARD), 60),
  japan_area3      = H(cat(PLACED(3, 5, 1), BOARD), 60),
  japan_area4      = H(cat(PLACED(4, 10, 2), BOARD), 60),
  japan_area5      = H(cat(PLACED(5, 3, 3), BOARD), 60),
  -- the last hour of the last day: the round ends into the ending (Enma's speech, the crowd, staff, results)
  ending           = H(cat(NEWGAME(), { { "msg", 0x0CF }, { "poke", HOUR, 11 }, { "msg", 0x202 } }), 120),
  ending_crowd     = H(cat(NEWGAME(), { { "msg", 0x0CF }, { "poke", HOUR, 11 }, { "msg", 0x128 } }), 120),
  ending_yokai     = H(cat(NEWGAME(), { { "msg", 0x0CF }, { "poke", HOUR, 11 }, { "msg", 0x129 }, { "wait", 400 } }), 1),
  -- Longer text changes when the crowd and the ten credit maps finish. Wait on the actual fades.
  ending_staff     = H(cat(NEWGAME(), { { "msg", 0x0CF }, { "poke", HOUR, 11 }, { "exec", 0x84E2A4 } }), 50),
  ending_results   = H(cat(NEWGAME(), { { "msg", 0x0CF }, { "poke", HOUR, 11 }, { "exec", 0x84E2D2 } }), 50),
  -- a 2-day game: the end of day 1 gives the mid-game report (0x11B)
  day_report       = H(cat(NEWGAME({ days = 2 }), { { "msg", 0x0CF }, { "poke", HOUR, 11 }, { "msg", 0x11B } }), 90),
  -- sub-screens
  -- Event screens print through the message printer's own {wait} (not a WAIT_PCS loop), so their presses repeat
  -- until the next message id shows (tools/probes/textwait.lua + msglog.lua): shop menu labels 0x12F-0x131,
  -- buy 0x0F4; battle 0x0E8 > attack 0x0EF > result 0x0F0 > 0x1FB; greeting 0x0EB > 0x1F5.
  ev_shop_menu     = event("shop", nil, cat(SHOP_MENU, { { "exec", 0x84DA59 } })),
  ev_shop_buy      = event("shop", nil, cat(SHOP_MENU, { { "until", "a", { msg = 0x0F4 } }, { "wait", 40 } })),
  ev_shop_sell     = event("shop", nil, cat(
                       { { "poke", 0x7F9E55, 17 }, { "poke", 0x7F9E56, 7 }, { "poke", 0x7F9E57, 0xFF },
                         { "poke", 0x7F9E74, 3, true } },
                       SHOP_MENU, { { "until", "a", 0x84DA59 } }, P("down", "a"), { { "wait", 180 } })),
  ev_shop_sell_empty = event("shop", nil, cat(SHOP_MENU, { { "until", "a", 0x84DA59 } }, P("down", "a"),
                         { { "wait", 180 } })),
  ev_battle_attack = event("yokai", nil, { { "msg", 0x155 }, { "until", "a", { msg = 0x0EF } }, { "wait", 60 } }),
  ev_battle_elements = event("yokai", nil, cat(PARTY4, { { "msg", 0x155 }, { "until", "a", { msg = 0x0ED } }, { "wait", 220 } })),
  ev_battle_end    = event("yokai", nil, { { "msg", 0x155 }, { "until", "a", { msg = 0x1FB } }, { "wait", 30 } }),
  ev_greet_pay     = event("yokai", nil, { { "msg", 0x155 }, { "wait", 60 }, { "tap", "down" }, { "wait", 20 },
                       { "until", "a", { msg = 0x0EB } }, { "wait", 60 } }),
  ev_greet_result  = event("yokai", nil, { { "msg", 0x155 }, { "wait", 60 }, { "tap", "down" }, { "wait", 20 },
                       { "until", "a", { msg = 0x0EB } }, { "until", "a", { msg = 0x1F5 } }, { "wait", 30 } }),
  party_use        = H(cat(NEWGAME({ p1 = "human" }), BOARD, P("down", "a"), { { "exec", 0x84DA59 } }, P("a")), 60),
  party_view       = H(cat(NEWGAME({ p1 = "human" }), BOARD, P("down", "a"), { { "exec", 0x84DA59 } }, P("down", "a")), 60),
  party_part       = H(cat(NEWGAME({ p1 = "human" }), BOARD, P("down", "a"), { { "exec", 0x84DA59 } },
                       P("down", "down", "a")), 60),
  ofuda_use        = H(cat(NEWGAME({ p1 = "human" }), BOARD, P("down", "down", "a"), { { "exec", 0x84DA59 } }, P("a")), 60),
  item_list        = H(cat(NEWGAME({ p1 = "human" }), BOARD,
                       { { "poke", 0x7F9E55, 6 }, { "poke", 0x7F9E56, 0xFF }, { "poke", 0x7F9E74, 2, true } },
                       P("down", "down", "a"), { { "exec", 0x84DA59 } }, P("a"),
                       { { "exec", 0x81F221 } }), 90),
  ofuda_discard    = H(cat(NEWGAME({ p1 = "human" }), BOARD, P("down", "down", "a"), { { "exec", 0x84DA59 } },
                       P("down", "a")), 60),
  settings_move    = H(cat(NEWGAME({ p1 = "human" }), BOARD, P("down", "down", "down", "down", "a"),
                       { { "exec", 0x84DA59 } }, P("a")), 60),
  settings_display = H(cat(NEWGAME({ p1 = "human" }), BOARD, P("down", "down", "down", "down", "a"),
                       { { "exec", 0x84DA59 } }, P("down", "a")), 60),
  settings_time    = H(cat(NEWGAME({ p1 = "human" }), BOARD, P("down", "down", "down", "down", "a"),
                       { { "exec", 0x84DA59 } }, P("down", "down", "a")), 60),
  settings_control = H(cat(NEWGAME({ p1 = "human" }), BOARD, P("down", "down", "down", "down", "a"),
                       { { "exec", 0x84DA59 } }, P("down", "down", "down", "a")), 60),
}

-- Exercise rare layouts with their real print routines, sizes and coordinates. Redirect the
-- initial title-menu draw in emulator memory only. Return to the title's normal input wait.
local windows = {
  sample_inventory = { 0x0B },
  sound_windows = { 0x6A, 0x6C },
  info_windows = { 0x67, 0x5A, 0x47, 0x45 },
  slot_window = { 0x44 },
}
if windows[SCENE] then
  -- 00E is an inline five-item list. Normal play builds the list in WRAM and uses 011 instead.
  if SCENE == "sample_inventory" then patch(0x82956E, { 0x0E, 0 }) end
  local code = {}
  for _, index in ipairs(windows[SCENE]) do
    for _, b in ipairs({ 0xA9, index, 0x10, 0x22, 0x93, 0x92, 0x82 }) do code[#code + 1] = b end
  end
  code[#code + 1] = 0x6B
  patch(0x82FC40, code)
  patch(0x84A374, { 0x22, 0x40, 0xFC, 0x82, 0xEA, 0xEA, 0xEA })
  SCENES[SCENE] = H(TITLE_MENU, 60)
end

-- Engine ------------------------------------------------------------------------------------------------------
-- scene_states.py --sav-cases boots each save with only SCENE_FLAG set: prove it loads by continuing file 1
if (not SCENE or SCENE == "") and SCENE_FLAG then SCENE = "continue_file1" end
if SCENE and SCENE ~= "" and not SCENES[SCENE] then error("warp.lua: no scene " .. tostring(SCENE)) end
local scene = SCENES[SCENE or ""]
local steps = scene and scene.steps or {}
local GAP = 12           -- idle frames after a press before the next press may go in
local PRESS_TIMEOUT = 60
local i, stepStart, readyAt, lastWait, lastMsg, msgSeen, execSeen = 1, 0, 0, -100, -1, {}, {}
local stopAt
local streakStart, lastPress = -100, -100
for _, pc in ipairs(WAIT_PCS) do
  L.on_exec(pc, pc, function()
    if L.frame - lastWait > 1 then streakStart = L.frame end
    lastWait = L.frame
  end)
end
local function on_msg() lastMsg = emu.getState()["cpu.a"] & 0xFFFF; msgSeen[lastMsg] = L.frame end
L.on_exec(0x82A34D, 0x82A34D, on_msg)
local textWait = -1  -- last frame the message printer reached a {wait} code ($82:A3A5)
L.on_exec(0x82A3A5, 0x82A3A5, function() textWait = L.frame end)
L.on_exec(0x829DB2, 0x829DB2, on_msg)
local execHooks = {}
local function want_exec(a)
  if not execHooks[a] then execHooks[a] = true; L.on_exec(a, a, function() execSeen[a] = L.frame end) end
end
for _, s in ipairs(steps) do
  if s[1] == "exec" then want_exec(s[2]) elseif s[1] == "until" and type(s[3]) ~= "table" then want_exec(s[3]) end
end

local function cheats()
  if FAST then poke(TEXT_AUTO, 40) end
end
if HOUR_OVERRIDE ~= nil then
  L.on_exec(0x829067, 0x829067, function() poke16(HOUR, HOUR_OVERRIDE) end)
end

local function run_step(n)
  local s = steps[i]
  if not s then return false end
  local k = s[1]
  if k == "press" then
    -- A press goes in on a fresh wait: an input loop that has been polling for 4+ frames and started after the
    -- last press (so a press never lands on the tail of the screen it just closed). A second press on the same
    -- screen (menu cursor moves), and screens whose loop is not in WAIT_PCS, get it after PRESS_TIMEOUT frames.
    if n < readyAt then return false end
    local fresh = n - lastWait <= 1 and streakStart > lastPress and n - streakStart >= 4
    if not fresh and n - stepStart < (s[3] or PRESS_TIMEOUT) then return false end
    L.press(s[2], 4); L.press("-", 2)
    lastPress = n + 5
    readyAt = n + 6 + GAP
  elseif k == "tap" then L.press(s[2], 4); L.press("-", 2); readyAt = n + 6 + GAP
  elseif k == "until" then  -- {"until", button, exec address} or {"until", button, {msg = id}}
    local seen = type(s[3]) == "table" and msgSeen[s[3].msg] or execSeen[s[3]]
    if not (seen and seen >= stepStart) then
      if n >= readyAt then L.press(s[2], 4); L.press("-", 2); lastPress = n + 5; readyAt = n + 45 end
      return false
    end
    readyAt = n + GAP
  elseif k == "wait" then if n - stepStart < s[2] then return false end
  elseif k == "msg" then if not (msgSeen[s[2]] and msgSeen[s[2]] >= stepStart) then return false end
  elseif k == "twait" then if textWait < stepStart or n - textWait < 4 then return false end  -- text waits for a button
  elseif k == "exec" then if not (execSeen[s[2]] and execSeen[s[2]] >= stepStart) then return false end
  elseif k == "poke" then if s[4] then poke16(s[2], s[3]) else poke(s[2], s[3]) end
  elseif k == "human" then for _, a in ipairs(CPU_FLAG) do poke16(a, 0) end
  elseif k == "place" then
    -- {"place", player, area, x, y}: the player's board area and square (object slot x = 2 * player):
    -- $7F:8300,x area (0-5 Japan regions, 6 hell; copy at $7F:8760,x), $7F:8B80,x / $7F:8C00,x square
    local o = 2 * s[2]
    poke16(0x7F8300 + o, s[3]); poke16(0x7F8760 + o, s[3]); poke16(0x7F8B80 + o, s[4]); poke16(0x7F8C00 + o, s[5])
  elseif k == "land" then patch(0x81CD95, { 0x4C, s[2] & 0xFF, s[2] >> 8 })
  elseif k == "square" then
    -- {"square", x, y}: as the landing code starts ($81:CD95, X = the player's object slot), put the player on
    -- board square (x, y) ($7F:8B80,x / $7F:8C00,x), so the game reads that square's own type and data. A shop
    -- forced by a jump instead had no shop data and blacked out (tools/boardmap.py lists the squares).
    local sx, sy, done = s[2], s[3], false
    L.on_exec(0x81CD95, 0x81CD95, function()
      if done then return end
      done = true
      local x = emu.getState()["cpu.x"] & 0xFFFF
      poke16(0x7F8B80 + x, sx); poke16(0x7F8C00 + x, sy)
    end)
  else error("warp.lua: bad step " .. tostring(k)) end
  L.log(string.format("step %d %s %s frame %d", i, k, tostring(s[2] or ""), n))
  i = i + 1
  stepStart = n
  return true
end

local warped = not scene  -- no SCENE: only cheats and the flag check (scene_states.py --sav-cases)
local last
L.on_frame(function(n)
  cheats()
  if scene and not warped then
    while run_step(n) do end
    if i > #steps then
      warped = true
      poke(MARK, 1)
      stopAt = n + scene.hold
      L.log("WARP " .. SCENE .. " frame " .. n)
    end
  end
  if warped and scene then poke(MARK, 1) end
  if stopAt and n >= stopAt and not NOSTOP then L.stop() end  -- NOSTOP: a later script (viewer.lua) ends the run
  if SCENE_FLAG then
    local ok = warped and peek(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
