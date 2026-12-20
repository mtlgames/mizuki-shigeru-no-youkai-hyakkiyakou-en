# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract (phase 3 identity build passed 2026-12-21). Last build: build.py unpack/repacks every asset
  block; output byte-identical to the dump (SHA-1 a8f5a561...), smoke + warps title/opening/board_menu ok.
- **Done:** Phase 0 setup (check `python -X utf8 tools/doctor_check.py`). Phase 1 recon (check `python -X utf8 tools/recon_check.py`):
  encoding + `tbl/jp.tbl`, control codes, main 519-message table (roundtrip), the other text blocks and their 16-bit
  pointer tables (`docs/re/text.md`), asset directory `$8C:8000` and the compression format with a verified
  decoder/encoder `tools/kss.py` (`docs/re/compression.md`), free-space candidates (`docs/re/freespace.md`),
  graphics-text survey (`docs/re/graphics.md`).
  Phase 2 debug tool (check `python -X utf8 tools/debug_check.py`, about 15 min at 4 jobs): `tools/debug/warp.lua`
  reaches the 68 scenes of `tools/debug/scenes.tsv` from a cold boot with no save or playthrough (boot pages, title,
  high score, setup screens, name entry, opening, board menus and sub-menus, Japan areas 0-5, every landing event,
  shop buy/sell, battle, greeting, mid-game report, ending, staff page, results), states + proof shots in
  `work/states/`. Battery save editor `tools/debug/save.py` (layout and checksum in `docs/re/debug.md`); edited saves
  pass `--sav-cases` and a corrupt one fails it. String viewer `tools/debug/viewer.lua` prints any main-table id in the
  opening advisor's box. Notes: `docs/re/debug.md`.
  Phase 3 identity build (check `python -X utf8 tools/identity_check.py`): `tools/romimg.py` parses all 693 asset
  directory entries (639 packed over 619 unique streams, 1 raw asset, 53 WRAM) and decodes every block; `repack()`
  re-emits unchanged streams, rewrites the directory from the parsed entries and re-decodes every block from the
  output. Rebuilt ROM byte-identical to the dump (SHA-1 a8f5a561072f4f5913dc001877863656ecd09f11);
  `tests/test_identity.py` + identity_check verify all 619 blocks round-trip through `kss.compress()`.
- **Next (phase 4):** Extract to the repo's text format (`script/`, JSON per `references/pipeline.md`): decode every
  text range in `docs/re/text.md` through `tbl.py`, roundtrip test (`encode(decode())` gives the original bytes) and
  full text-range coverage; confirm the guessed kanji in context; trace readers of the minor tables by corrupt-and-boot.
- **Open questions for later phases:** which screen uses the 8x16 font asset 0x213 (G9); sources of the hour banner,
  shop labels and battle panels (G10-G12); readers of the minor text tables (corrupt-and-boot in phase 4; the viewer
  covers only the main table); main text bank `$82` has only 0x3C2 bytes free, so English needs a relocated message
  block (phase 5); kanji still marked guess in `text.md`.
- **Open bugs:** none.
- **Waiting on the user:** keyboard input in the Mesen GUI not confirmed (unattended run; headless input works via selfcheck). Not blocking.
