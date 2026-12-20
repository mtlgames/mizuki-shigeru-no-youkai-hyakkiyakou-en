# Polish pass (deferred Minor findings)

One line per finding: `- [ ] id - note`. The polish pass ticks each `[x]` (fixed, or `waived: reason`).
Fixes go through `python -X utf8 tools/batches.py fix FILE`.

## Batch reviews (codex)
- [ ] 82:0173D7 - "Everybody, come on ooover!" keeps the drawn-out おいでー
- [ ] 82:017477 - "this item doesn't exist yet" -> "this item isn't available now" (also 82:01749B)
- [ ] 82:0174DA - "hit X with a poison attack" asserts success; "used a poison attack on X" (also 82:0174EB sleep)
- [ ] 82:017511 - "The bigger your slots number" / "Slots, start!!" read translated; "The higher you roll" / "Let's spin the slots!!"
- [ ] 82:014663 - "sleep damage" -> "Puts a rival to sleep!"
- [ ] 82:014762 - "Big damage to someone" -> "Deals heavy damage to someone"
- [ ] 82:01478B - "faraway players" -> "distant players fight each other"
- [ ] 82:01491D - "The yokai that came was" -> "The visiting yokai was"
- [ ] 82:01439C - "Give Me Life" sounds like revival; "Life, Please!" (also 84:0258B2, glossary row)
- [ ] 82:0143B7 - "Flesh Pelt" -> "Flesh Pellets" (also 84:0258CD, glossary row)
- [ ] 82:014455 - "Play With Me!" -> "Play With Mee!" (also 84:02596B, glossary row)

- [ ] 82:012C95 - "Assist{n}" runs label and number together; "Assists: {n}" if phase 7 widens the 68px half
- [ ] 82:012ECC - five !!!!! and "or the like"; "!!! WARNING !!! ... a mouse or similar devices"
- [ ] 82:013482 - "Move ahead the number you rolled" -> "Move as many spaces as you rolled."
- [ ] 82:0134CB - "your talismans" (also 82:0134F2 "your allies")
- [ ] 82:01350E - "Which ally will you part ways with?"
- [ ] 82:013745 - keep the attack shout's !! if the 180px attack name allows
- [ ] 82:01388D - "The poison's gone!! X can move normally again!!"
- [ ] 82:01390B - "you barely avoided fainting"
- [ ] 82:0139BC - "passed up" instead of "gave up"
- [ ] 82:013AA2 - 日本一 -> "the best in Japan" (glossary wording)
- [ ] 82:013BAE - "Tiiime's up!!" keeps the elongated shout
- [ ] 82:013FB7 - "Easy, easy! Don't get too excited."
- [ ] 82:014475 - "You get 3 reels!" (also 82:014480, 82:01448B)
- [ ] 82:0144F2 - "You swap places with a rival!"

## Waived Important findings
- [x] 82:012BBA, 82:012BE9, 82:013413 - abbreviations in cells too narrow for the full term; waived: D10 (phase 7 tries widening first)
- [x] 82:013534 - fixed to `Release "X"?` / Release / Cancel (glossary menu term)
- [x] 82:014886 - reviewer read かえる/かえない as 替える (change/keep); waived: the charm shop uses 買う (かう/かわない) one line on, so かえる is 買える, an affordability legend ("Can buy / Can't buy"). Confirm on screen in phase 8.
