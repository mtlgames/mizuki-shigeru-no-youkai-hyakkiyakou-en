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
- Decoders: `$80:D359` (to VRAM through a WRAM buffer `$7F:4224`, flushed by DMA when full) and `$80:D538` (to WRAM,
  font path, store at `$80:D6DC`). Same stream format.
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
| 7 | end | - |

  A 1-byte header with count 0 (`00`-`70` with low nibble 0) also ends the block.
- `tools/kss.py compress()` is a greedy encoder (zero/word/byte runs, else literals). It is not byte-identical to the
  original encoder; the identity build must copy original blocks unchanged and only re-encode edited ones.
- Edited blocks that grow go to free space (`docs/re/freespace.md`) with the directory entry repointed; never cross
  a bank (16-bit pointer + bank word).
