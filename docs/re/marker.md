# Engine and marker ROM

Run `python -X utf8 build.py --marker` for the stress ROM and the tab-separated export in
`build/hyakkiyakou_marker.{sfc,tsv}`. The default build remains the phase 3 identity build.
`python -X utf8 tools/marker_check.py` builds, smoke boots and runs the marker tour, the skill's
`boxes.py`, and the pixel checks. Use `--fresh` to regenerate all proof shots. A cached shot is
accepted only with a matching hash of the ROM, emulator driver, Lua scripts, scene, log and PNG.

## Layout

Use `tools/latin.py` for both metrics and encoding. One byte per printable ASCII character. Space
is 00, 0-9 are C0-C9, A-Z are CA-E3, other printable characters take their ASCII value.
80-8F are invisible bearings of 1-16px for fixed cursors. BE/BF are 8px item/charm signs.
The stock F3-FF controls still work (see text.md). Avoid F1 in English, the new font has 256 slots.

LoROM grows from 1.5 to 2 MiB. The original size byte already says 2 MiB. The dump and its
compressed assets remain separate from the following additions.

| Location | Purpose |
|---|---|
| B0:8000+ | Independent copies of every pointed main message, including shared tails; reserves B0:A7AC-ABB9 for the mirrored 519-slot main table used by the six computed ADC #$A7AC yokai readers |
| B1:8E80,8EBC and F9BD-FB0B | Mirrored pointer cells for yokai type/name and prefectures |
| B1:9000 to below F9AF | Other text pools. Each string stays inside one bank. |
| B4-BB:8000-BFFF | Pre-shifted Latin font, one bank per bit position |
| BC:8000-80FF | Advance table, indexed by the encoded byte |
| BD:8000 | Shared VWF routines, assembled by the repo's Asar |

The two printers use the existing cleared tile buffer. Each draw masks off pixels to the right
of the cursor and merges the shifted glyph, then writes the spill tile unless at the right edge.
The game still performs DMA, timing, line breaks, page waits and variable substitution.

## Patch sites

| CPU address | Change |
|---|---|
| 82:A02F / A0F5 | Buffered stamp / advance, rejoin A0F5 / 9DCA |
| 82:A5C0 / A755 | Timed stamp / advance, rejoin A686 / A365 |
| 80:9AD1,9B93,9C0F / 81:8AB7,E6EF,E715,E73B,E761,E787 / 82:9DBC,A357 / 84:AE16 | Main string bank immediates (6 direct + 6 computed ADC #$A7AC yokai readers via $B0:A7AC mirror) |
| 82:9C82,A318,9D1D | Charm, event, ability banks |
| 80:9CB5 / 81:A844,A874,F112,F122,F18E,F19D,F219,F228 | Skill, detail and inventory banks |
| 81:A969,E523,E882,E8C6 / 84:ADE3 | Region subtable bank |
| 81:A84D | Detail copy count, 50 bytes instead of 38. Verify both rows. |
| 82:95A6 | Omit redundant full message 008 prepaint in the 4-tile play-days counter |
| 84:BA8C / B7CD / 80:82EE+16n | Three keyboard pages, empty-input defaults, four-byte high scores |
| 81:E4D3,E4DB,E4E2,E908,E910 / 84:A820 | Inline status, moves remaining and day suffix operands |

Direct pointer arrays remain at their original addresses. `tools/marker.py` lists bank immediate
offsets in file coordinates and checks the old LDA instruction before each change. All four VWF
hooks were disassembled on the built ROM. The routes in `warp.lua` patch emulator memory only.

## Translation handoff

* `docs/boxes.tsv` lists usable advances in pixels. The first word of each note is the number
  of lines. No automatic word wrap. Apply the smallest limit when a string is reused. The
  main-panel origin in the register log is x24 but ink starts at x32 in the opening. Choices
  need 24px of cursor space. In 012 leave the middle divider clear (60px, 8px gap, 68px).
  For 14F the original second page has four lines in a three-line window. Insert another page.
* `tools/marker.py` maps table/index to box. Main tags are hex slots. Other prefixes are P
  (place in file order), V (event), F (charm effect), Y/T (yokai/type), C/I (charm/item),
  E (ability), S (attack), H (score). Tight fields may omit brackets. The second page of 14B
  exercises printable ASCII and two adjacent spaces. Variable-only templates in BUFFER pass
  through so the underlying names and numbers remain visible. 06F is blank padding.
* Retain the 10-byte prefecture, 16-byte battle name, 18-byte type and 50-byte detail limits
  including FF. Type byte 3 is a digit overwritten at runtime. High scores store four bytes
  with no terminator. Normal names store four keys. Keep the grid and selectable key codes
  in sync. Translate all four type rows and all A5 abilities. Exclude the six slotless
  fragments/unused names, empty slots and string-only wrappers from prose batches. Preserve
  the code that supplies their dynamic contents.
* Check the prefix and suffix built directly by the day/move routines in the final build.
  The marker uses temporary short strings. Plan final number alignment and singular/plural
  handling with the translation. Item prices and point totals are generated in WRAM.
* The marker replaces ordinary variable tokens with width stress text. The final fit check must
  expand each variable to its widest runtime value, including nested names, quotes and spacing.
  Keep all printable punctuation encodable. See `tools/measure.py` for the proof format.

## Evidence and limits

The original ROM's window descriptors are at 82:9704 and their initial message IDs at 82:9558.
The first two descriptor words give outer tile width and height. The normal text area uses
width minus 3 and height minus 2, with special cases for panel 00 and the shop. The tour
logs both actual printers in `work/qa/marker/<scene>/log.txt`. The measured x, y, advance
and matched sample are in `work/qa/marker/measured.tsv`. The pixel test searches each proof
shot for a whole matching line, including glyph spacings, and checks all three ASCII rows.
The inventory overlay takes 8px off the submenu. Stats reserve the last tile for the frame.

The sound, info, slot and sample inventory routes call the actual window routines from title
setup for rarely seen layouts. The other routes include a party member, a second inventory
item and a forced level event. These measurements establish budgets per group. They do not
prove that every script ID is reachable, that all dynamic substitutions will fit, or that
text drawn with graphics has been translated. Keep the phase 8 text coverage and visual QA
passes, including the ten separate staff maps in graphics.md.
