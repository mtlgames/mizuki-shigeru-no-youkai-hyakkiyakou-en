# Translator brief - Mizuki Shigeru no Youkai Hyakkiyakou (SNES, 1995)

You translate part of the Japanese script of Mizuki Shigeru no Youkai Hyakkiyakou into English for a fan patch. It is a
sugoroku (roll-and-move) board game on a map of Japan: up to four yokai players (Yukinko, Kappa, Hitotsume, Karakasa)
roll slot reels, land on spaces, recruit yokai as allies, fight showdowns, buy talismans and charms, and race to recruit
each "goal yokai". Enma, King of Hell, will crown the best of them ruler of all yokai. Tone: light, playful, kid-friendly
host text, with Enma as a gruff old king and the shopkeeper as a breezy merchant.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself; do not dispatch subagents.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut (an output
trimming plugin returns a stub).

## Read first
1. `docs/style-reference.md` - voices and example pairs. Match this voice.
2. `build/terms_<batch>.txt` - binding glossary rows for this batch (full table in `glossary.md` if you need more).
3. `docs/synopsis.md` - what the game is, who is who, which messages belong together.

## Input: `work/tl/<batch>.tsv`
`id<TAB>variables<TAB>box<TAB>limit<TAB>Japanese`
- variables: what each `{str_...}` code draws (player name, yokai name, number, place, item name).
- box: the window group; limit: `<px>px x<lines>` = pixels per line and lines per page, plus `max<N>B` where the field
  also has a byte cap (one byte per letter or code). The width is pixels in the game's proportional font (most letters
  5-6 px, i/l/!/. 3 px, space 4 px); a 192px box holds about 34-38 characters.
- Lines are in game order: use neighbours for context.

## Codes (copy every non-layout code exactly; the check compares them)
- `{end}` closes every entry: keep exactly one, at the end.
- `{nl}` new line, `{wait}` wait for a button then a new page. These are yours to place: there is NO automatic word
  wrap, so break every line yourself with `{nl}` to fit the pixel limit, and start a new page with `{wait}` when a
  page would pass the box's line count. Keep JP's `{wait}` page breaks where they carry a beat (a reveal, a pause).
- `{br}` half-line and `{br3}` one-and-a-half-line feeds: keep them where the JP has them.
- `{sp4}` a 4 px blank (padding). `<icon_BE>` / `<icon_BF>` item and charm icons (8 px): keep in place.
- `{str_9E28}` etc. are names and numbers the game draws: keep each one, in whatever position English needs. Never
  glue letters to one ("{str_A36A}th", "{str_9E28}'s" is fine only for a name, never for a number). No "a/an" before a
  name variable. A number variable before a noun: use the plural noun ("{str_A36A} Spirit Power" is fine).
- Choices: a JP line that starts with spaces (`  はい`) is a menu choice the cursor sits beside. In English write each
  choice line starting with exactly six spaces (24 px). Same count of indented lines as the JP.
- List boxes (menus, stat rows, label/value rows): keep the JP's number of lines, one record per line.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII only: straight quotes, `...`, no em dashes, no curly
quotes, no accented letters. Never put a tab inside the English.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run a line against an entry's real limits: `python -X utf8 tools/batches.py fit "text{nl}more{end}" --id <id>`
(prints each line's pixel width and every problem `check` would report for that entry).

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes).
- Keep the speaker audible: Enma's 〜じゃ/〜のじゃ/うむ/そち -> old-king English ("Hmm.", "Well done.", "you there",
  short commanding sentences); the shopkeeper's 〜だい/〜ぜ/まいど -> "What'll it be?", "Thanks a bunch!"; the
  host/advisor's polite です/ます with cheers -> upbeat game-show English.
- Use names and terms exactly as in the glossary (the check enforces them). Never abbreviate to fit: rephrase, move
  words to the next line, or use another page. If a line still can't fit, keep the meaning and report `LONG: id`.
- Honorifics kept (閻魔さま -> Enma-sama). 「」 around a name -> "Name" in double quotes. ！！ -> !!, ？ -> ?.
- Status effects and stats lower-case in prose (poison, sleep, faint), capitalised as labels (HP, Attack, Defense).

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
