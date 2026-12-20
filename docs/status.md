# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate — in progress. Check `python -X utf8 tools/phase6_check.py` (lint, story gate, batch
  review reports, graphics rows; exits 1 now only on graphics rows G9 G10 G11 G13).
  - Text DONE: all 970 entries translated (wave 0 + b001-b006 by translator agents), `batches.py lint` 0 problems.
    Batch reviews by codex (`tools/review.py batch work/review/bNNN.txt --out work/review/bNNN.md`): all
    Critical/Important fixed (work/review/fix1-3.tsv) or waived (docs/polish.md, D10 abbreviations). Story pass
    (`sh tools/story_pass.sh`): 10/10 chapters `ok`. Minors wait in docs/polish.md for the polish pass.
    Re-run `sh tools/story_pass.sh` after any script edit (a changed chapter loses its verdict).
  - Graphics: `tools/gfx.py` (rows -> Patch: asset replacements + ROM writes; `preview` -> gfx/out/Gn.png,
    `rom` -> build/hyakkiyakou_gfx.sfc = original JP text + graphics, assets recompressed in place or into the
    pool $BE-$BF with the directory repointed). English in `gfx/text.tsv`, per-row status in `gfx/rows.tsv`.
    Done and checked in a cold boot: G2/G3 credits, G4 prologue, G6 copyright plate. Left: G9 staff credits,
    G10 hour banners, G11 shop/element labels, G13 results signs (notes in gfx/rows.tsv). Then phase 6 passes.
  - Phase 7 must: insert the English script (marker.insert pipeline with real text), apply `gfx.patches()` via
    `gfx.apply(rom, p, relocator)` (pool shared with nothing else: B0-B1 text, B4-BB font), try widening the
    D10 cells, and treat vars.tsv kind D (2-digit ally uses count, 82:01427E) as a QA watch item.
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
- **Next (phase 6):** finish graphics rows G9, G10, G11, G13 in `tools/gfx.py` (one function per row, add to
  ROWS, English in gfx/text.tsv, set gfx/rows.tsv to `redrawn` only after a cold-boot shot via
  `python -X utf8 tools/gfx.py rom` + warp: `ending_staff`, `turn_start`, `ev_shop_buy`, `ending_results`).
  Include all ten staff maps, all twelve hour banners and both copies of the shop sheet (0xED/0xEF block and
  0xEE). Then `python -X utf8 tools/phase6_check.py` exits 0 -> flip phase 6.
  Earlier guidance still holds for phase 7: preserve four-cell name slots, byte 3 in type lines,
  day/movement formatting, copy bounds, menu bearings and level divider; allow an extra page in 14F.
- **Coverage:** The width gate covers the exported marker groups. The later translated build needs
  dynamic variable expansion and full text coverage, graphics re-import, visual QA and playtesting.
- **Open bugs:** none.
- **Waiting on the user:** keyboard input in the Mesen GUI not confirmed (unattended run; headless input works via
  selfcheck). Not blocking.
