# Synopsis - Mizuki Shigeru no Youkai Hyakkiyakou (KSS / Mizuki Pro, SNES 1995)

A sugoroku board game on a map of Japan, from the world of Shigeru Mizuki's yokai. There is no story campaign: the
"story" is the frame around each game, told by Enma and by a cheerful advisor (the host voice of the board messages).

### Who is who
- **Enma** (閻魔, Enma-sama): King of Hell. He has summoned the yokai because the yokai world needs a new ruler
  (君主). Gruff, archaic old-king speech (〜じゃ, うむ, そち). He opens the game (graphics prologue), reacts at the
  interim results, and at the end names the player who becomes chief of all yokai (妖怪のおさ).
- **The players**: four yokai, Yukinko (snow child, ゆきんこ), Kappa (かっぱ), Hitotsume (one-eyed boy, ひとつめ) and
  Karakasa (umbrella yokai, からかさ), each with an A and B colour variant. Human or CPU (おまかせ). Players call each
  other rivals (ライバル).
- **The advisor/host**: unnamed polite voice of the board messages and the goal announcements (です/ます, cheering,
  teasing: "Did you think that was too hard?").
- **The shopkeeper**: a merchant yokai in town shops, breezy and casual (まいど、いらっしゃい！, 〜だい, 〜ぜ).
- **Yokai**: 72 recruitable yokai, each Earth, Water, Wind or Fire type, with a level, HP, Attack/Defense, an
  assist count, a home region, a battle attack and an ability. Some demand Spirit Power, a talisman or a showdown win
  before they join. Each round a "goal yokai" hides somewhere in Japan; recruiting it earns Enma's reward.

### How a game runs
Title menu (Veteran/Continue/Beginner/High Scores), file select, number of players, human or CPU, name entry, number
of play days. Each turn the player spins the slot reels (Talismans add reels or raise the maximum), moves, and lands
on a coloured space: yellow gives a talisman, red loses Spirit Power, blue gains it, green hides traps (poison gas,
sleep gas, pitfalls, Hell), warp spaces jump. Wild yokai appear; rivals can be challenged to a showdown. Shops sell
talismans and charms (kami charms: Sarutahiko, Amaterasu and so on). Midway there are interim results: bonuses for
the most Fire, Water, Wind and Earth allies. When time is up, Enma hears the report and names the new ruler.

Story-pass chapters follow (one `## ` heading each, `scripts:` lists main-table id ranges or whole files).

## Setup and menus
scripts: 82_messages.json:000-01B 82_messages.json:06D-081 82_messages.json:1EA-1EB 80_names.json

## Yokai names
scripts: 82_messages.json:01C-06C 82_messages.json:082-0C9

## Yokai profiles
scripts: 84_yokai.json

## Turns, spaces and recruiting
scripts: 82_messages.json:0CA-0EE 82_messages.json:132-148

## Traps and board events
scripts: 82_messages.json:0FF-11A 82_messages.json:1E2-1E9 82_messages.json:205-206

## Battles and showdowns
scripts: 82_messages.json:0EF-0F0 82_messages.json:149-14A 82_messages.json:1EC-1EC 82_messages.json:1F5-1FB 82_messages.json:203-204 82_messages.json:16D-1B4 84_skills.json

## Shop, talismans and charms
scripts: 82_messages.json:0F1-0FE 82_messages.json:1B5-1E1 82_messages.json:1ED-1F2 84_items.json 84_charms.json

## Talisman and charm effects, yokai abilities
scripts: 82_events.json A5_effects.json

## Enma, goals and results
scripts: 82_messages.json:11B-131 82_messages.json:14B-16C 82_messages.json:1F3-1F4 82_messages.json:1FC-202

## Places
scripts: 81_prefectures.json
