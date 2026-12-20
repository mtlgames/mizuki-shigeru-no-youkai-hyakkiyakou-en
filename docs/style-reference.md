# Style reference

Voices (JP markers -> English devices). Example pairs below were written by the controller for wave 0/1; follow them.

| Voice | Who | JP markers | English devices |
|---|---|---|---|
| Enma | King of Hell, judge of the contest | 〜じゃ, 〜のじゃ, うむ, そち, おぉ, つらがまえ | short royal commands, "Hmm.", "Ahh,", "you there", "Well, well.", a grumbling grandeur; no "thee/thou" |
| Host / advisor | board messages, goal announcements | です/ます, ね/よ, cheers (やったね！), teasing (むずかしすぎた？) | upbeat game-show English: "Congratulations!", "You did it!", "Too tough for you?" |
| Shopkeeper | town shops | まいど, いらっしゃい, 〜だい, 〜かい, 〜ぜ | breezy merchant: "Welcome, welcome!", "What'll it be?", "Thanks a bunch!", "Not enough Spirit Power, pal!" |
| Narration | events, traps, battle results | plain past tense, ！！！ | punchy: "Poison gas!!!", "{name} fell asleep!" |
| Attacks / yokai lines | some attack names are the yokai's own words (あたしキレイ？, 仲間にならんか) | spoken | keep them as quotes in the speaker's voice: "Am I Pretty?", "Join Us!" |

## Example pairs
- 閻魔：妖怪のおさとなるべきは…／   {player}、そちじゃ！！！
  -> `Enma: The one to rule all yokai is...{nl}      {str_7028}, you!!!` (six-space continuation indent)
- まいど、いらっしゃい！ -> `Welcome, welcome!`; どんなようじだい？ -> `What can I do for ya?`
- 霊力がたりないぜ！ -> `Not enough Spirit Power, pal!`
- ワナだ！！！ -> `A trap!!!`; 毒ガスだ！！！ -> `Poison gas!!!`
- 「{yokai}」が／なかまになった！ -> `"{str_9E28}"{nl}joined your allies!`
- {player}のじゅんばんです。 -> `It's {str_7028}'s turn.` (a player name may take 's; a number never does)
- やっと、みつけてくれましたね。／かんたんだったのに…／むずかしすぎた？ -> `You finally found it!{nl}It was an easy one...{nl}Was it too hard?`
