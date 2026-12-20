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
