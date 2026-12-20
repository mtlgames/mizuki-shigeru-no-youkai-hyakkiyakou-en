# Text engine (phase 1 recon, 2026-12-20)

No earlier fan patch exists (web search 2026-12-20). The game is a sugoroku board game on a map of Japan.

## Encoding (verified: decoded the on-screen 「なん人であそびますか？」 and 「２人/３人/４人」; roundtrip 519/519)
- Table: `tbl/jp.tbl` (generated once by a throwaway script; edit the .tbl directly from now on).
- 00 space; 01-0F kanji/symbols (02 = one-cell "HP", 09 →); 10-5F hiragana ぁ..ん in JIS order without ゎゐゑ;
  60-AF katakana ァ..ン without ヮヰヱヴ; B0-BD 「」・、。ー！？．，／：＋－; BE/BF icons; C0-C9 ０-９; CA-E3 Ａ-Ｚ;
  E4/E5 one graphic label "SELECT : 次ページ" over two cells (graphics text); E6-EF kanji.
- F1 xx: glyph 0x100+xx (kanji; handler $82:A52D takes the low bit of the F1 byte as bit 8). F0/F2 unused.
- Kanji read by eye from zoomed font sheets (`tools/fontsheet.py`). Fixed from context: 0x192 閻 (閻魔), 0x1DC 発,
  0x1BF 販. **Guess**, still to check in context: 0x04 鵺, 0x177 蛟, 0x18B 歯, 0x190/0x191 麟/麒, 0x194 烏, 0x1A3 鐘,
  0x1A5 蛸, 0x1B4 咫, 0x1B5 啼, 0x1B8 雕, 0x1B9 鼬, 0x1BA 腐, 0xEF 肉. Duplicate glyphs: 雨 (E7 and F1 84),
  主 (F1 72 and F1 E6): tbl.py encodes the first; roundtrip still passes on the main table.

## Font (verified: draw routine $82:A57E-A5F1)
- 16x16, 2bpp, 64 bytes/glyph (top-left, top-right, bottom-left, bottom-right 8x8 tiles), 0x1F0 glyphs, decompressed
  to WRAM $7E:8000-$7E:FFFF by $80:D6DC (decompressor around $80:D54F-D6F9, frames ~1530-1570 of boot). Source block
  in ROM not found yet (compressed; find with snes_dmalog / reads of the decompressor).
- The renderer draws into a 2bpp bitmap at $7E:2000 with x in pixels ($D818; tests x&7 for sub-tile shift), so a
  VWF needs only a width table and a smaller advance: good news for phase 5.

## Control codes (dispatch table $82:A385, handler disassembly verified)
F3/F4/F5/F6/F7/F9: insert WRAM string $7F:9E28/9E14/9E00/9DEC/A36A/7028 (player names, numbers) - no args.
F8 nn: insert WRAM string $7F:9F50+nn*8 (1 arg). FA: x += 4 px. FB: next row. FE: two rows (normal newline).
FC: three rows. FD: wait for button / new page. FF: end.

## Main message table (verified: reader $82:A34D, also $82:9DB9)
- 0x207 16-bit pointers at $82:A7AC (file 0x127AC), all into bank $82; text 0x12BBA-0x14B75. Dump:
  `python -X utf8 tools/msgdump.py` -> work/msgdump.tsv.
- **Messages share tails** (e.g. 0F1 runs on into 0F2 and 0F3; 0F8 into 0F9): the inserter must write each
  pointer to its own copy or keep the overlap.
- Name-entry keyboards are messages 074-076 (kana grids): need an English A-Z grid in phase 5.

## Other text blocks (found by `tools/findstr.py`; readers/pointers not traced yet)
- 0x0F9CB-0x0FB10 (bank $81): prefecture names (北海道..沖縄, 地獄), interleaved with non-text records.
- ~0x25100-0x25300 (bank $84): item names (じごくのきっぷ, ひかるまがたま, かくれみの..).
- ~0x12E400-0x12E700 (bank $A5): item/help descriptions ("せんとう：フウコン鏡 / フィールド：ようきのたま").
- 0x2EE, 0x32E (bank $80): ゆきんこ etc. (purpose unknown).
- `tools/strscan.py` blind scan is too noisy as written (10k hits in graphics); tighten before use.

## Not yet done (phase 1 remaining)
Vertical prologue/credit text (separate renderer?), font source block + compression format, pointer tables for the
other blocks, free space survey, graphics-text survey (`docs/re/graphics.md`: title logo 妖怪百鬼夜行, KSS credit
lines, SELECT/次ページ cells, menus).
