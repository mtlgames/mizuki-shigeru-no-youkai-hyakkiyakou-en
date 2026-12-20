# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| `text.md` | encoding, font, control codes, main table, other text blocks and pointer tables, vertical text pages, phase-4 extraction/coverage/reader traces | verified (phase 4 roundtrip + coverage in `tests/test_extract.py`; guessed kanji confirmed; readers corrupt-and-boot verified except `$84:8EBC` screen not reached and `$A5:E35C` dead branch) |
| `compression.md` | asset directory `$8C:8000`, compression format, decoders, identity repack (`tools/romimg.py`) | verified (font byte-exact, 619/619 assets round-trip, identity build byte-identical) |
| `freespace.md` | free-space candidates, expansion plan | candidates only, not trap-tested |
| `graphics.md` | graphics-text survey G1-G12 | verified sources for G2-G7; G9's screen unknown; G10-G12 sources not found yet |
| `debug.md` | game flow (tasks), RAM, input waits, landing events, board maps, battery save, the debug tool | verified (phase 2 scenes and save checks) |

Recon tools: `tools/assets.py`, `tools/kss.py`, `tools/romimg.py`, `tools/tablescan.py`, `tools/ptrfind.py`, `tools/freespace.py`,
`tools/packsweep.py`, `tools/msgdump.py`, `tools/findstr.py`, `tools/rangedump.py`, `tools/fontsheet.py`; Lua probes
`tools/probes/assetlog.lua` (asset loads, WRAM dump) and `tools/probes/maplog.lua` (pre-built tile-map copies).
Phase-1 check: `python -X utf8 tools/recon_check.py`.

Phase-3 check: `python -X utf8 tools/identity_check.py` (unpack/repack identity build; `tests/test_identity.py`).

Debug tools (phase 2): `tools/debug/warp.lua` (scenes in `tools/debug/scenes.tsv`), `tools/debug/viewer.lua` (string
viewer), `tools/debug/save.py` + `save_layout.py` (battery save editor), `tools/boardmap.py` (board square grids);
probes `tools/probes/msglog.lua`, `textwait.lua`, `padread.lua`, `forceland.lua`. Phase-2 check:
`python -X utf8 tools/debug_check.py`.
