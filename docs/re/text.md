# Text engine (phase 1 recon 2026-12-20; phase 4 extraction 2026-12-21)

No earlier fan patch exists (web search 2026-12-20). The game is a sugoroku board game on a map of Japan.

## Encoding (verified: decoded the on-screen 「なん人であそびますか？」 and 「２人/３人/４人」; roundtrip 519/519)
- Table: `tbl/jp.tbl` (generated once by a throwaway script; edit the .tbl directly from now on).
- 00 space; 01-0F kanji/symbols (02 = one-cell "HP", 09 →); 10-5F hiragana ぁ..ん in JIS order without ゎゐゑ;
  60-AF katakana ァ..ン without ヮヰヱヴ; B0-BD 「」・、。ー！？．，／：＋－; BE/BF icons; C0-C9 ０-９; CA-E3 Ａ-Ｚ;
  E4/E5 one graphic label "SELECT : 次ページ" over two cells (graphics text); E6-EF kanji.
- F1 xx: glyph 0x100+xx (kanji; handler $82:A52D takes the low bit of the F1 byte as bit 8). F0/F2 unused.
- Kanji read by eye from zoomed font sheets (`tools/fontsheet.py`). Fixed from context: 0x192 閻 (閻魔), 0x1DC 発,
  0x1BF 販.
- **Phase 4: all remaining guessed kanji confirmed in context** from the extracted text (mostly the yokai
  name+reading table $84:8EBC, where the kana reading spells the kanji):
  - 0x04 鵺 (`84:021083` 鵺 / ぬえ); 0x177 蛟 (`84:020F53` 蛟 / みずち); 0x18B 歯 (`84:02121F` お歯黒べったり /
    おはぐろべったり; also main 0C1/0C3); 0x190 麟 / 0x191 麒 (`84:020F9E` 麟麒 / きりん; glyph shapes confirm
    the swapped order of 麒麟); 0x194 烏 and 0x1B4 咫 (`84:021151` 八咫烏 / やたがらす); 0x1A5 蛸 (`84:020F7E`
    大蛸 / おおだこ); 0x1B5 啼 (`84:0211DB` 児啼爺 / こなきじじい); 0x1B8 雕 (`84:021027` 雕車 / おぼろぐるま;
    zoomed glyph is 周+隹, the game's unusual spelling); 0x1B9 鼬 (`84:0210FC` 鎌鼬 / かまいたち); 0x1BA 腐
    (`84:02106C` 白溶腐 / しろうねり); 0xEF 肉 (skill/effect `肉つぶて`). 0x1A3 鐘: glyph shape 金+童 confirmed
    on the zoomed sheet, but the byte pair `F1 A3` occurs nowhere in the ROM, so it is an unused font glyph,
    not a script character.
- Duplicate glyphs: 雨 (E7 and F1 84), 主 (F1 72 and F1 E6): `tbl.py` encodes the first; roundtrip still passes.

## Font (verified: draw routine $82:A57E-A5F1)
- 16x16, 2bpp, 64 bytes/glyph (top-left, top-right, bottom-left, bottom-right 8x8 tiles), 0x1F0 glyphs, decompressed
  to WRAM $7E:8000-$7E:FFFF from asset 0x058 (`$91:8000`, file 0x88000-0x8C906, compressed) by the WRAM decoder
  (store at $80:D6DC) on boot-route frames 1521-1568 (verified: `tools/kss.py dump 88000` equals the WRAM dump;
  format in `compression.md`).
- Second font: asset 0x213 (`$A3:AEA7`, 16 KiB decompressed) is loaded for the ten prebuilt staff maps.
  See G9 in graphics.md. Their tile indices are separate from the bitmap text encoding.
- The renderer draws into a 2bpp bitmap at $7E:2000 with x in pixels ($D818; tests x&7 for sub-tile shift), so a
  VWF needs only a width table and a smaller advance: good news for phase 5.

## Control codes (dispatch table $82:A385, handler disassembly verified)
F3/F4/F5/F6/F7/F9: insert WRAM string $7F:9E28/9E14/9E00/9DEC/A36A/7028 (player names, numbers) - no args.
F8 nn: insert WRAM string $7F:9F50+nn*8 (1 arg). FA: x += 4 px. FB: next row. FE: two rows (normal newline).
FC: three rows. FD: wait for button / next page. FF: end.

English build only (unused in the original; `tools/vwf.asm` `name_codes`, hooks `$82:9FE3` and `$82:A57E`): E4-E7 print
the full default name Yukinko/Kappa/Hitotsume/Karakasa from `$BD:8800`; E8 moves x to the score column (52 px) in main
message 013, plus 2 px per leading space of the 9-cell score at `$7F:9E00` (spaces are 4 px, digits 6), so scores are
right-aligned. The engine copies only 4 name bytes at about 30 sites, into the slots `$7F:9F50 + 8*n`, battery saves and
the high-score records, so a default name is stored as one code + FF. A save made on an earlier build keeps the short
names it stored.

Typed names (1-7 letters, 4 in the original): the slot is 8 bytes and the battery save keeps all of them. 1-4 letters
are stored as letters + FF; 5-7 as E9+player, then the letters, FF-padded. A 4-byte copy still starts with the code,
which prints the letters from that player's slot and ends the string. A space inside a name is stored as 83 (4 px
blank), since `$84:AAD5` turns 00 into FF. The typing buffer `$7F:7028` is one byte per letter (00 = empty). The file
list re-points the code to the slot it is shown from (0 or 2). High-score records keep the letters themselves: 1-4 at
+4, 5-7 at +$C (unused in the original; records move as whole 16-byte blocks).

## Main message table (verified: reader $82:A34D, also $82:9DB2)
- 0x207 16-bit pointers at $82:A7AC (file 0x127AC), all into bank $82; text 0x12BBA-0x14B75. Dump:
  `python -X utf8 tools/msgdump.py` -> work/msgdump.tsv.
- **Messages share tails** (e.g. 0F1 runs on into 0F2 and 0F3; 0F8 into 0F9): the inserter must write each
  pointer to its own copy or keep the overlap. Extracted entries record their overlapping ids in `notes`.
- Name-entry keyboards are messages 074-076 (kana grids): need an English A-Z grid in phase 5.
- **Phase 4 extraction:** all 519 slots decoded through `tbl/jp.tbl` into `script/82_messages.json` (byte-exact
  roundtrip). Three unpointed text pieces sit inside the range and have entries with no pointer slots:
  `0x14878` お守りをとりかえますか？ (14 bytes), `0x148D7` ちがい (4), and `0x14951` です。 (3-byte fragment with no
  terminator, immediately before message 1F7 at 0x14954). The only remaining byte in 0x12BBA-0x14B74 not covered
  by entries is one extra `FF` at `0x13443` (padding after message 0CD), declared non-text in `tools/extract.py`.
  The 16-bit words matching `0xC878` in bank $82 are code operands (`97 78 C8`), not pointers; no pointer to the
  three unpointed pieces was found (status `unreferenced`/`fragment`).

## Other text blocks and pointer tables (corrected in phase 4)
All tables are 16-bit LE, bank-local (LoROM), same format as the main table; extraction into `script/*.json` is
driven by the manifest in `tools/extract.py`, and `python -X utf8 tools/extract.py --verify` checks every string
roundtrips (`encode(decode(bytes)) == bytes`) and every declared text range is fully covered by extracted strings
plus declared non-text spans. Phase-1 `tablescan.py` missed nested/mixed tables (slots adding to entries, a
two-level index, a 1-entry table, and icon-heavy strings); the phase-4 manifest has the complete corrected list:

| Text range (file) | Table(s) (CPU, entries) | Contents |
|---|---|---|
| 0x0F9CB-0x0FB10 (`$81`) | two-level: index `$81:F9AF` (7 slots) -> subtables `$81:F9BD` (7), `$81:F9F0` (7), `$81:FA23` (8), `$81:FA60` (7), `$81:FA93` (8), `$81:FAD0` (8), `$81:FB0A` (1) | prefecture names per region (北海道..沖縄) plus `$81:FB0A[0]` -> 0xFB0C 地獄. Note: `0xFB0A` is a pointer word (`0C FB` = 0xFB0C), not the text "別{br}地獄"; the real string at 0xFB0C is `地獄` (5 bytes). |
| 0x12BBA-0x14B74 (`$82`) | `$82:A7AC` (0x207 / 519) | main messages; see above |
| 0x17349-0x17C3E (`$82`) | `$82:F311` (28 entries, cells 0x17311-0x17349; includes `$82:F341` = entries 0x18-0x1B) and `$82:F53E` (47, cells 0x1753E-0x1759C) | level-up/event/item-effect lines, empty slot 0x17 (`{end}` at 0x174D9), poison/sleep/no-encounter lines (0x18-0x1B), おまもり equip-stat descriptions |
| 0x20E88-0x20EBB (`$84`) | `$84:8E80` (4) | level and elemental type on party detail, byte 3 replaced with a digit at runtime |
| 0x20F4C-0x21280 (`$84`) | `$84:8EBC` (72) | yokai names with kana readings: `竜{nl}りゅう` |
| 0x250F7-0x2526B (`$84`) | `$84:D09D` (45, cells 0x2509D-0x250F7) | item / ofuda names, `<icon_BE>` prefix. Includes 0x25228 `<icon_BE>ひすい` (slot 39). Three extra names follow the table with no pointer slots: `0x25254` `<icon_BE>ようきばくだん`, `0x2525D` `<icon_BE>かなしばり`, `0x25264` `<icon_BE>しかけはなび` (status `unreferenced`) |
| 0x252CA-0x2541D (`$84`) | `$84:D26C` (47, cells 0x2526C-0x252CA; `$84:D294` = +0x28 = entry 0x14 of the same table) | charm (おまもり) / kami names, `<icon_BF>` prefix: さるたひこ .. いざなぎ, あまてらす, かぜのまもり .. だいちのまもり |
| 0x257DA-0x259C0 (`$84`) | `$84:D73A` (80) | battle skill names (ごう雷 .. 雨ふらし) |
| 0x12E3EC-0x12EAEC (`$A5`) | `$A5:E35C` (72) | battle/field ability lines: せんとう：X / フィールド：Y |
| 0x2EA-0x339 (`$80`) | `$80:82EA` (0x50-byte table: 5 x 16-byte records) | **corrected:** default high-score table copied by `$80:833A` to SRAM `$70:1F88` when initialising a blank save. Record +4 is a 4-cell NUL-padded name: ゆきんこ, かっぱ (padded space), ひとつめ, からかさ, ゆきんこ. Not default character names; record +0 u16 index, +2 u16 icon/id word (0xBD,0xC1,0xC5,0xC9,0xBE), +8..+0x0F zero |

Table hits in banks `$80` (0x4F62-0x5A52), `$81:F86B-F89B` and `$94` are false positives (tile/record data that
happens to decode); the scan's `packed` test still lets those through.

## Readers traced (phase 4; `tools/extract.py` manifest + corrupt-and-boot unless marked)
- `$82:A7AC` main messages: reader `$82:A34D`/`$82:9DB2` (phase 1).
- `$82:F311` event/level-up lines (28 slots): reader routine `$82:A2B7` -> `$82:A2D3` (table load `LDA $82F311,x`
  at `$82:A311`). Handlers in the board-event jump table `$81:B000` call it (16 call sites at `$81:B058..B49E`).
  Corrupt-and-boot: redirected slot 0's pointer (cell 0x17311) to slot 2's string and booted a temporary warp scene
  jumping to handler `$81:B05F`: panel typed `ドラムが４つになった` instead of `ドラムが３つになった`. Probe over
  28 scenes showed `$82:A2B7` not reached by the stock scene list (needs the board-event handler).
- `$82:F53E` charm stats (47): reader routine `$82:9C3D` called from `$81:8B2F` in the ofuda/charm menu.
  Corrupt-and-boot: cell 0x17594 (slot 0x2B) pointer changed from 0x17BEA (attack+2) to 0x17C26 (defense+2);
  `ofuda_use` bottom description changed `攻撃が２あがります` -> `防御が２あがります`.
- `$84:8EBC` names/readings (72) and `$84:8E80` types (4) verified with markers in `party_detail`.
  The instructions at `$81:A83E` and `$81:A86E` add the base to twice the index, then dereference through
  [$70]. Give player 1 a yokai via its owner byte at `$7F:7893` before `$84:8231` builds the party.
- `$84:D09D` item names (45+3): read/format via `$81:F11B`/`$81:F197`/`$81:F222` (`LDA $84D09D,x`).
  Corrupt-and-boot: cell 0x250A9 (slot 6, ななのおふだ) -> slot 4; `ev_ofuda_slot` showed `ごのおふだ`.
- `$84:D26C` charm names (47): read/format via `$81:F10B`/`$81:F188`/`$81:F213` (`LDA $84D26C,x`).
  Corrupt-and-boot: cell 0x2526C (slot 0) -> slot 1; `ev_shop_buy` list showed あしなづち twice (first item
  changed from さるたひこ).
- `$84:D73A` skill names (80): reader `LDA $84D73A,x` at `$80:9CAE`.
  Corrupt-and-boot: cell 0x257CA (slot 0x48 ふぶき) -> slot 0x47 ねんえき; `ev_battle_attack` showed `「ねんえき！！」`.
- `$A5:E35C` ability lines (72) verified in `party_effect`. The four calls to `$82:9C93` print main messages,
  but `$81:8A23` calls the next routine at `$82:9CD0` with A < 0x48, reaching `$82:9D16`.
- `$81:F9AF` prefecture index + subtables: board-location label routine `$81:E86B` reads index at `$81:E87B` (and
  `$81:E51C`, `$81:E8BF` in other panels); yokai detail routine also reads it at `$81:A962`.
  Corrupt-and-boot: (a) cell 0xFB0A (index slot 6's 1-entry cell) changed from 0xFB0C to 0xFA12 -> `look_around`
  label changed 地獄 -> 東京; (b) all 7 cells of subtable `$81:F9BD` changed to 0xFA12 -> a temporary area-0
  `look_area0` warp showed label 東京. (Change index slot 6's word itself to 0xF9CB showed why the two-level
  dereference matters: garbage glyphs from treating the string as a table.)
- `$80:82EA` high-score default names: copied to SRAM `$70:1F88` by `$80:833A` at blank-save init.
  Corrupt-and-boot: all five record names patched to ひとつめ; `highscore` showed all five rows as ひとつめ.

## Pre-built vertical text pages (graphics text, not the font)
The boot credit lines (株式会社ケイエスエス, 株式会社水木プロ) and the prologue (―閻魔― こよい集まってもらったのは
ほかでもない) are **tile maps**, not strings (verified: `tools/probes/maplog.lua` logs the copies; VRAM dump at f960
shows the text on BG3 2bpp with tiles from asset 0x238):
- Glyph tiles: asset 0x238 (`$9F:8000`, 8 KiB 2bpp, loaded to VRAM `$6000` at f46-50), hand-placed vertical glyphs.
- Maps (raw words, copied by `$80:E4A5` into the `$7F:2220` map buffer, width/height in `$4C/$4E`, `$A120` added to
  each word): `$A6:81D4` 4x28 (KSS credit), `$A6:82B4` 4x28 (Mizuki Pro credit), `$A6:8394` 32x28 (prologue page 1;
  14 more pages follow at stride `$700`, shown when Start is not pressed: `graphics.md` G14).
- English plan (phase 5): render each page offline in a proportional font into its own tile sheet and map
  (`platform-snes.md`, pre-built screen-map text); the pages are horizontal-friendly full-screen maps.

## Phase 4 extraction files and checks
- `tools/extract.py`: manifest of 9 blocks, writes `script/*.json` (`ensure_ascii=False`, `indent=1`, LF) and
  preserves any existing `en`/translation fields on re-extract. `--verify` checks files match manifest,
  roundtrip byte-exactness, and full declared-range coverage.
- `script/` files and entries (total 966): `81_prefectures.json` (46), `82_messages.json` (522 = 519 slots +
  3 unpointed), `82_events.json` (74 = 27 unique F311 + 47 F53E), `84_yokai.json` (72), `84_items.json` (48 =
  45 slots + 3 unpointed), `84_charms.json` (47), `84_skills.json` (80), `A5_effects.json` (72),
  `80_names.json` (5 high-score names).
- `python -X utf8 tools/extract_check.py` runs verify + `tests/test_extract.py` (roundtrip, pointer slots,
  declared-range coverage, guessed-kanji context assertions).

## Still open (carried to later phases)
- `$84:8EBC` reader screen (`$81:A7C3` yokai detail) not reached by stock scenes (needs party data); verify its
  corrupt-and-boot in phase 5/8 after a party-member scene exists.
- `$A5:E35C` table is dead in this revision (unreachable branch); decide in phase 5 whether to leave untranslated
  or keep as translated leftover text.
- Second font asset 0x213 (8x16 copy) screen unknown (G9 in `graphics.md`).
- Text built in code (`LDA #tile / STA` chains, `platform-snes.md`) not yet scanned.
