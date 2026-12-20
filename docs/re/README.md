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
| `text.md` | encoding, font, control codes, main table, other text blocks and pointer tables, vertical text pages | verified (some kanji and the readers of the minor tables still guesses) |
| `compression.md` | asset directory `$8C:8000`, compression format, decoders | verified (font byte-exact, 619/619 assets round-trip) |
| `freespace.md` | free-space candidates, expansion plan | candidates only, not trap-tested |
| `graphics.md` | graphics-text survey G1-G9 | verified sources for G2-G7; G9's screen unknown |

Recon tools: `tools/assets.py`, `tools/kss.py`, `tools/tablescan.py`, `tools/ptrfind.py`, `tools/freespace.py`,
`tools/packsweep.py`, `tools/msgdump.py`, `tools/findstr.py`, `tools/rangedump.py`, `tools/fontsheet.py`; Lua probes
`tools/probes/assetlog.lua` (asset loads, WRAM dump) and `tools/probes/maplog.lua` (pre-built tile-map copies).
Phase-1 check: `python -X utf8 tools/recon_check.py`.
