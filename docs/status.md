# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract — PASSED 2026-12-21 (`python -X utf8 tools/extract_check.py` exits 0). Next is phase 5,
  Engine spike and marker build. Last build: `build.py` unpack/repacks every asset block; output byte-identical
  to the dump (SHA-1 a8f5a561...), smoke + warps title/opening/board_menu ok.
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
  Phase 4 extract (check `python -X utf8 tools/extract_check.py`): `tools/extract.py` manifest defines 9 text
  blocks and writes `script/*.json` (`ensure_ascii=False`, `indent=1`, LF, preserving existing `en` fields):
  81_prefectures 46, 82_messages 522 (519 slots + 3 unpointed pieces), 82_events 74 (27 unique F311 + 47 F53E),
  84_yokai 72, 84_items 48 (45 slots + 3 unpointed), 84_charms 47, 84_skills 80, A5_effects 72, 80_names 5
  = 966 entries; every entry roundtrips `encode(decode(bytes)) == bytes`, pointer slots verified, every declared
  range fully covered by entries + named non-text spans (`tests/test_extract.py`, 5 tests). Corrected phase-1
  recon: `$81:F9AF` is a two-level index (7 slots -> 6 region subtables + 1-entry hell table `$81:FB0A` -> 0xFB0C 地獄;
  0xFB0A is a pointer word, not text); F311 has 28 slots including the four at F341; D09D has 45 slots including
  ひすい; D26C has 47 slots (D294 is entry 0x14 of the same table); 0x2EA is the **default high-score table** copied
  to SRAM `$70:1F88` (5x16-byte records with 4-cell names), not default character names. All guessed kanji confirmed
  in context (0x1A3 鐘 is an unused glyph, F1 A3 occurs nowhere in ROM). Reader traces with corrupt-and-boot (details
  `docs/re/text.md` §Readers traced): main, F311, F53E, D09D, D26C, D73A, 81 index+subtable, 80 high-score names
  verified; `$84:8EBC` yokai detail reader at `$81:A83E` static-verified only (screen needs party yokai, not in stock
  scenes); `$A5:E35C` reader branch is unreachable/dead (all 4 call sites pass A>=0x48; probe never hits read).
- **Next (phase 5):** Engine spike and marker build. Decide font/VWF (renderer draws into 2bpp bitmap at $7E:2000
  with pixel x $D818: VWF plan in `docs/re/text.md`); main bank $82 has only 0x3C2 bytes free, so plan a relocated
  message block using `tools/extract.py`'s manifest and `script/*.json` ids/slots; build marker ROM replacing every
  line with `[id] The quick brown fox...`, boot/tour every box (any Japanese left = missed extract, e.g. check
  84_yokai detail screen with party data and the unpointed strings), exclude non-text, and measure every text
  group in-game with shots so `boxes.py` exits 0 (width gate before translating).
- **Open questions for later phases:** G9 (8x16 font asset 0x213) screen unknown; G10-G12 (hour banner, shop labels,
  battle panels) sources not found yet (`docs/re/graphics.md`); `$84:8EBC` detail screen not reached yet (verify
  corrupt-and-boot with a party yokai); `$A5:E35C` dead table decision (translate or leave); 3 unpointed item names
  and 3 unpointed main-text pieces in `script/` (decide keep/translate at insert); main table 074-076 kana name-entry
  grids need English A-Z grid; high-score names are fixed 4-cell NUL-padded slots.
- **Open bugs:** none.
- **Waiting on the user:** keyboard input in the Mesen GUI not confirmed (unattended run; headless input works via
  selfcheck). Not blocking.
