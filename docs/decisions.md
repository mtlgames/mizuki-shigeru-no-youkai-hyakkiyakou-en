# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

Source of D1-D8: the owner's standing answers injected by the unattended harness (2026-12-20).

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-20 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). Owner's standing answer. |
| D2 | 2026-12-20 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-20 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-20 | Abbreviations | engine work first (default), abbreviate | Engine work first (skill default); abbreviate only as a flagged last resort. |
| D5 | 2026-12-20 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version. |
| D6 | 2026-12-20 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through checkpoints, report at the end. |
| D7 | 2026-12-20 | Existing saves / savestates | user provides, none | None provided; build the debug tool as usual. |
| D8 | 2026-12-20 | Review agent for independent reviews | this agent, other | `antigravity:gemini-4-neon-high` (replaced by D9). |
| D9 | 2026-12-21 | Review agent for independent reviews | harness setting, D8 | Current harness specifies `codex` via `scripts/review_agent.py`. Follow any newer harness setting. |
| D10 | 2026-12-21 | Three cells too narrow for the full term (reviewer flagged as D4 abbreviations) | widen in phase 7, abbreviate | Resolved in phase 7 (2026-12-21): widened windows `01` (`w=6->10`, 56px), `7B` (`w=17->19`, 128px; Attack/Defense proven 3-digit max via `$84:AEF2`) and `42` (`x=22->20, w=9->11`, 64px, with menu `0D` cursor shifted 16px left in `tools/vwf.asm`), restoring full terms `2 Players/3 Players/4 Players`, `Attack/Defense`, and `Other Yokai` (plus `Assists:` in `82:012C95`). Zero D4 abbreviations remain. |
| D11 | 2026-12-21 | Graphics labels with no room for the word (G10, G11, G13) | widen (engine), pictogram, abbreviate | Agent default under D4/D5, not yet seen by the owner: hour banners say "Hour of the <animal>" (two lines, the animal at 2x); the shop's Spirit Power plate is widened to 10 tiles (shared caps); the element cells 地水風火 (16x16, $81:87D0) become pictograms (mountain, drop, gusts, flame) because the word does not fit and the cell's screen has not been reached to verify a wider layout; the results signs use stacked capitals (ALLIES, SPIRIT / POWER). |
| D12 | 2026-12-21 | Minor wording findings left in `docs/polish.md` | fix all and re-tour, waive | Waived for 1.0 (agent default): all were optional style preferences, none an error; every line passed codex review and the 2-pass visual QA, and any text change forces a re-tour of the scenes that showed it. Fix them in a later version if the owner wants. |
| D13 | 2026-12-22 | Default player names cut to 4 letters (Yuki, Kapa, Hito, Kasa) | keep the 4-byte cap, full names through engine work | Full names: the owner reported "should be Kappa for the default name" (human QA 002), which is D4. Each default name is stored as one code that prints the whole name. Names a player types stay capped at 4 letters (agent default; replaced by D14). |
| D14 | 2026-12-22 | Length of the names a player types | 4 letters (original), up to 7 (what the 8-byte save slot holds) | Longer: "I want longer typed name". Up to 7 letters, stored whole in the save and the high-score table. |
| D15 | 2026-12-22 | Padded numbers drift 2 px left per missing digit ("51000" over "102000" on the ally detail page) | fix every padded number and re-tour, accept | Accepted: "not bad, doesn't need fix". Not an issue in visual QA. |
