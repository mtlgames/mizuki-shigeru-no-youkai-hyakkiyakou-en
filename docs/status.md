# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check — not started. Phase 6 passed 2026-12-21 (check
  `python -X utf8 tools/phase6_check.py`: lint, story chapters regenerated and matched to the reviewed manifest,
  story gate, batch review coverage of every batch id + a disposition for every Critical/Important, graphics row
  statuses, previews). Phase-6 review fixes (2026-12-21): lint now requires English for any shown entry with
  printable content (fullwidth ＨＰ／？ＢＧＭ too), which caught 5 empty entries (fix4.tsv: HP counters, ?????,
  Music/Effects); story re-review of the 3 changed chapters, 82:013FB7 fixed (fix5.tsv); 10/10 ok again.
  - Text DONE: all 970 entries translated (wave 0 + b001-b006 by translator agents), `batches.py lint` 0 problems.
    Batch reviews by codex (`tools/review.py batch work/review/bNNN.txt --out work/review/bNNN.md`): all
    Critical/Important fixed (work/review/fix1-5.tsv) or waived (docs/polish.md, D10 abbreviations). Story pass
    (`sh tools/story_pass.sh`): 10/10 chapters `ok`. Minors wait in docs/polish.md for the polish pass.
    Re-run `sh tools/story_pass.sh` after any script edit (a changed chapter loses its verdict and phase6_check
    fails until it is reviewed). work/tl/b002/b006.out.tsv are historical: `batches.py check b001..b006` fails on 5
    rows that fix2.tsv later corrected; the merged script is the truth.
  - Open from the phase-6 review (Minor): 82:014886 charm legend reading (docs/polish.md, trace slot 1EF in
    phase 8); graphics rows have no clear-rectangle/boundary check yet (rectcover.py per redrawn row; do it with
    the phase-8 graphics tour).
  - Graphics: `tools/gfx.py` (rows -> Patch: asset replacements + ROM writes; `preview` -> gfx/out/Gn.png,
    `rom` -> build/hyakkiyakou_gfx.sfc = original JP text + graphics, assets recompressed in place or into the
    pool $B2-$B3 + $BE-$BF, first fit, directory repointed). English in `gfx/text.tsv`, status in `gfx/rows.tsv`.
    All rows DONE, each checked in a cold boot of the graphics ROM: G2/G3 credits, G4 prologue, G6 copyright
    plate, G9 staff pages (page 1 in game, all previewed), G10 hour banners (Hour of the Rat in game), G11 shop
    plates (ev_shop_buy), G13 results signs (ending_results). Layout choices: D11.
  - Decoder fix: KSS op T=7 is "skip n words", not "end" (`docs/re/compression.md`); `kss.decompress_mask`,
    `romimg.Block.mask`, `kss.compress(data, mask)`. Identity build and marker gate re-run green after it.
  - Phase 7 must: insert the English script (marker.insert pipeline with real text), apply `gfx.patches()` via
    `gfx.apply(rom, p, gfx.pool_relocator())` (pool: B2-B3, BE-BF; B0-B1 text, B4-BB:8000-BFFF font, BC-BD VWF),
    try widening the D10 cells, and treat vars.tsv kind D (2-digit ally uses count, 82:01427E) as a QA watch item.
    Note G10 writes the whole `$7E:8000-$83FF` buffer (the WRAM font area): the text box after the banner was
    unchanged in the JP gfx ROM; recheck once the VWF build is in.
  - Phase 8 watch items: G11 element pictograms (find the screen that reads `$81:87D0`, docs/re/graphics.md),
    G11 Items plate (shop sell with something to sell), G9 pages 2-10 and the other eleven hour banners in game.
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
- **Next (phase 7):** set phase 7's check in docs/status.json (one command: build with English script + gfx
  patches, `batches.py lint`, control codes, `romdiff.py` allowed ranges incl. the gfx pool and the gfx ROM
  writes listed by `python -X utf8 tools/gfx.py list`), then build and smoke. See the phase-7 bullet above.
  Earlier guidance still holds for phase 7: preserve four-cell name slots, byte 3 in type lines,
  day/movement formatting, copy bounds, menu bearings and level divider; allow an extra page in 14F.
- **Coverage:** The width gate covers the exported marker groups. The later translated build needs
  dynamic variable expansion and full text coverage, graphics re-import, visual QA and playtesting.
- **Open bugs:** none.
- **Waiting on the user:** keyboard input in the Mesen GUI not confirmed (unattended run; headless input works via
  selfcheck). Not blocking. D11 graphics layout defaults (hour banners, wide Spirit Power plate, element
  pictograms, stacked sign capitals) are agent choices; say if you want any of them done differently.
