# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (phase 1 recon passed 2026-12-20). Last build: build.py stub copies the clean ROM (identity), smoke ok.
- **Done:** Phase 0 setup (check `python -X utf8 tools/doctor_check.py`). Phase 1 recon (check `python -X utf8 tools/recon_check.py`):
  encoding + `tbl/jp.tbl`, control codes, main 519-message table (roundtrip), the other text blocks and their 16-bit
  pointer tables (`docs/re/text.md`), asset directory `$8C:8000` and the compression format with a verified
  decoder/encoder `tools/kss.py` (`docs/re/compression.md`), free-space candidates (`docs/re/freespace.md`),
  graphics-text survey G1-G9 (`docs/re/graphics.md`; credit/prologue pages are tile maps in bank `$A6` over asset 0x238).
- **Next (phase 2):** debug tool to reach any scene from a cold boot (`references/emulator-qa.md` §Debug tool):
  find the game-state RAM (current scene/mode, player count, turn, board position, day, money/HP) and a warp; scenes to
  cover: boot pages, title, file menu, name entry, opening dialogue, board (each area: hell, Japan map), battle, item and
  party menus, shop/event screens, ending, staff credits, high score. Start from `work/play/p1` (a 2-player game on
  its first board turn; states in that folder are scratch, not committed). Useful RAM: text buffers `$7F:9E00-9F50`
  (names), map buffer `$7F:2220`.
- **Open questions for later phases:** which screen uses the 8x16 font asset 0x213 (G9); readers of the minor text
  tables (corrupt-and-boot in phase 4); main text bank `$82` has only 0x3C2 bytes free, so English needs a relocated
  message block (phase 5); kanji still marked guess in `text.md`.
- **Open bugs:** none.
- **Waiting on the user:** keyboard input in the Mesen GUI not confirmed (unattended run; headless input works via selfcheck). Not blocking.
