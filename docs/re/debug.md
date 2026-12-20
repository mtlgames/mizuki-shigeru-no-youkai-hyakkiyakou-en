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
| `$7F:70F0` | days chosen (1) | guess: equals the play-days entry |
| `$7F:8C80,x` | player x/2 is CPU (nonzero) | code: every input wait checks it; clearing it on a CPU turn makes the screen wait for a button (`ev_*` scenes) |
| `$7F:7BBA` | text page auto-advance: 0 waits for a button, n waits n frames | code: `{wait}` handler `$82:A3A5`; FAST=1 / viewer |
| `$7F:7B8A` | preset menu choice for CPU menus (menu `$84:D9C6` walks the cursor to it) | code |
| `$7F:00E4,x` / `$00:00E4,x` | joypad copy per player (code reads it both ways) | `tools/probes/padread.lua` |
| `$7E:0048` | landing square type (low 5 bits) after `JSL $81F35B` | code `$81:C706`, `$81:CD95` |
| `$7E:1FFC` | **warp marker** (warp.lua's MARK): no game code writes it | `watch.lua` on `$7E:1FF0-1FFF` over a whole 1-day CPU game from a cold boot: no writes (see status) |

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
0x129), a staff/credits text page, then the results screen (PLAYER 1-4 bars, scores), then the boot sequence again.

## Not mapped yet
Save layout and checksum (the つづき path), the Japan map areas and how players leave hell, player record layout
(position, spirit power, party), the beginner mode flow. Add them here when a scene needs them.
