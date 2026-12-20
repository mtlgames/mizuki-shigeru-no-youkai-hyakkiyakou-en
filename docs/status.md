# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build — PASSED 2026-12-21. Next is phase 6, Translate.
  `python -X utf8 tools/marker_check.py` exited 0. Smoke passed, 38 cold-boot scenes reached,
  53 groups matched in-game, 95 printable ASCII characters verified and boxes.py found 0 problems.
  Marker ROM `build/hyakkiyakou_marker.sfc` (2 MiB, SHA-1 9f9c7cf93854f192cb4cb49a80ddf8f3037b7e1d).
  `python -X utf8 build.py --marker` builds the stress ROM. The default build still gives the original bytes.
- **Done:** Phase 0 setup (check `python -X utf8 tools/doctor_check.py`). Phase 1 recon (check `python -X utf8 tools/recon_check.py`):
  encoding + `tbl/jp.tbl`, control codes, main 519-message table (roundtrip), the other text blocks and their 16-bit
  pointer tables (`docs/re/text.md`), asset directory `$8C:8000` and the compression format with a verified
  decoder/encoder `tools/kss.py` (`docs/re/compression.md`), free-space candidates (`docs/re/freespace.md`),
  graphics-text survey (`docs/re/graphics.md`).
  Phase 2 debug tool (check `python -X utf8 tools/debug_check.py`, about 15 min at 4 jobs): `tools/debug/warp.lua`
  reached the original 68 scenes from a cold boot with no save or playthrough (boot pages, title,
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
  verified. Phase 5 reached the remaining party-only readers.
  Phase 5 added four type labels ($84:8E80), bringing extraction to **970 entries**, and confirmed the
  A5 effect table is live via $81:8A23. Marker uses original Latin VWF art, both bitmap printers, relocated
  pools in B0/B1, three Latin input grids, and per-slot tags. Layouts, hooks and exceptions in
  `docs/re/marker.md`. Ten extra debug scenes (78 now), corrected staff/results warps. The marker tour
  stores cold-boot proofs and measured lines under `work/qa/marker/`. The old phase 2 states aren't updated.
- **Next (phase 6):** Translate batches using the measured `docs/boxes.tsv` and `tools/latin.py` metrics.
  Use `tools/marker.py` group and exclusion rules. Preserve four-cell name slots, byte 3 in type lines,
  day/movement formatting, copy bounds, menu bearings and level divider. Allow an extra page in 14F.
  Use the harness review setting (D9). Redraw graphics per `docs/re/graphics.md`, including all ten staff
  maps, all twelve hour banners, both copies of the shop sheet and the newly seen G13 result signs.
- **Coverage:** The width gate covers the exported marker groups. The later translated build needs
  dynamic variable expansion and full text coverage, graphics re-import, visual QA and playtesting.
- **Open bugs:** none.
- **Waiting on the user:** keyboard input in the Mesen GUI not confirmed (unattended run; headless input works via
  selfcheck). Not blocking.
