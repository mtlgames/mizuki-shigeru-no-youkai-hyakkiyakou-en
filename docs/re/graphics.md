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
| G2 | boot, f300-560 | vertical credit 株式会社ケイエスエス | BG3 2bpp | glyphs asset 0x238 (`$9F:8000`), map `$A6:81D4` 4x28 (maplog.lua + VRAM dump) | English page in new tiles + map |
| G3 | boot, f560-820 | vertical credit 株式会社水木プロ | BG3 2bpp | asset 0x238, map `$A6:82B4` 4x28 (maplog.lua) | same |
| G4 | boot, f830-1140 | prologue ―閻魔― こよい集まってもらったのは ほかでもない (typed in) | BG3 2bpp | asset 0x238, map `$A6:8394` 32x28 (VRAM dump f960, BG3 render) | same; check the type-in reveal order with English |
| G5 | title | logo 水木しげるの 妖怪百鬼夜行 | BG1 4bpp | tiles asset 0x239 (`$9F:9771`, VRAM word `$2000`), maps `$A6:EC94`/`$A6:F394`/`$A6:FA94` (maplog.lua; BG1 render f1380) | keep Japanese (D5: no official English logo exists); optional English subtitle is a phase-6 call |
| G6 | title | ©1995 水木プロ/KSS | OBJ 16x16, tiles 0xA0-0xAC, 0xC0-0xCC | asset 0x23A (`$9F:D9A2`) bytes 0x1400-0x17BF (`vramfind.py` on the f1380 VRAM dump) | redraw "©1995 Mizuki Pro/KSS" |
| G7 | name entry | SELECT / 次ページ label | text font cells E4/E5 | main font asset 0x058 glyphs 0xE4-0xE5 (fontsheet) | redraw "SELECT: Next" in the new font |
| G8 | menus, board, status | one-cell kanji icons 罠 HP 進 鵺 食 眠 毒 引 → 番 後 別 探 的 and E6-EF (雨 死 骨 災 吸 血 進 命..) | text font cells 01-0F, E6-EF | asset 0x058 (fontsheet; codes in `tbl/jp.tbl`) | English icons or short labels in the new font (phase 5 font plan) |
| G9 | not yet seen | 8x16 copy of the text font | ? | asset 0x213 (`$A3:AEA7`, fontsheet: same glyph order, 32 bytes a glyph) | find its screen with the debug tool; replace with the English font |

| G10 | board, start of each hour | hour banner (子ノ刻 ... 亥ノ刻) | ? | source not found yet; seen in phase 2 runs (`turn_start`, cpu2 game) | find the source in phase 5; redraw |
| G11 | shop (`ev_shop*`) | window labels お品書き / お値段 / 所持霊力 | ? | guess: tiles (framed label style like G10); not checked against msglog | find the source in phase 5; redraw if tiles |
| G12 | battle (`ev_battle*`), results (`ending_results`) | battle panels; results "PLAYER 1-4" (already Latin) | ? | seen in phase 2 proof shots | check in phase 5 which parts are Japanese tiles |

## Not yet reached (add rows when the debug tool / marker tour shows them)
Phase 2 reached the battle screen, Japan areas 0-5, the shop, party/ofuda/settings menus, the ending and results
screens and the high-score screen (states in `work/states/`, list in `tools/debug/scenes.tsv`): G10-G12 above came
from them. Still to check tile by tile in phase 5's marker tour (`jp_left.py` can't see tiles): prefecture banners,
staff credits page (`ending_staff`), game over. The static sweep found no other Japanese glyph sheets in any asset, so
text on those screens is expected to come from the font (strings) or from G2-G12 sources.
