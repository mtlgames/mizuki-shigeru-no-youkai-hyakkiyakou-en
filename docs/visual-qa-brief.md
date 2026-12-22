# Visual-QA reviewer brief - Mizuki Shigeru no Youkai Hyakkiyakou (SNES)

You review contact sheets from the translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text.
- When something looks wrong, compare against the JP twin in the EN|JP pair (`tour_jp/`). If the original shows the
  same layout, fade, or overlap, it is the game's own behaviour: `ok`, with a note.
- Check every Yes/No prompt, selection box, menu row, nameplate, and speech box closely: watch for cursors or
  borders touching letters, clipped right edges, leftover previous text, or off-centre options where the original
  centres them.

## Judge
An `issue` is any of:
- Japanese still visible (except the kept G5 title logo below);
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a banner;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- a cursor or icon covering a letter; two choices joined on one line or under one cursor; a page whose first row is
  blank; text left over from the previous entry or screen (a nameplate or line end not erased); a credits or list
  line cut at a page edge; Japanese pixels left beside English;
- a list whose entries open a detail view with no opened entry on the sheet (`issue`: "detail view not toured");
- a name or term that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet;
- G5 title screen main logo ("水木しげるの 妖怪百鬼夜行"): intentionally kept Japanese per D5 (no official English
  logo exists); the copyright plate below it ("©1995 Mizuki Pro/KSS") is English and IS checked;
- G11 battle assist element pictograms (mountain = Earth, drop = Water, gusts = Wind, flame = Fire): intentional
  pictograms per D11;
- G10 hour banners ("Hour of the Rat" .. "Hour of the Boar", two-line layout with 2x animal name) and G13 results
  signs ("ALLIES", "SPIRIT / POWER" stacked capitals): intentional layouts per D11;
- battle yokai nameplates (main strings 024-06B: `ev_battle*`, `view_01`, `view_02`) are padded with leading spaces up to
  the plate's 15-byte limit (`tools/nameplates.py`), so shorter names end a few px short of the gauge's right end;
- default player names are full ("Yukinko", "Kappa", "Hitotsume", "Karakasa"): a short form ("Yuki", "Kapa", "Hito",
  "Kasa") in a scene is an issue. Names a player types can have up to 7 letters (D14; `stress_full` uses "MWMWMWM" and
  "Shigeru") and must show whole too. This covers every place a player name appears (confirm, status, battle, dialogue,
  ending, high scores);
- numbers of different lengths stacked in one column (HP, spirit power, prices) may end up to 2 px apart per missing
  digit: accepted by the user (D15);
- Left-aligned window text (menu labels, status headers, name-entry prompt, "Allies N", "LV:N", "Assists: N",
  "Items for Sale", "Back", "Human / CPU", confirm panels): the game's window printer left-aligns every window
  starting at x0+16/24px; proportional VWF English naturally leaves extra space on the right compared to fixed-width
  16px Japanese kana, and is NOT off-centre (only truly centred graphics/banners G2/G3/G4/G6/G9/G10/G11 are centred);
- Ally portrait overlapping names in `Allies -> Use` (`stress_widest/sheet`, `party_effect`): the original game draws
  the selected ally's portrait sprite inside the 4-row ally list box (identical in JP);
- Multi-page stress sheets (`stress_*/sheet` and `sheet_2`): `sheet` shows screens 1-6 (load through Allies list) and
  `sheet_2` shows screens 7-11 (including the opened Ally Detail view); `sample_inventory` is a synthetic title-screen
  window test (`00E`) with no interactive detail view;
- Intentional pre-/post-variable line breaks in short announcements (e.g., `"{str_9E28}" / appeared!`,
  `This round's goal yokai is / "{str_9E28}".`, `The player with the most ... is / {str_7028}!`): these keep room
  for the widest 15-char yokai name (`Hitotsume-nyudo`) without overflowing the 192px box;
- String-viewer (`view_*`) sheets show raw script entries inside the 192px opening advisor box with clean short
  placeholders ("Yuki", "Hito", "100", or a full default name) in `{str_*}` buffers; only check for overflow, clipping,
  garbled glyphs, Japanese text, or wrong glossary terms;
- Randomized starting goal yokai and prefecture (`opening`, `board_status`): the game randomly rolls the initial
  goal yokai and prefecture at new-game start using frame-sensitive RNG, so EN and JP tours naturally show different
  yokai/prefecture pairs (e.g., Amanojaku in Saga vs Onibi in Hiroshima);
- Unused-item event lines in `tbl_event/sheet_2` (`82:017477` / `82:01749B`, slots `0x14`/`0x15`): the third line
  "But this item doesn't exist yet." is a faithful translation of the original Japanese text
  (`でも、いまはこのアイテムはないんだ。`) inside those two strings, not leftover text from another screen.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
