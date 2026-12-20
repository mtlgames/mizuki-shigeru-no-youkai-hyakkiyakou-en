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
  to WRAM $7E:8000-$7E:FFFF from asset 0x058 (`$91:8000`, file 0x88000-0x8C906, compressed) by the WRAM decoder
  (store at $80:D6DC) on boot-route frames 1521-1568 (verified: `tools/kss.py dump 88000` equals the WRAM dump;
  format in `compression.md`).
- Second font: asset 0x213 (`$A3:AEA7`, 16 KiB decompressed): the same glyph order drawn 8x16 (32 bytes per glyph).
  Which screens use it is not traced yet (phase 2/5).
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

## Other text blocks and their pointer tables
Found by `python -X utf8 tools/tablescan.py` (blind scan for 16-bit pointer tables into same-bank FF-terminated
strings stored back to back; `work/tablescan.tsv`). Every table is 16-bit LE, bank-local (LoROM `$8000-$FFFF`), same
format as the main table. Text decoded through `tbl/jp.tbl` (verified by reading the decoded lists; readers not yet
traced: **guess** that each is read with the bank set by its own code, confirm in phase 4 by corrupt-and-boot).

| Text range (file) | Table(s) (CPU, entries) | Contents |
|---|---|---|
| 0x0F9CB-0x0FB10 (`$81`) | `$81:F9BB` region: several short tables (`$81:F9F0`, `$81:FA60`, `$81:FA93`, `$81:FAD0`) | prefecture names 北海道..沖縄, 地獄, interleaved with non-text records (one record holds `{nl}{str_7028}` and `{sp4}` padding) |
| 0x12BBA-0x14B75 (`$82`) | `$82:A7AC` (0x207) | main messages (above) |
| 0x17349-0x17C3E (`$82`) | `$82:F311` (23), `$82:F341` (4), `$82:F53E` (47) | level-up lines (ドラムが３つになった！), おまもり equipment descriptions |
| 0x20F4C-0x21280 (`$84`) | `$84:8EBC` (72) | yokai names with readings: `竜{nl}りゅう` (kanji name, newline, kana reading) |
| 0x250F7-0x25269 (`$84`) | `$84:D09D` (45, ends at the first string 0x250F7) | item (お札) names, `<icon_BE>` prefix |
| 0x252CA-0x2541D (`$84`) | `$84:D26C` (47, table ends where the strings start) | god / charm names, `<icon_BF>` prefix (さるたひこ, あまてらす, かぜのまもり..) |
| 0x257DA-0x259C0 (`$84`) | `$84:D73A` (80) | battle skill names (ごう雷, しんきろう, 子牛鬼..) |
| 0x12E3EC-0x12EAEC (`$A5`) | `$A5:E35C` (72) | item effect lines `せんとう ：X{nl}フィールド：Y` |
| ~0x2EE-0x33F (`$80`) | none (fixed records inside code bank) | default character names ゆきんこ, かっぱ, ひとつめ, からかさ, padded with spaces: fixed-width slots |

Table hits in banks `$80` (0x4F62-0x5A52), `$81:F86B-F89B` and `$94` are false positives (tile/record data that
happens to decode); the scan's `packed` test still lets those through.

## Pre-built vertical text pages (graphics text, not the font)
The boot credit lines (株式会社ケイエスエス, 株式会社水木プロ) and the prologue (―閻魔― こよい集まってもらったのは
ほかでもない) are **tile maps**, not strings (verified: `tools/probes/maplog.lua` logs the copies; VRAM dump at f960
shows the text on BG3 2bpp with tiles from asset 0x238):
- Glyph tiles: asset 0x238 (`$9F:8000`, 8 KiB 2bpp, loaded to VRAM `$6000` at f46-50), hand-placed vertical glyphs.
- Maps (raw words, copied by `$80:E4A5` into the `$7F:2220` map buffer, width/height in `$4C/$4E`, `$A120` added to
  each word): `$A6:81D4` 4x28 (KSS credit), `$A6:82B4` 4x28 (Mizuki Pro credit), `$A6:8394` 32x28 (prologue).
- English plan (phase 5): render each page offline in a proportional font into its own tile sheet and map
  (`platform-snes.md`, pre-built screen-map text); the pages are horizontal-friendly full-screen maps.

## Still open (carried to later phases)
- Kanji marked **guess** above: confirm each in context during extraction (phase 4).
- Readers of the non-main tables: corrupt-and-boot each table in phase 4 to prove which screen reads it.
- Text built in code (`LDA #tile / STA` chains, `platform-snes.md`) not yet scanned.
