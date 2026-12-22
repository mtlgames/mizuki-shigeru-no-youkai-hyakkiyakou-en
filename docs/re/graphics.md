# Graphics-text survey (phase 1, 2026-12-20)

Sources: (1) the boot tour (`tools/routes/boot.txt`, shots every 60 frames) plus a short play session to the first
board turn (2 players, name entry, file select, opening dialogue, slot reels); (2) a static sweep of the whole ROM and
all 619 decompressed assets: `tiles.py sweep rom/hyakkiyakou.sfc work/blocks --fmt snes2,snes4 --out work/sweep`
(1192 sheets, 142 skipped as flat fills, `work/sweep/skipped.tsv`), packed by `tools/packsweep.py` into 11 review
pages (`work/sweep_pages/p00-p10.png`, `pages.tsv` maps a page position back to source + offset) and read by eye;
`ocr_jp.py` over the sweep flagged two sheets (assets 0x213 and 0x239), both on the list below. Raw ROM banks hold no
uncompressed glyph graphics: every graphics-text source is a compressed asset (`compression.md`).

| # | Screen | Element | Layer | Source (verified how) | Plan |
|---|---|---|---|---|---|
| G1 | boot | KSS logo | BG | already Latin letters | keep |
| G2 | boot, f300-560 | vertical credit 株式会社ケイエスエス | BG1 4bpp, palette 6 | glyphs in asset 0x237, shared with the KSS logo (map `$A6:8000`, its tiles must be kept); map `$A6:81D4` 4x28 set up at `$80:AAE7` (corrected in phase 6: the phase-1 survey said BG3 asset 0x238, which only the G4 prologue uses) | English in the logo's unused 0x237 slots + 32x2 map (`tools/gfx.py boot`) |
| G3 | boot, f560-820 | vertical credit 株式会社水木プロ | BG1 4bpp, palette 6 | asset 0x237 as G2, map `$A6:82B4` 4x28 set up at `$80:AB31` | same |
| G4 | boot, f830-1140 | prologue ―閻魔― こよい集まってもらったのは ほかでもない (typed in) | BG3 2bpp | asset 0x238, map `$A6:8394` 32x28 (VRAM dump f960, BG3 render) | one of 15 pages, see G14; each page has its own tiles in `$BF:8000` (`tools/gfx.py intro_pages`) |
| G5 | title | logo 水木しげるの 妖怪百鬼夜行 | BG1 4bpp | tiles asset 0x239 (`$9F:9771`, VRAM word `$2000`), maps `$A6:EC94`/`$A6:F394`/`$A6:FA94` (maplog.lua; BG1 render f1380) | keep Japanese (D5: no official English logo exists); optional English subtitle is a phase-6 call |
| G6 | title | ©1995 水木プロ/KSS | OBJ 16x16, tiles 0xA0-0xAC, 0xC0-0xCC | asset 0x23A (`$9F:D9A2`) bytes 0x1400-0x17BF (`vramfind.py` on the f1380 VRAM dump) | redraw "©1995 Mizuki Pro/KSS" |
| G7 | name entry | SELECT / 次ページ label | original font cells E4/E5 | asset 0x058 | marker uses Latin keys and a Select hint. Retain it and explain Select in 077. |
| G8 | menus, board, status | one-cell kanji icons 罠 HP 進 鵺 食 眠 毒 引 → 番 後 別 探 的 and E6-EF (雨 死 骨 災 吸 血 進 命..) | text font cells 01-0F, E6-EF | asset 0x058 (fontsheet; codes in `tbl/jp.tbl`) | English icons or short labels in the new font (phase 5 font plan) |
| G9 | staff credits | 10 credit pages | BG3 maps | asset 0x213 (`$A3:AEA7`), loaded at `$84:E269`. `$84:E30C` contains ten long addresses (stride 4) to 32×28 word maps at `$A5:9D5C` through `$A5:DC5C` inclusive, stride $700. | D3 English. Rebuild the tile sheet and all ten maps together. |
| G10 | board, start of each hour | 子ノ刻 through 亥ノ刻 | BG3 2bpp | `$82:9067` selects asset 0x221 + hour ($7F:70F4), then `$82:9080` loads common 0x220. Exact VRAM matches for 子 and ノ刻 in marker turn_start f2840. | redraw suffix and twelve prefixes |
| G11 | shop, inventory, elemental panels | 所持霊力 お品書き お値段 持ち物 地 水 風 火 | BG2 4bpp | matching tile ranges in assets 0xED/0xEF (`$93:9363`, shared) and 0xEE (`$9C:9970`). `ev_shop_buy` BG2 map byte $F000. | Redraw both sources. Each shop label is 6×2 tiles. See offsets below. |
| G12 | battle and results | attacker, opponent, skill, HP digits, PLAYER 1-4 | bitmap and graphics | marker ev_battle_attack shows 002, 06F then 082+ in nameplates and 0EF with D73A attack, all through the bitmap printer | translate via script and player names. Check results numerals at QA. |
| G13 | results backdrop | dark vertical lettering on two signs behind scores | BG1 | `$84:9982` loads 0x24B (`$A0:835B`, 32 KiB 4bpp) and 0x24C. BG1 map `$84:9BCD` at x7-9 and x11-14 near y6-12. | Inspect the unobscured background with its palette for redraw. Leave the English PLAYER labels. |
| G14 | boot with no input, f1239-6330 | story pages 2-15: Enma's contest and the four characters arguing | BG3 2bpp, pages 5-12 over dimmed artwork | maps `$A6:8394 + n*$700` (n = 1-14, 32×28 raw words), all on asset 0x238, copied by `JSL $80:E4A5` at 15 sites `$80:AB9E`-`$80:B423` (maplog.lua). Missed in phase 1 because every tour pressed Start; found by human QA 001 (2026-12-22). | English page tiles + maps; each site calls `intro_page` (`$BD:8400`, `tools/vwf.asm`), which queues that page's tiles. Seen by the `gfx_intro` tour job. |

## Phase 5 tile measurements
G11 uses a 16-tile-wide sheet. Start at decompressed byte $4000, VRAM byte $8000. The shop labels
start at relative tile indices $00 (power), $06 (stock), $20 (price), $26 (inventory). Add $10 for the
second row. The four elements occupy two columns each starting at $0C, $2C, $4C and $6C.
`work/qa/marker/ev_shop_buy/panel.vram.bin` is dumped by the marker tour.

The ten G9 screens use the dedicated font and tilemaps. The entire 16 KiB asset matched VRAM at
byte $A000 in `work/qa/marker/ending_staff/panel.vram.bin`. The previous ending_results warp actually
stopped on the first staff page. Wait on the post-fade calls at $84:E2A4 (staff) and $84:E2D2 (results).
The board location label is a variable (12E) fed by the $81 prefecture table. Check any other banners,
including any game-over variant, in the final graphics tour.

## Phase 6 redraw notes (2026-12-21; code and details in `tools/gfx.py`, status in `gfx/rows.tsv`)
- G9: asset 0x213 is loaded only by the staff routine (`$84:E269`); rebuilt from blank with ten maps rewritten in place.
- G10: the hour assets are 2D streams (T=7 skips, see `compression.md`): 0x221+h writes 4 rows of 4 tiles from
  `$7E:8010`, 0x220 4 rows of 8 tiles from `$7E:8050`, rows $100 apart. The buffer `$7E:8000` (16 tiles per row)
  shows in the 27x6 BG3 window (map `$7C00` words, tiles from VRAM `$C020`) at rows 1-4, columns 5-20.
- G11: the label rows (decompressed $4000-$4FFF) are identical in 0xED/0xEF and 0xEE; the rest differs. No blank
  unreferenced tile exists in the sheet. Price and Spirit Power plates live in the shop map `$82:CCAD` (copy at
  file 0x5D5E1), Wares/Items are stamped from `$81:DBDB`. Element cells: table `$81:87D0` (2x2 words each), read by
  four panel handlers at `$81:84FD/85C1/8681/8741` (object type 0x15, entry `$81:81E3`: battle ally-assist chooser,
  spawned at `$80:95AF/$95EC` when a player with >=1 ally enters a showdown, message `0x0ED`). Verified in phase 8
  cold boots: `ev_battle_elements` (all 4 element pictograms: mountain/drop/gusts/flame) and `ev_shop_sell`
  (Items plate with stocked inventory).
- G13: map `$84:9BCD` is 32x28 raw words; the sign tiles are used once each. The same backdrop serves the
  mid-game report (day_report state) and the ending results.
