# Playtest findings

One line per finding: `- [ ]` open, `- [x]` fixed or ruled (with the reason). Rulings marked "agent default" were not
asked of the owner: reopen any of them for a later version.

## v1.0 release candidate, 2026-12-24 (build SHA-1 `f9ff6588fd76db4b160a27f5e01c485215e72a53`)

Three agent playtests: a new game (Beginner, typed 7-letter name), mid-game (`stress_full.srm`), and the last hour to
the ending and High Scores. No bug caused by the translation blocks play.

### The original game's own behaviour

- [x] Final results screen freezes when every player ends with 0 Spirit Power - original bug, not fixed: the division
  loop at `$81:8BA6-$81:8BB9` divides by the top score. The bytes are identical in both ROMs, and the original freezes
  too when the scores are forced to 0. Listed as a known issue in both READMEs (agent default).
- [x] Spirit Power lost on a red space came back after the message - original behaviour: the same two calls (return
  addresses `$81:D457`, `$81:D4B6`) subtract and then add the amount back on the original ROM.
- [x] "Jade" has no description in the talisman and shop lists - the message is empty in the Japanese ROM too.

### Cosmetic, left for a later version (agent default: any text or graphics change means re-touring its scenes)

- [x] Spirit Power loss roll shows two dashes ("--2200"); not compared with the original's roll box.
- [x] Space-padded numbers leave a gap mid-sentence ("went down by    1600!!", "Day  1 interim results!"); related to D15.
- [x] Results signs: the T of SPIRIT hangs below its sign and the A of ALLIES sits on the torn edge (D11 layout).
- [x] Enma names the ruler with a gap before the comma ("Yuki , you!!!").
- [x] "0 days left" on the first turn of a 1-day game; not compared with the original.
- [x] Wording: `It's the "grassland".`; "it blew the poison gas away" (unclear "it"); Settings > Controls switches
  Human/CPU (glossary term).

### Not reached by the playtests

- A battle fought from the player's side with allies, and winning one.
- Results with 3-4 players or with allies in the bonus pages. The QA tour's scenes cover their text.
