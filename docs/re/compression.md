# Asset directory and compression (phase 1 recon, 2026-12-20)

## Asset directory (verified: `tools/probes/assetlog.lua` logs each load; font id 058 traced to the WRAM font)
- 0x2B5 entries of 8 bytes at `$8C:8000` (file 0x60000), read by `$80:D2FF` (id in A) and `$80:D2CF` (id in `$FC`).
- Entry: `+0` 16-bit pointer, `+2` destination word (VRAM word address for the VRAM loader, e.g. `$2000`, `$6000`),
  `+4` raw length in bytes (0 = compressed, see below), `+6` bank (16-bit, low byte used).
- Entries in bank `$7E` are WRAM-to-VRAM copies, not ROM data.
- `python -X utf8 tools/assets.py` -> `work/assets.tsv` (sorted by address, with the gap to the next entry).
- Loads seen on the boot route: 237, 238 (f39-42: credit/prologue glyph sheet), 231 (f1153), 239, 23A (f1234-1255:
  title logo, title OBJ), 058 (f1521: text font to WRAM `$7E:8000`), 1EB, 1EA, 0F0 (file menu).

## Compression (verified: `tools/kss.py dump 88000` equals the WRAM dump of `$7E:8000-$FFFF` byte for byte;
`tools/kss.py scan` decompresses all 619 compressed assets and re-compresses each to a stream that decodes back
to the same bytes)
- Decoders: `$80:D359` (to VRAM through a WRAM staging buffer `$7F:4224`, flushed by DMA when full) and `$80:D538`
  (to WRAM, font path, store at `$80:D6DC`). Same stream format.
  - **VRAM staging buffer limit (found in phase 8, 2026-12-21):** `$80:DA98` flushes `$7F:4224` before an op when
    `buffered_bytes + op_bytes >= 0x1001` (`0x1000` bytes = `0x800` words). Any single op larger than `0x800` words
    (such as a `0xFFF`-word T=6 zero-run) overflows past `$7F:4224 + $1000` and clobbers WRAM state (`$7F:5E34`/`$5E36`,
    BG3 text tile number+priority and VRAM base), blanking BG3 text on `ending_results` after staff asset `0x213`.
    `tools/kss.py` caps `MAX_OP = 0x800` words (`tests/test_build_en.py::test_kss_ops_fit_vram_staging_buffer`).
- A compressed block's first byte is also read as a "compressed" flag (`$0606`, must be nonzero) and the next word
  into `$0602`; then decoding restarts from the first byte.
- Stream of ops, word oriented. Header `0TTTCCCC` (1 byte) or `1TTTCCCC CCCCCCCC` (2 bytes, 12-bit count). n = count:

| T | Meaning | Data bytes |
|---|---|---|
| 0 | n literal words | 2n |
| 1 | n words: low byte fixed F, high bytes literal | 1 + n |
| 2 | one word repeated n times | 2 |
| 3 | n words: high byte fixed F, low bytes literal | 1 + n |
| 4 | one byte repeated 2n times | 1 |
| 5 | unused (jump table points into a BRK) | - |
| 6 | n zero words | 0 |
| 7 | skip n words: the destination advances, nothing is written (`$80:D397` VRAM, `$80:D584` WRAM) | 0 |

  Corrected 2026-12-21 (phase 6, hour banners): T=7 is not an end. After every op both decoders test the next
  header byte `& $8F` and stop only on a 1-byte header with count 0. 508 of the 619 streams use skips (sprite
  sheets and 2D blocks such as the hour banners, 4 rows of 4 tiles $100 bytes apart); the old decoder stopped at
  the first one. `kss.decompress_mask()` returns the written-bytes mask, `romimg.Block.mask` keeps it and
  `kss.compress(data, mask)` re-emits the skips, so an edited asset leaves the same destination bytes untouched.
  Each stream now runs exactly to the next asset (`tests/test_identity.py`).

  A 1-byte header with count 0 (`00`-`70` with low nibble 0) also ends the block.
- `tools/kss.py compress()` is a greedy encoder (zero/word/byte runs, else literals). It is not byte-identical to the
  original encoder, so unchanged blocks are re-emitted from their original stream bytes and only edited blocks are
  recompressed.
- Edited blocks that grow go to free space (`docs/re/freespace.md`) with the directory entry repointed; never cross
  a bank (16-bit pointer + bank word).

## Repack and identity build (phase 3, 2026-12-21; verified: `python -X utf8 tools/identity_check.py`)
- Model: `tools/romimg.py` (tests `tests/test_identity.py`). `unpack()` parses all 693 directory entries (639 packed
  over 619 unique streams, 1 raw asset: entry `F1`, 0x1000 bytes at file 0xB53C9, 53 WRAM entries) and decodes every
  unique ROM block; it rejects any block crossing a LoROM bank boundary or overlapping another.
- `repack()` re-emits each unchanged packed block's original stream bytes, rewrites the whole directory from the
  parsed entries, and decodes every block from the output again. Unchanged output is byte-identical to
  `rom/hyakkiyakou.sfc` (SHA-1 a8f5a561072f4f5913dc001877863656ecd09f11); `kss.compress()` round-trips all 619
  decoded blocks (independently checked in `identity_check.py`). `build.py` runs this pipeline; later edit phases
  recompress changed blocks and repoint their entries here.
- The gaps between packed streams (0x3BC59 bytes total: padding, the raw asset, and tile-like data) hold data and
  are preserved from the base ROM; they are not free space.
