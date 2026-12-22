# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Human QA round 1 (2026-12-22):** reports 001 and 002 (`work/qa/human/`) fixed, waiting for the user's check.
  - 001: with no input at boot the game plays 15 story pages; pages 2-15 were missed by the phase-1 survey (every tour
    pressed Start) and turned to garbage when their shared tile sheet was redrawn. All 15 are English now
    (`docs/re/graphics.md` G14, tour job `gfx_intro`).
  - 002: default names are full (Yukinko, Kappa, Hitotsume, Karakasa) through one-byte name codes (`docs/re/text.md`,
    D13). Names a player types are still 4 letters at most; an old save keeps the short names it stored.
  - Found by the visual QA of that build and fixed: scores right-aligned, `Assists` clear of its window border, charm
    shop stat values in one column.
  - Build SHA-1 `0e77e8c5907bd0f5ef3f6a88ea0ff6eec01b04ef`. Full re-tour 114/114, text coverage 951/951, centring 42/42,
    phase 6 and marker checks pass (marker SHA-1 `fcac7f584a9df362b63801009dff71fad7a94465`), stress saves load. Every sheet
    that changed was reviewed by `translate-retro-game:visual-qa` agents (one pass). This replaces the phase-8 waiver.
    The counts in the older notes below are from the phase-8 build.
  - Open question for the user: typed names could go up to 7 letters (8-byte slots) with more engine work.
  - **The v1.0 zip in `release/` predates all of this: rebuild it with `tools/release.py` before publishing.**
  - `recon_check.py` fails on a stale string ("Not yet reached" left `docs/re/graphics.md` in phase 5, `1103e92`).
- **Phase:** 9. Release - built and verified 2026-12-21, NOT published (never run `gh release create` without the user).
  `python -X utf8 tools/release.py --version 1.0` exits 0 -> `release/Hyakkiyakou_EN_v1.0.zip` (BPS patch + patch_README.md;
  patch re-applied byte-identical, `patchaudit` found no original data; build SHA-1 changed from the phase-8 one).
  - Release-time fix: the BPS carried one 64-byte run of original data (relocated asset stream at `$B3:8000`). `kss.compress`
    now takes `max_lit` (relocated streams use short literal ops and a split first run; `tools/gfx.py`). All 639 packed assets
    decode byte-identical at the same addresses as the phase-8 build, so the pixels are unchanged.
  - Because the build hash changed, the visual-QA manifest was waived for it (`qa_gate.py waive`, reason recorded in the manifest)
    instead of re-touring 113 jobs (superseded by the 2026-12-22 re-tour above). Phase 8's earlier details follow.
- **Phase 8 detail:** passed 2026-12-21 against build SHA-1 `181e0e47d9c1048afca4fd20681db9da07f543ef` (check `python -X utf8 tools/phase8_check.py`,
  `build/hyakkiyakou_en.sfc` SHA-1 `181e0e47d9c1048afca4fd20681db9da07f543ef`):
  - Full English QA tour (`tools/tour.py --jobs 4`, 113/113 cold-boot jobs: 80 scenes, all 10 G9 staff pages via
    `tools/debug/staff_capture.lua`, all 12 G10 hour banners via `tools/debug/hour_capture.lua`, 3 stress saves
    via `tools/debug/stress_tour.lua`, 10 `view_*` main-table blocks, 7 `tbl_*` non-main table viewers via
    `tools/debug/table_viewer.lua`) paired against the JP reference tour (`work/qa/tour_jp`, 93/93 jobs).
  - Visual QA gate (`vqa.py codex --passes 2` against `docs/visual-qa-brief.md` + `glossary.md`):
    `169/169 sheets ok, 0 without a current verdict, 0 not ok, 0 changed since init, 0 stale`; `qa_gate.py scope`
    lists 0 scenes to re-tour.
  - Runtime text coverage (`textcover.py work/qa/cover build/strings.tsv --mask 0x7FFFFF`): `951/951 strings
    shown, 0 waived, 0 failing`.
  - Centring gate (`tools/inkbox_check.py`): `28/28 passed` within 0-1 px (G2, G3, G4, G6, G9 p01-10, G10 h00-11,
    G11 buy/sell Wares/Items/Price/Spirit Power plates).
  - Stress saves (`tools/make_stress_saves.py` -> `stress_widest.srm`, `stress_min.srm`, `stress_full.srm`):
    checksums valid (`save.py check`), all 3 pass cold-boot Continue (`scene_states.py --sav-cases`), and all
    menu + zoomed crop sheets passed 2-pass codex visual QA.
  - Freeze & OCR backstops: `freeze.py` passed `15/15` interactive EN savestates; `ocr_jp.py` found 0 leftover
    Japanese across all 113 final frames (only kept D5 title logo + 1-char cursor icon false positive).
  - Phase-8 watch items resolved & bugs fixed (with regression tests in `tests/test_build_en.py`, plus re-verified
    `phase6_check.py`, `phase7_check.py`, and `marker_check.py` SHA-1 `db5b7b8ed665456db81d754ebd47c974b74b3643`):
    1. `ending_results` blank player names/scores: KSS VRAM streaming decompressor (`$80:DA98`) flushes `$7F:4224`
       at `>= 0x1001` bytes, so a `0xFFF`-word zero-run in staff asset `0x213` overflowed into `$7F:5E34`/`$5E36`.
       Capped `MAX_OP = 0x800` in `tools/kss.py` (`docs/re/compression.md`, `test_kss_ops_fit_vram_staging_buffer`).
    2. `continue_empty` missing `---- --`: engine writes raw `0xBD` (`－`) for empty slots and max-level `-----`.
       Added `0xBD` glyph/width to `tools/latin.py`.
    3. `Discard` clipped by `win 0B` border (`ofuda_use`, `ofuda_discard`, `item_list`, `stress_*`): shifted
       `win 0B` 1 tile right (`0x11760`: `x=16->17`) and its unshared `menu 05` cursor (`0x009B22..009B2F`:
       `x=130->138`) in `tools/marker.py`, `tools/allowed_ranges.txt`, `docs/boxes.tsv`.
    4. G10 hour banners shifted 8 px right of centre & G6 copyright pill asymmetric: fixed G10 canvas centre
       `64 -> 56` and G6 plate width `128 -> 121` (+4 px sprite shift) in `tools/gfx.py`.
    5. `name_entry_daku` page 3 missing `Select` label before `>`: enabled `"Select>"` on all 3 keyboard pages in
       `tools/marker.py` (`x=219 <= 232`).
    6. Glossary fixes: `82:013AA2` `"the best in Japan"` and `82:013C57` `"chief of all yokai"` (`09_enma_goals_and_results`
       re-reviewed `ok` by codex); documented the 4-byte player-name cap (default names since replaced by full ones, D13).
    7. Resolved remaining watch items: proved `82:014886` (slot `1EF`) dead across banks `$80-$8B` (`docs/polish.md`);
       traced G11 element pictograms to object type `0x15` (`$80:95AF/$95EC`, msg `0x0ED`) and added
       `ev_battle_elements`; stocked `ev_shop_sell` to verify `Items` plate; fixed `warp.lua` `PARTY` domain byte
       `$7F:788E`; corrected `$7F:70F0` (text speed, not play days) in `docs/re/debug.md`.
  - Phase 7 passed 2026-12-21 (`python -X utf8 tools/phase7_check.py`): builds `build/hyakkiyakou_en.sfc`,
    `batches.py lint`, `nameplates.py --check`, shared `tools/check_boxes.py`, `tools/gfx.py check`,
    `tools/jp_scan.py`, `tools/romdiff.py`, `pytest -q tests`, and `emu.py --smoke`.
  - Phase-7 review fixes (2026-12-21):
    - Fixed all six computed `ADC #$A7AC` yokai name readers (`$81:E6E2/E708/E72E/E754/E77A`, `$84:AE09`) in both
      English (`tools/insert.py`) and marker (`tools/marker.py`) builds by mirroring the full 519-slot `$82:A7AC`
      pointer table at reserved `$B0:A7AC..$B0:ABB9` and patching their 6 bank immediates (`00E6EF`, `00E715`,
      `00E73B`, `00E761`, `00E787`, `022E16`, added to `tools/allowed_ranges.txt`) from `$82` to `$B0`. Verified
      all 72 yokai names and `$FF` terminators through all 6 readers in unit tests (`test_build_en.py`) and
      replayed message `0DC` (`Release "Mizuchi"?` with both `Release` and `Cancel` choices + cursor) in a cold
      boot of `build/hyakkiyakou_en.sfc` (`work/qa/p7_verify_0dc/final.png`). Re-verified `marker_check.py` (38
      cold boots, 53 groups, SHA-1 `ee309baa12fedac994cc4794dc32921a30132f97`).
    - Added `tools/jp_scan.py` (wired into `tools/phase7_check.py`): independently discovers all 29 text readers
      across code banks `$80-$8B`, generates a 2-column `SLOT TARGET` file (`build/jp_slots.txt`, 1,479 actual built
      slots = 960 primary + 519 mirrored `$B0:A7AC`) directly from built pointer words and reader banks, asserts
      100% coverage and in-bounds targets, runs `$SKILL/scripts/jp_left.py --tbl tbl/jp.tbl --slots build/jp_slots.txt
      --kanji-runs --min 1 --range 000000-17FFFF`, and verifies exact reached bytes for translated, generated,
      verbatim (kana/kanji-free), fixed high-score, and inline default-name entries plus the 6 documented
      unreferenced dead entries. Added negative tests for pointers left in original Japanese data, unpatched bank
      immediates, and Japanese bytes inside `$B0`.
    - Replaced the capped 3,000-instruction branch-target sweep in `tests/test_build_en.py` with a 2-stage
      recursive-descent flow + full-window byte-phase verifier over the entire ±4 KB window for all 8 hooks,
      asserting 100% byte coverage and verified hook instruction boundaries, plus far-end and interior negative tests.
    - Fixed `tools/check.py` to run `tools/batches.py lint` unconditionally (no `work/tl` dependency) and share
      `tools/check_boxes.py` box/proof-shot validation (reporting missing proof shots explicitly) with
      `tools/phase7_check.py`.
    - Strengthened pointer tests to assert exact terminated byte sequences against source entries and independent
      `extract.BLOCKS` table counts (plus a swapped-pointer regression), and updated `tools/insert.py`
      `assemble_vwf()` to assert all 8 hook signatures and derive complete 371-byte Asar spans (including `0xFF`
      bytes such as `0x1E810D`) from all-00 and all-FF assemblies.
  - Phase-6 review fixes (2026-12-21, `efcb0f8` + phase 7): fixed G9 p7 staff credit `しいな　こうじつぐ` ->
    `Kojitsugu Shiina`; extended G11 element erase loop to x=14 (eliminating Water/Wind shadow residue);
    fixed G6 clear rect `y=3..11` (caught by `rectcover.py`, erasing stray `プ` handakuten dot above `Pro`);
    updated G7 prompt `82:0130FB` to `Name (Select: page){end}`; added `tools/gfx.py check` (`rectcover`
    boundary checks on G6, G11, G11_elements, G13).
  - Phase 7 build (`build.py` -> `build/hyakkiyakou_en.sfc`, `tools/insert.py`, `tools/vwf.asm`,
    `tools/allowed_ranges.txt`, `tools/romdiff.py`, `tests/test_build_en.py`):
    - Full English script inserted into expanded banks `$B0`/`$B1` (41.2% / 37.9% full) with every original
      pointer slot verified before repointing, per-table counts asserted, copy bounds enforced, and `82:012C95`
      (`win 5F`) bearing-padded to exact x=68 so the vertical frame divider stays blank.
    - All D10 abbreviations resolved by widening windows `01` (`w=6->10`, 56px: `2 Players/3 Players/4 Players`),
      `7B` (`w=17->19`, 128px: `Attack {str_9E14} Defense {str_9E28}`; `$84:AEF2` proven max 999 -> kind `T` 18px),
      and `42` (`x=22->20, w=9->11`, 64px: `Other Yokai/Back`, with `menu 0D` cursor shifted 16px left via
      `menu_cursor_ptr` in `vwf.asm` while keeping `menu 0E` untouched). `82:012C95` updated to `Assists:`.
      Changed story chapters (`01_setup_and_menus`, `04_turns_spaces_and_recruiting`) re-reviewed `ok` by codex;
      `phase6_check.py`, `marker_check.py` (38 cold boots, 53 groups), and `identity_check.py` all re-verified green.
    - Inline day/move formatters hooked in `vwf.asm` (`$81:E4C6` `"<N> day(s) left"`, `$81:E8FB` `"<N> left"`,
      `$84:A81F` `"<N> day(s)"`, stripping leading spaces and handling singular/plural).
    - All redrawn graphics re-imported through `gfx.apply(..., pool_relocator(put=wlog.put))`; `test_build_en.py`
      verifies all 620 blocks decode cleanly and only the 18 redrawn assets changed, plus ±4 KB branch-target
      disassembly checks on all 8 Asar hooks.
    - Spot checks on `build/hyakkiyakou_en.sfc` (`work/qa/p7_spot/`): confirmed widened windows, shifted cursor,
      blank `win 5F` divider, inline formatters, G7 prompt, and VWF text box intact after G10 Hour of the Rat.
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
- **Next (phase 9):** finish polish items in `docs/polish.md` (fix or waive each `- [ ]` line), run agent
  playtesters on the release candidate (`play.py`, recording any findings/rulings in `docs/bugs.md`), verify
  README placeholders and base ROM hashes, update `docs/screenshots/` if needed, and run
  `python -X utf8 tools/release.py --version <X.Y>` (never publish or run `gh release create` without the user).
- **Coverage:** `phase8_check.py` covers `phase7_check.py` (deterministic build, lint, nameplates, `check_boxes.py`,
  `gfx.py check` rectcover, `jp_scan.py`, `romdiff.py` writes + allowed ranges, 23 pytest tests, boot `--smoke`),
  `qa_gate.py check` (169/169 2-pass codex visual-QA sheets on the exact current build SHA-1, 0 stale),
  `textcover.py` (951/951 runtime string reads), `inkbox_check.py` (28/28 centred graphics/plates/banners within
  0-1 px), stress saves (`stress_widest`, `stress_min`, `stress_full` checksums + manifest sheets), all 30
  cold-boot graphics proofs (G2-G4, G6, G9 p1-10, G10 h00-11, G11 buy/sell/elements, G13), and `qa_gate.py scope`
  (0 scenes to re-tour). Separately verified on the same build: `freeze.py` (15/15 interactive EN savestates),
  `scene_states.py --sav-cases` (3/3 stress saves load), `ocr_jp.py` (0 leftover Japanese across 113 final frames),
  `phase6_check.py`, and `marker_check.py` (38 cold boots, 53 groups). Does not yet cover Phase 9 agent playtesting
  or `docs/polish.md` resolution.
- **Open bugs:** one, cosmetic: numbers the game pads with spaces drift left 2 px per missing digit (space 4 px, digit
  6 px), so on the ally detail page "51000" ends 2 px left of the "102000" below it (`stress_full/crops_2`, verdict
  `issue`; also shop prices and board status, where nothing sits below to compare). Old, not from the human QA fixes.
  It keeps `qa_gate.py check` and `phase8_check.py` red: fix it for all padded numbers (then re-tour) or have the
  user accept it. Only the score rows are corrected so far (code E8).
- **Waiting on the user:** keyboard input in the Mesen GUI not confirmed (unattended run; headless input works via
  selfcheck). Not blocking. D11 graphics layout defaults (hour banners, wide Spirit Power plate, element
  pictograms, stacked sign capitals) are agent choices; say if you want any of them done differently.
