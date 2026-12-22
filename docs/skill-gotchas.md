# Skill gotchas (one line each: reference file it belongs in, then the fact)

- emulator-qa.md: twice in a row an `emu.py` boot-route run (1808 frames) hit the 300 s timeout with the emulator
  stuck near frame 40, and a 300-frame run took 3 min; minutes later the same runs took 5 s. A leftover
  `mesen-headless.exe` from a killed run was the likely cause: don't wrap emu.py in `timeout` (it kills python, not
  the emulator), and check `tasklist` for stale emulators when runs crawl.
- emulator-qa.md: wide `on_write`/`on_read` ranges (32 KiB of WRAM, every ROM bank in `snes_romreads.lua` over 500
  frames) slow Mesen enough to hit the timeout; exec hooks on one PC plus a WRAM dump at a frame answer the same
  question in seconds.
- graphics.md: the static sweep gave 1192 sheets for a 1.5 MiB ROM + 619 assets; packing the snes2 sheets into
  1024x1024 pages with a source map (`tools/packsweep.py` in this repo) cut the read to 11 images. snes2 alone shows
  glyph shapes from 4bpp data too (planes 0-1). `ocr_jp.py` on tile sheets flagged only 2 of them: it is no
  backstop for sweep sheets, only for screenshots.
- platform-snes.md: KSS games (this one) keep a 0x2B5-entry asset directory at `$8C:8000` (ptr, VRAM dest, raw length
  or 0 = compressed, bank) and a word-oriented RLE (`docs/re/compression.md`); text pages are raw tile maps in their
  own bank.
- compression.md: gaps between packed KSS streams in this ROM (0x3BC59 bytes: padding, small 4-byte words, the raw
  asset F1 at file 0xB53C9, tile-like data) are not free space; repack starts from the base ROM and rewrites only
  streams it changes.
- compression.md: `kss.compress()` matches none of the 619 original streams byte for byte (original encoder unknown),
  so the identity repack copies unchanged streams after decoding them; edits recompress only the changed block.
- pipeline.md: a 16-bit pointer word can decode as plausible text through the table (`0xFB0A` bytes `0C FB` decode
  as `別{br}...` but are actually pointer 0xFB0C to the 地獄 string at 0xFB0C); resolve the indirection from code
  before treating bytes inside a text range as a string.
- pipeline.md: a blind pointer-table scan missed entries whose strings carry an icon token (length heuristic), a
  two-level index table, and one 1-entry subtable; coverage against the declared range plus reading the range bytes
  found the missing tables. Also verify a guessed table's use from code: 0x80:82EA is the default high-score table
  copied to SRAM $70:1F88, not default character names.
- pipeline.md: trace every entry point before declaring a table dead. `$82:9C93` skips the A5 table but the adjacent `$82:9CD0` reads it with a nonempty party.
- pipeline.md: prefix both boxes.py TSV headers with #. An uncommented header is parsed as a data row.
- platform-snes.md: a copy of 38 bytes into a list buffer cut off the second line even though it fit the pixel budget. Test both row endings.
- emulator-qa.md: the status port hit by the name keyboard also polls during transitions. Wait for the page to settle before sending Select.
- graphics.md: the survey row named the wrong source for the boot credits (BG3 asset 0x238; really BG1 4bpp 0x237, shared with the logo). Before redrawing, render the map with the tiles it actually uses from a VRAM dump at that frame.
- graphics.md: a fixed-width OBJ plate can grow without code: a sprite list's unused records (blank tiles) can be moved onto the plate row.
- graphics.md: a compression op the decoder treated as "end" was really "skip n words of output" (KSS T=7); 508 of 619 assets were silently truncated, and the identity build still passed because unchanged streams are re-emitted raw. Check that every decoded stream ends exactly where the next asset starts, and keep a written-bytes mask so an edited asset re-emits its skips.
- graphics.md: a tile sheet that fills the whole BG character range has no free slots; to grow a label plate, make its end caps text-free so plates share caps, and spend the freed cap tiles on the wider plate.
- emulator-qa.md: Mesen on_read hooks on ROM work across bank mirrors; prove a hook with a known read (an asset directory entry) before trusting a silent watch.
- pipeline.md: Asar rejects all-00 and all-FF images for span discovery unless `--no-title-check` is passed; log the union of bytes changed on both 00-filled and FF-filled runs so FF bytes (terminators, immediates) are never dropped from `writes.txt`.
- pipeline.md: `jp_left.py --slots` expects two-column `SLOT TARGET` hex file offsets; a multi-column table starting with a non-hex name parses as a single GBA-pointer column and silently passes with 0 hits if targets land out of bounds. Assert `load_slots()` count and in-bounds targets before scanning.
- compression.md: a streaming VRAM decompressor's WRAM staging buffer can impose a smaller single-op cap than the header encoding allows (`$80:DA98` flushes `$7F:4224` at `>= 0x1001` bytes, so a 12-bit `0xFFF`-word zero-run silently overwrites WRAM variables right after the buffer without failing decompression or VRAM round-trip tests). Cap encoder run lengths to the decoder's staging buffer size (`0x800` words).
- emulator-qa.md: when using `pool.py` / parallel `emu.py` on Windows under host CPU load, `mesen-headless` runs at `BELOW_NORMAL_PRIORITY_CLASS` and can time out if budgets are tight; keep worker counts modest (4) and timeouts generous. Also `qa_gate.py`'s `--cover` / `textcover.lua` verifies every built string's runtime address read, which catches dead/mis-banked strings that static inspection misses.
- graphics.md §Survey: leave the original ROM idle from boot until it loops (no Start) as part of the survey. This game plays 15 story pages before the title; every tour pressed Start, so 14 pages were missed, and redrawing the sheet they share turned them to garbage. When redrawing a shared tile sheet, first list every map copied onto it.
- emulator-qa.md §Debug tool: a code change that moves one frame of the setup changes the random rolls, so CPU turns can run thousands of frames longer and an ending scene misses a tight budget. Set scene budgets to about 1.5x the observed frame; a miss right after such a change is not a bug by itself.
- platform-snes.md §Engine patching: Asar sizes `lda #!define` by how the number is written (`7` gives 8-bit, `$00E9` 16-bit), so a define of 7 breaks 16-bit code. Write `.w`/`.b` on every immediate that comes from a define.
