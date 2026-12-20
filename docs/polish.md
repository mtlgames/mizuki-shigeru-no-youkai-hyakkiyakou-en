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

- [x] 82:012C95 - fixed in phase 7 (`work/review/fix6.tsv`): `LV:{str_9E28}  Assists: {str_9E14}{end}` (1-digit counts proven at `$81:8932/$81:8949`, divider padded to exact x=68)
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
- [x] 82:012BBA, 82:012BE9, 82:013413 - fixed in phase 7 (`work/review/fix6.tsv`, windows `01`, `7B`, `42` widened; D10 resolved with full terms)
- [x] 82:013534 - fixed to `Release "X"?` / Release / Cancel (glossary menu term)
- [x] 82:014886 - reviewer read かえる/かえない as 替える (change/keep); waived: the charm shop uses 買う (かう/かわない) one line on, so かえる is 買える, an affordability legend ("Can buy / Can't buy"). Open question (phase 6 review, Minor): the unreferenced お守りをとりかえますか？ (82:014878) just before it fits the reading Change / Keep / Difference beside the stat comparison. Phase 8 must trace the caller of main slot 1EF and what each row does, and switch to `Change{nl}Keep{nl}Difference{end}` if it is an equipment choice.
- [ ] 82:012ECC - Warning against connecting a mouse or similar device - "or the like" sounds stiff for younger players, and the warning exceeds the glossary's three-exclamation limit - `!!! WARNING !!!{nl}Do not connect a mouse or similar{nl}device to the Multiplayer 5.{end}`
- [x] 82:012BE9 - fixed in phase 7 (`work/review/fix6.tsv`, window `7B` widened to 128px): `Attack {str_9E14} Defense {str_9E28}{end}`
- [x] 82:013413 - fixed in phase 7 (`work/review/fix6.tsv`, window `42` widened to 64px, menu `0D` cursor shifted): `Other Yokai{nl}Back{end}`
- [ ] 82:0134CB, 82:0134F2 - What to do with your talismans or allies - Both prompts sound slightly impersonal alongside the host's direct address elsewhere. - `What will you do with your talismans?{end}` / `What will you do with your allies?{end}`
- [ ] 82:013D62 - A yokai appears! What's your move? - The isolated "Now!" makes the host's excited challenge sound stiff. - `A yokai appeared!!{nl}What's your move!?{end}`
- [ ] 82:01388D / 82:01480D - Poison neutralized, normal movement restored - The two recovery messages use different wording for the same event, and 01388D shifts from third person to second person mid-message. - `{str_7028} shook off the poison!!{nl}They can move normally again!!{end}` / `Lucky!!{wait}{str_7028} shook off the poison!!{end}`
- [ ] 82:014B14 - Damage totals followed by a surprise reversal at 0 HP - The switch from the usual "took" phrasing to stat labels and "...However," makes the host sound more formal just as the suspense peaks - `{str_9DEC} took{nl}{str_9E14} damage.{wait}{str_9E00} took{nl}{str_9E28} damage...{wait}...But wait!{nl}{str_A36A} has 0 HP,{nl}so {str_7028} wins!{end}`
- [ ] 82:014475, 82:014480, 82:01448B - Increase the number of reels - "Your reels go up to 3!" can sound like the maximum reel value, blurring the distinction from the next three talismans - `You get 3 reels!{end}` (likewise 4 and 5).
- [x] 82:014717 - Mystery description shown as five question marks - fixed: `?????{end}` (work/review/fix4.tsv, with the HP counters 82:013CA1/82:014278 and the Music/Effects labels 82:014826/82:01482A)
- [ ] 82:017511 - Higher rolls earn more Spirit Power, followed by an excited countdown - "Your slots number" and "Slots, start!!" sound stiff for the host - `The higher you roll,{nl}the more Spirit Power you get!{nl}Let 'em spin!!{end}`
- [x] 82:013FB7 - The host playfully reins in the winner's excitement - fixed: `Easy, easy!{nl}Don't get carried away!` (work/review/fix5.tsv; Important in the phase-6 story re-review)
- [ ] 82:013BD5 / 82:014A42 - The host concludes the report and Enma commends everyone's efforts - The two versions of the same ceremony vary unnecessarily in register and wording. Preserve the extra "Hmm." in the first version - `That's all!{wait}` and `Enma: I commend you all{nl}      for your hard work.{wait}` in both.
- [x] 82:012BBA - fixed in phase 7 (`work/review/fix6.tsv`, window `01` widened to 56px): `2 Players{nl}3 Players{nl}4 Players{end}`
- [x] 82:012BE9 - fixed in phase 7 (`work/review/fix6.tsv`, window `7B` widened to 128px): `Attack {str_9E14} Defense {str_9E28}{end}`
- [x] 82:012C95 - fixed in phase 7 (`work/review/fix6.tsv`, divider bearing-padded to x=68): `LV:{str_9E28}  Assists: {str_9E14}{end}`
- [ ] 82:012ECC - Multiplayer 5 connection warning - "Or the like" sounds stiff for younger players, and the heading exceeds the three-exclamation limit. - `!!! WARNING !!!{nl}Do not connect a mouse or similar{nl}device to the Multiplayer 5.{end}`
- [ ] 82:014475, 82:014480, 82:01448B - Increase the number of reels to 3, 4 or 5 - "Your reels go up to 5!" sounds too similar to the following talismans that increase the maximum number on each reel. Make the distinction clearer across both item families. - `You get 3 reels!{end}` / `You get 4 reels!{end}` / `You get 5 reels!{end}`
- [ ] 82:013BAE - The host draws out the time-up announcement - "Time's up!!" loses the game-show flourish that marks the end of play - `Tiiime's uuup!!{nl}Now, Enma-sama awaits us!!{nl}Let's go!!{end}`
- [ ] 82:013BD5 / 82:014A42 - Two versions of the same closing report and royal judgment - The English varies the host's sign-off and Enma's commendation despite identical Japanese wording. Keep the extra "Hmm." unique to 013BD5 - Use `That is all.` and `Enma: I commend you all{nl}      for your hard work.` in both versions.
- [ ] 82:013BAE - Drawn-out time's-up announcement - The host loses the playful, exaggerated game-show call. - `Tiiime's up!!{nl}Now, Enma-sama awaits us!!{nl}Let's go!!{end}`
- [ ] 82:013BD5 / 82:014A42 - The host concludes the report and Enma commends everyone - The two versions vary in formality and phrasing despite nearly identical Japanese. Standardize the shared lines while preserving Enma's extra "Hmm." in 013BD5. - `That's all, sir!` / `Enma: I commend you all{nl}      for your hard work.`
- [ ] 82:012ECC - Warning against connecting a mouse or similar device to the Multiplayer 5 - "Or the like" sounds stiff for a kid-friendly game, and the five exclamation marks on each side exceed the glossary limit - `!!! WARNING !!!{nl}Do not connect a mouse or similar{nl}device to the Multiplayer 5.{end}`
- [ ] 82:0130FB - Please enter your name - The bare label loses the direct, friendly instruction used elsewhere in setup - `Enter name (Select: next page){end}`
- [ ] 82:013D37, 82:013DF2 - Win a showdown to recruit the yokai - The repeated three-line split interrupts the advisor's natural rhythm before the key condition. - `To recruit it, you must{nl}win a showdown.{end}`
