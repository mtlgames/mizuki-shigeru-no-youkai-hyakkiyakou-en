# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator — not started. Phase 7 passed 2026-12-21 (check
  `python -X utf8 tools/phase7_check.py`: builds `build/hyakkiyakou_en.sfc`, `batches.py lint`,
  `nameplates.py --check`, `boxes.py` against `docs/boxes.tsv`, `tools/gfx.py check` rectcover bounds,
  `tools/romdiff.py` both `--writes build/writes.txt` and `tools/allowed_ranges.txt`, `pytest -q tests`,
  and `emu.py --smoke`).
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
    - Note for phase 8 `warp.lua`: `PARTY` only pokes Mizuchi's owner byte `$7F:7893 = 0`, leaving its domain byte
      `$7F:788E` at `$FF` (out of range for `$81:F9AF`), which garbles `Domain:` on `party_detail`. Set `$7F:788E`
      to a valid prefecture byte (e.g. `0x81` Tokyo) in phase 8's `warp.lua` / stress saves.
  - Open phase-8 watch items:
    - `82:014886` charm legend reading (`docs/polish.md`, trace caller of main slot `1EF`).
    - G11 element pictograms (find screen reading `$81:87D0`, `docs/re/graphics.md`), G11 Items plate (shop sell
      with an item), G9 pages 2-10 and the other eleven hour banners in game.
    - `82:01427E` ally uses (`vars.tsv` kind `D`: proven 1-digit via `$81:A926/$81:A93A`), full scene tour +
      text coverage (`textcover.py`) + `jp_left.py` + `inkbox.py` + stress saves + visual QA verdicts via codex.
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
- **Next (phase 8):** tour `build/hyakkiyakou_en.sfc` in Mesen across all changed scenes and graphics rows
  (cold-boot contact sheets, `--zoom 2` text-box crops, `qa_gate.py` visual-QA verdicts via codex), check
  `inkbox.py` on choice/centred boxes, build stress saves, run `textcover.py` and `jp_left.py`, and resolve
  the phase-8 watch items above (including fixing `$7F:788E` in `warp.lua` `PARTY`).
- **Coverage:** `phase7_check.py` covers build, lint, nameplates, `boxes.py`, `gfx.py check` (rectcover),
  `romdiff.py` (`--writes` + `allowed_ranges.txt`), `pytest` (hook branch targets, pointer/control-code/copy-bound
  integrity, decoded asset leaf comparison), and boot `--smoke`. It does not yet cover full-game visual QA,
  runtime `textcover.py`, `inkbox.py`, or stress saves (phase 8).
- **Open bugs:** none.
- **Waiting on the user:** keyboard input in the Mesen GUI not confirmed (unattended run; headless input works via
  selfcheck). Not blocking. D11 graphics layout defaults (hour banners, wide Spirit Power plate, element
  pictograms, stacked sign capitals) are agent choices; say if you want any of them done differently.
