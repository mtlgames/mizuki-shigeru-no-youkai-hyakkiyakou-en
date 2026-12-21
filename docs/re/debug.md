# Game state, flow and the debug tool (phase 2, 2026-12-21)

How the game runs, the RAM and code the warp script (`tools/debug/warp.lua`) and string viewer
(`tools/debug/viewer.lua`) depend on, and how each was proven. Addresses: CPU bus; DB is `$7F` in most game code,
so an absolute `$7006` in a listing is `$7F:7006`, while direct-page `$48` is `$7E:0048`.

## Flow: tasks, not a mode byte (verified: disassembly of reset `$80:8000` and the scheduler `$80:824E`)
- Reset starts a cooperative scheduler with 11 task slots (`$00+2n` state, `$18+2n` saved SP, one 256-byte stack
  each from `$1EFF` down). `JSL $80821B` with A = slot starts a task (entry table `$80:82A8`, stacks `$80:8292`);
  `JSL $8081E6` yields one frame. Task 4 (`$80:90ED`) is the boot/title/game flow; tasks 2, 8-14 are helpers.
- The flow is straight-line code: boot pages, title, then `JSL $84A360` (title menu). There is no scene id to poke,
  so warps replay the game's own inputs and wait on its own code (below) instead.
- Title menu `$84:A360`: choice in `$7F:7006` (0 じょうれん `$84:A61A`, 1 つづき `$84:A4A7`, 2 しょしんしゃ
  `$84:A3C0` sets `$7F:70F8`=1, 3 ハイスコア `$84:A3C9`), via the table `$84:A3B8`.
- New game `$84:A623`: players `$7F:70EC` (2 x count), CPU flags per player `$7F:8C80,x` (x = 2 x player; written
  from the にんげん/おまかせ menu at `$84:A8FA`), opening advisor message 0x14B at `$84:A987`.

## RAM
| Address | Meaning | Proof |
|---|---|---|
| `$7F:70F4` | hour of the day, 0-11 (12 rounds of all players a day) | ramsearch over a CPU game (0,0,1,2,3 at rounds 1-4); poking 11 at turn 1 ends the game into the ending (`ending` scene) |
| `$7F:70F0` | text display speed (0 Fast, 1 Normal, 2 Slow) | code `$82:A73A` indexes `$82:A764,x` frames/char (corrected in phase 8; `$7F:70F6` is total play days, `$7F:70F2` is current day) |
| `$7F:8C80,x` | player x/2 is CPU (nonzero) | code: every input wait checks it; clearing it on a CPU turn makes the screen wait for a button (`ev_*` scenes) |
| `$7F:7BBA` | text page auto-advance: 0 waits for a button, n waits n frames | code: `{wait}` handler `$82:A3A5`; FAST=1 / viewer |
| `$7F:7B8A` | preset menu choice for CPU menus (menu `$84:D9C6` walks the cursor to it) | code |
| `$7F:00E4,x` / `$00:00E4,x` | joypad copy per player (code reads it both ways) | `tools/probes/padread.lua` |
| `$7E:0048` | landing square type (low 5 bits) after `JSL $81F35B` | code `$81:C706`, `$81:CD95` |
| `$7E:1FFC` | **warp marker** (warp.lua's MARK): no game code writes it | `watch.lua` on `$7E:1FF0-1FFF` over 65000 frames of a 1-day CPU game from a cold boot (`--mash 40`): one write only, the reset RAM clear at frame 1 (`$80:8029`, value 0) |
| `$7F:8300,x` | player x/2's board area: 0-5 Japan regions, 6 hell (copy at `$7F:8760,x`) | ramsearch over a CPU game (6,6,6,5,5 as player 1 left hell); new-game init `$84:A9C3` sets all to 6; `japan_area*` scenes poke it |
| `$7F:8B80,x` / `$7F:8C00,x` | player x/2's square (x, y) on that area's map | init `$84:A9DB-AA08` (hell squares 2,2 / 9,9 / ...); `$81:F35B` reads the square through them; `japan_area*`, `ev_shop` |
| `$7F:9C04` | the area being shown (indexes the area table `$8B:801C`) | code `$81:F35C` |
| `$7F:0202` (`$00:0202`) | file in use, 0 or 1 (indexes the save-slot table `$84:BD5D`) | code `$84:BB33` |

## Board maps (verified: `tools/boardmap.py` grids match the screens)
Area table `$8B:801C`, 4 bytes per area (0-6): `[ptr+2]` is a 16-bit pointer (same bank) to the map, `map[0]` = width,
square (x, y) = `map[2 + y*width + x]`, low 5 bits = square type (0x10-0x15 shops, 0x16-0x1F markers/paths).
`python -X utf8 tools/boardmap.py 6` prints hell's grid; `--find 0x10-0x15` lists shop squares (hell: (6,1), (7,4),
(4,7)). Forcing a shop by jumping to `$81:D5F8` gave a shop with no data that blacked out: `ev_shop` instead moves the
landing player onto hell's real shop square (7,4) as the landing code starts (`{"square", 7, 4}`).

## Battery save (verified: `tools/debug/save.py`, `tools/debug/save_layout.py`)
8 KiB SRAM at `$70:0000`. Header "YOKAI J2" (`$80:833A`; a mismatch wipes all of SRAM). File 1 slot at `$70:0008`,
file 2 at `$70:0FC8`; a high-score table at `$70:1F88` (0x50 bytes, sum at `$70:1FD8`). A slot is written by
`$84:BB31` at the start of a game and after each hour: used flag, `$7F:70EA` x 0xA9A, names `$7F:9F48` x 0x30, 4 player
records x 15 words, `$7F:9E44` x 0x38, then a 16-bit byte sum of +0..+0xFBD at +0xFBE. Boot (`$84:C9AC`) zeroes any
slot whose sum fails; its file then shows "----" and Continue starts a new game instead. The base save
`work/saves/base_file1.srm` is game-written (`saved_game` scene); `tools/debug_check.py` makes the edited saves and
boots each with `--sav-cases` (warp.lua `continue_file1`: title > つづきから > ファイル1 until the board's 0x0CF).
A save with one byte changed and no checksum fix fails that check (it falls through to a new game).

## Text output (verified: `tools/probes/msglog.lua` logs each message id with its caller)
- Main-table messages print through `$82:A34D` (A = id; boxes, menus, dialogue) and `$82:9DB2` (window labels
  built by `$82:9390`). Both hooks feed warp.lua's `msg` steps and the viewer.
- `{wait}` (FD) handler `$82:A3A5`: waits `$7BBA` frames or calls `$80:9402` (wait for a button; CPU players wait
  60 frames instead). `$80:9453`: wait for a button, at most 300 frames (after the opening advisor's lines).

## Input waits (warp.lua WAIT_PCS; `tools/probes/padread.lua`)
`$80:9193/9196` boot pages and title (start skips the boot pages), `$80:940E-941D` wait for a button (character
select, play days, dialogue), `$80:9479` timed wait, `$84:DA59` the menu loop (`$84:D9C6`/`$84:D9CB`; returns the row
in A, carry set = chosen), `$80:EC8B` board, `$84:B424` name-entry keyboard helper (also reads the mouse:
`$7F:9D38`). The name-entry keyboard has no per-frame poller in that list: warp.lua waits for `$84:B5DE` (keyboard
drawn) and then presses on a timeout.

## Board, landing events (verified: forcing each target, `tools/probes/forceland.lua`, messages logged)
- Movement and landing: `JSR $81C46F` from `$81:BC9D`. After the last step, `$81:CD95` reads the square type
  (`JSL $81F35B` -> `$48`): types `0x10-0x15` are shops (`$81:D5F8` -> `JSL $81DC0B`), lower types roll an event
  with the RNG `JSL $80E203` (A = range) and weights `$84:D71E` by area `$7F:9C04`.
- Event entry points (bank `$81`): yokai encounter `$D105` (0x137, then 0x155 力くらべ/あいさつ, battle 0x0E8...),
  shop `$D5F8` (0x0F1), pitfall `$D2CE` (0x10C), sleep gas `$D2D5` (0x103, 0x1E3), poison gas `$D321` (0x0FF,
  0x1E2), ofuda slot `$CEC9` (0x0CC, 0x114), spirit power down `$D36D` (0x018, 0x116), up `$D4BB` (0x019, 0x115).
- warp.lua's `land` step writes `JMP $<target>` over `$81:CD95` in the emulator's ROM copy (never the build), so
  the first landing of the game runs that event.

## Ending (verified: `ending*` scenes)
Hour 11 on the last day: the round ends into Enma's throne room (0x202, 0x1FF-0x1FC), the yokai crowd (0x128,
0x129), ten staff/credits pages, then the results screen (PLAYER 1-4 bars, scores), then the boot sequence again.
Phase 5 replaced fixed waits with execution gates at $84:E2A4 and $84:E2D2. This corrects the old
ending_staff shot (crowd) and ending_results shot (staff). See `work/qa/marker/` for updated proofs.

## Event screens: text waits, not WAIT_PCS
Shop, battle and greeting text stops at the printer's `{wait}` without a WAIT_PCS loop, so warp.lua's gated `press`
falls back to its timeout and can land while text still prints. Those scenes wait on message ids with `until`
(battle 0x0E8 > 0x0EF > 0x0F0 > 0x1FB; greeting 0x0EB > 0x1F5; shop buy 0x0F4) or on the `{wait}` itself (`twait`
step, hook `$82:A3A5`; `tools/probes/textwait.lua` logs it): the shop greeting 0x0F1 stops at two `{wait}`s before
the 買う/売る/やめる menu. 0x12F-0x131 are the buy screen's labels, not the menu's.

## Not mapped yet
How players leave hell in play (the scenes place them with `place`), the meaning of most player-record words
(spirit power, party; `save.py show` prints them raw), the beginner mode flow. Add them here when a scene needs them.
