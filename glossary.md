# Glossary - Mizuki Shigeru no Youkai Hyakkiyakou (SNES, 1995)

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.
Widths: pixels in the phase-5 font (`python -X utf8 tools/batches.py fit "text" --box GROUP`), most letters 5-6 px.

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (閻魔さま -> Enma-sama). Name order: Western (D1).
- Romanisation: official English where it exists, else Hepburn without macrons (D2). Yokai keep their romanised
  Japanese names (Mizuki's own convention in English editions); the yokai detail page adds a short English gloss.
- Credits: English (D3). Graphics text: all translated except the title logo (D5).
- Abbreviations: full terms; engine work first (D4). Flagged last-resort abbreviations: the two shared board
  squares (Ishi/Fuku, Kaga/Toku: 9-byte place field) and the 4-letter default high-score names (4-byte field).
- Register: a light, playful board-game host. Enma speaks like an old king (archaic, gruff: "thou" no, "ye" no;
  "Hmph.", "Well done, my subject."). Shopkeeper: breezy merchant ("Welcome, welcome!", "What'll it be?").

## Style rules
- Punctuation map: 「」 -> "..." around yokai, item and attack names; ・・・ / … -> ...; ！！ -> !! (keep at most
  three); ？ -> ?; ー (long vowel in shouts) -> repeated letters. No curly quotes, no em dashes (ASCII only).
- Variables: never glue a suffix to a variable ("{str_A36A} Spirit Power", not "{str_A36A}pts"); no "a/an" before a
  name variable; numbers before a noun take the plural noun unless the JP is clearly singular (the game can't vary).
- Choices: each choice line starts with exactly six spaces (24 px cursor gap), as the check enforces.
- Line breaks: no automatic wrap. Break with {nl}; at most the box's lines per page, then {wait} for a new page.
- Speaker labels in Enma's speeches: "Enma: " then the line; a continuation line under it is indented six spaces.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 閻魔 | Enma | | King of Hell, gathers the yokai to choose their new ruler. 閻魔さま -> Enma-sama | Emma, Yama, Enma-dai-o |
| ゆきんこ | Yukinko | | player character (snow child); 4-byte default player & high-score name "Yuki" | |
| かっぱ | Kappa | | player character; 4-byte default player & high-score name "Kapa" | |
| ひとつめ | Hitotsume | | player character (one-eyed boy); 4-byte default player & high-score name "Hito" | |
| からかさ | Karakasa | | player character (umbrella yokai); 4-byte default player & high-score name "Kasa" | |
| 君主 | ruler | | the yokai throne the players compete for; 君主のざ -> the ruler's throne | king |
| 妖怪のおさ | chief of all yokai | | | |
| ライバル | rival | | the other players | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 北海道 | Hokkaido | 54px 9B | | |
| 青森 | Aomori | | | |
| 秋田 | Akita | | | |
| 岩手 | Iwate | | | |
| 山形 | Yamagata | | | |
| 宮城 | Miyagi | | | |
| 福島 | Fukushima | | | |
| 栃木 | Tochigi | | | |
| 群馬 | Gunma | | | |
| 茨城 | Ibaraki | | | |
| 埼玉 | Saitama | | | |
| 東京 | Tokyo | | | |
| 神奈川 | Kanagawa | | | |
| 千葉 | Chiba | | | |
| 新潟 | Niigata | | | |
| 富山 | Toyama | | | |
| 石川・福井 | Ishi/Fuku | | one square for both; flagged abbreviation (9-byte field) | |
| 長野 | Nagano | | | |
| 岐阜 | Gifu | | | |
| 山梨 | Yamanashi | | | |
| 静岡 | Shizuoka | | | |
| 愛知 | Aichi | | | |
| 京都 | Kyoto | | | |
| 兵庫 | Hyogo | | | |
| 滋賀 | Shiga | | | |
| 三重 | Mie | | | |
| 奈良 | Nara | | | |
| 大阪 | Osaka | | | |
| 和歌山 | Wakayama | | | |
| 鳥取 | Tottori | | | |
| 島根 | Shimane | | | |
| 岡山 | Okayama | | | |
| 広島 | Hiroshima | | | |
| 山口 | Yamaguchi | | | |
| 香川・徳島 | Kaga/Toku | | one square for both; flagged abbreviation (9-byte field) | |
| 高知 | Kochi | | | |
| 愛媛 | Ehime | | | |
| 福岡 | Fukuoka | | | |
| 佐賀 | Saga | | | |
| 大分 | Oita | | | |
| 熊本 | Kumamoto | | | |
| 宮崎 | Miyazaki | | | |
| 鹿児島 | Kagoshima | | | |
| 長崎 | Nagasaki | | | |
| 沖縄 | Okinawa | | | |
| 地獄 | Hell | | also じごく | |
| 日本 | Japan | | 日本一 -> the best in Japan | |
| せつげん | snowfield | | terrain names 156-164 | |
| そうげん | grassland | | | |
| もり | forest | | | |
| やま | mountains | | | |
| ゆきやま | snowy mountains | | | |
| まち | town | | | |
| むら | village | | | |
| はまべ | beach | | | |
| うみ | sea | | | |
| はし | bridge | | | |
| はか | graveyard | | | |
| たんぼ | rice paddy | | | |
| いけ | pond | | | |
| さきゅう | sand dunes | | | |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 妖怪 | yokai | | plural yokai (no -s) | youkai, monster, demon |
| 霊力 | Spirit Power | | the points/currency; 霊力値 -> Spirit Power | SP, Reiryoku, spirit points |
| 子ノ刻 .. 亥ノ刻 | Hour of the Rat, Ox, Tiger, Rabbit, Dragon, Snake, Horse, Sheep, Monkey, Rooster, Dog, Boar | | turn banners (gfx G10), zodiac hours | Rat Hour, hour 1 |
| お品書き / お値段 / 持ち物 | Wares / Price / Items | | shop label plates (gfx G11) | Menu |
| 仲間 / なかま | ally / allies / recruit / join | | 仲間にする -> recruit, make an ally; 仲間妖怪 -> ally yokai | partner, friend |
| 協力 | assist | | how many times an ally can help (協力回数) | |
| おふだ | talisman | | the usable items (ofuda) | ofuda, card |
| お守り / おまもり | charm | | the equipped kami charms (omamori) | amulet |
| 力くらべ | showdown | | a contest of strength with a rival or a yokai | duel |
| 戦闘 / せんとう | battle | | | |
| ゴール妖怪 | goal yokai | | the yokai every player is racing to recruit | target |
| スロット | slots | | the reel roll that sets movement | |
| ドラム | reel | | one reel of the slots | drum |
| ＧＲＩＤ | space | | board squares (黄 yellow, 赤 red, 青 blue, 緑 green, ワープ warp) | grid, square |
| ハイパーじょうたい | Hyper mode | | | |
| オーバーロード | Overload | | | |
| 毒 | poison | | | |
| 眠り / ねむり | sleep | | | |
| 気ぜつ / きぜつ | faint | | | |
| 中間発表 | interim results | | | |
| 結果発表 | final results | | | |
| エンカウント妖怪 | wild yokai | | | |
| 攻撃力 | Attack | | also 攻 in stat rows | |
| 戦闘力 | battle power | | prose | |
| 力くらべ | showdown | | "Have a showdown?" | |
| あいさつ | Greet | | encounter menu | |
| まわり | Look | | board menu | |
| いどう / ひょうじ / じかん / そうさ | Move / Display / Time / Controls | | options menu | |
| じょうれん / つづき / しょしんしゃ | Veteran / Continue / Beginner | | file menu | |
| セーブしない | Don't Save | | | |
| わかれる | Release | | menu; "part ways" in prose | |
| 販売品目 | Items for Sale | | | |
| 体力 | HP | | prose and labels | |
| 防御力 | Defense | | | |
| 地の妖怪 / 地妖怪 | Earth yokai | | type label: LV:0{nl}Earth | |
| 水の妖怪 / 水妖怪 | Water yokai | | | |
| 風の妖怪 / 風妖怪 | Wind yokai | | | |
| 火の妖怪 / 火妖怪 | Fire yokai | | | |
| 管轄 | domain | | the region a yokai belongs to | |
| にんげん | Human | | player control | |
| おまかせ | CPU | | computer control | Auto |
| ハイスコア | High Scores | | | |
| ターイムアップ | Time's up | | | |

## Yokai (main 01C-06C ally list, 88px/15 bytes; detail page 84:8EBC is "Name{nl}gloss")
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 竜 / りゅう | Ryu | | detail: Dragon | |
| みずち / 蛟 | Mizuchi | | detail: River dragon | |
| 牛鬼 | Gyuki | | detail: Ox demon | Ushioni |
| 化けくじら / 化け鯨 | Bake-kujira | | detail: Ghost whale | |
| がしゃどくろ | Gashadokuro | | detail: Giant skeleton | |
| 大だこ / 大蛸 | Odako | | detail: Giant octopus | |
| 土グモ / 土蜘蛛 | Tsuchigumo | | detail: Earth spider | |
| おとろし | Otoroshi | | detail: Shrine-gate beast | |
| きりん / 麟麒 | Kirin | | detail: Sacred beast | |
| バサン / 波山 | Basan | | detail: Fire-breathing fowl | |
| 百足 | Mukade | | detail: Giant centipede | |
| 一目連 | Ichimokuren | | detail: One-eyed storm god | |
| 大グモ / 大蜘蛛 | Ogumo | | detail: Giant spider | |
| 蛇神 | Jashin | | detail: Snake god | |
| 清姫 | Kiyohime | | detail: Serpent maiden | |
| 木霊 | Kodama | | detail: Tree spirit | |
| たんころりん | Tankororin | | detail: Persimmon spirit | |
| 一本ダタラ | Ippon-datara | | detail: One-legged giant | |
| ぬらりひょん | Nurarihyon | | detail: Old yokai boss | |
| 磯女 | Iso-onna | | detail: Shore woman | |
| おぼろ車 / 雕車 | Oboro-guruma | | detail: Phantom oxcart | |
| かに坊主 | Kani-bozu | | detail: Crab monk | |
| 大かむろ | Okamuro | | detail: Giant face | |
| 泥田坊 | Dorotabo | | detail: Mud-field ghost | |
| 一目入道 | Hitotsume-nyudo | | detail: One-eyed giant monk | |
| 白うねり / 白溶腐 | Shirouneri | | detail: Old-rag dragon | |
| 百目 | Hyakume | | detail: Hundred eyes; 百目とばし is an attack | |
| ぬえ / 鵺 | Nue | | detail: Chimera | |
| 網切 | Amikiri | | detail: Net cutter | |
| ばく | Baku | | detail: Dream eater | |
| 輪入道 | Wanyudo | | detail: Burning wheel | |
| 雲外鏡 | Ungaikyo | | detail: Mirror spirit | |
| ぬりかべ | Nurikabe | | detail: Living wall | |
| 万年竹 | Mannendake | | detail: Ageless bamboo | |
| 川熊 | Kawakuma | | detail: River bear | |
| 一反木綿 | Ittan-momen | | detail: Flying cloth | |
| かみきり | Kamikiri | | detail: Hair cutter | |
| 川姫 | Kawahime | | detail: River princess | |
| かまいたち / 鎌鼬 | Kamaitachi | | detail: Sickle weasel; also an attack name | |
| 白坊主 | Shirobozu | | detail: White monk | |
| 朱の盆 | Shu-no-bon | | detail: Vermilion face | |
| ぬっぺふほふ | Nuppefuhofu | | detail: Walking flesh | |
| キツネ火 / 狐火 | Kitsunebi | | detail: Fox fire | |
| うば火 / 姥火 | Ubabi | | detail: Old hag's fire | |
| がんぎ小僧 / 岸涯小僧 | Gangi-kozo | | detail: Riverbank imp | |
| やたがらす / 八咫烏 | Yatagarasu | | detail: Three-legged crow | |
| 枕返し | Makuragaeshi | | detail: Pillow flipper | |
| さがり | Sagari | | detail: Hanging horse head | |
| あまのじゃく / 天邪鬼 | Amanojaku | | detail: Contrary imp | |
| せこ | Seko | | detail: Mountain sprite | |
| かぶそ | Kabuso | | detail: Trickster otter | |
| 呼び子 | Yobiko | | detail: Echo spirit | |
| 山じじい / 山爺 | Yamajiji | | detail: Mountain old man | |
| ひょうすえ | Hyosue | | detail: Hairy river imp | |
| ひょうとく | Hyotoku | | detail: Lucky-faced boy | |
| 手の目 | Te-no-me | | detail: Eyes in palms | |
| 砂かけ婆 | Sunakake-baba | | detail: Sand-throwing hag | |
| ザン | Zan | | detail: Mermaid | |
| こなきじじい / 児啼爺 | Konaki-jiji | | detail: Crying old man | |
| 岩魚坊主 | Iwana-bozu | | detail: Char-fish monk | |
| 小豆洗い | Azukiarai | | detail: Bean washer | |
| 油すまし | Abura-sumashi | | detail: Oil sprite | |
| 雨女 | Ame-onna | | detail: Rain woman | |
| お歯黒べったり | Ohaguro-bettari | | detail: Black-toothed face | |
| なまはげ / 生剥 | Namahage | | detail: New Year ogre | |
| オゴメ | Ogome | | detail: Cackling bird | |
| 化けぞうり / 化け草履 | Bake-zori | | detail: Haunted sandal | |
| カシャボ | Kashabo | | detail: Mountain child | |
| コロポックル | Koropokkuru | | detail: Little folk | |
| オボ | Obo | | detail: Clinging spirit | |
| 鬼火 | Onibi | | detail: Demon fire | |
| ガマ / 蝦蟇 | Gama | | detail: Giant toad | |

## Charms (84:D26C, 88px with the icon)
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| さるたひこ | Sarutahiko | | kami charm | |
| あしなづち | Ashinazuchi | | | |
| てなずち | Tenazuchi | | | |
| すくなひこな | Sukunahikona | | | |
| かみむすび | Kamimusubi | | | |
| すせりびめ | Suseribime | | | |
| おおものぬし | Omononushi | | | |
| いわなが | Iwanaga | | | |
| おとたちばな | Ototachibana | | | |
| あめのうずめ | Amenouzume | | | |
| あめわかひこ | Amewakahiko | | | |
| たかむすび | Takamusubi | | | |
| とよたまびめ | Toyotamabime | | | |
| くまそたける | Kumasotakeru | | | |
| ほおり | Hoori | | | |
| くにのみやつこ | Kuninomiyatsuko | | | |
| ほすせり | Hosuseri | | | |
| ほでり | Hoderi | | | |
| あめのとりふね | Amenotorifune | | | |
| ににぎ | Ninigi | | | |
| あめのさぐめ | Amenosagume | | | |
| たけみかづち | Takemikazuchi | | | |
| たぢからお | Tajikarao | | | |
| おもいかね | Omoikane | | | |
| いしこりどめ | Ishikoridome | | | |
| おおなむち | Onamuchi | | | |
| いくたまより | Ikutamayori | | | |
| かぐつち | Kagutsuchi | | | |
| よもつしこめ | Yomotsushikome | | | |
| たまのおや | Tamanooya | | | |
| くしなだ | Kushinada | | | |
| たけみなかた | Takeminakata | | | |
| やまとひめ | Yamatohime | | | |
| おおうす | Ousu | | | |
| あめのおしひ | Amenooshihi | | | |
| やまとたける | Yamatotakeru | | | |
| おおくにぬし | Okuninushi | | | |
| すさのお | Susanoo | | | |
| つくよみ | Tsukuyomi | | | |
| いざなみ | Izanami | | | |
| いざなぎ | Izanagi | | | |
| あまてらす | Amaterasu | | | |
| かぜのまもり | Wind Charm | | | |
| みずのまもり | Water Charm | | | |
| ほのおのまもり | Fire Charm | | | |
| だいちのまもり | Earth Charm | | | |

## Talismans and other items (84:D09D, 88px with the icon)
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| スカ / ス カ | Dud | | empty slot result | |
| みつめいし | Three-Eye Stone | | 3 reels | |
| よつめいし | Four-Eye Stone | | 4 reels | |
| いつつめいし | Five-Eye Stone | | 5 reels | |
| ひとつめいし / 一つ目石 | One-Eye Stone | | cuts a rival to 1 reel | |
| ごのおふだ | Talisman of 5 | | reels go up to 5 | |
| ろくのおふだ | Talisman of 6 | | | |
| ななのおふだ | Talisman of 7 | | | |
| とびうめのえだ | Flying Plum Twig | | warp | |
| てんそうのいん | Transfer Seal | | swap places | |
| ひきよせあみ | Pull-In Net | | | |
| じごくのきっぷ | Ticket to Hell | | | |
| ようきのこな | Aura Powder | | ようき = yokai aura | |
| ようきのたま | Aura Orb | | | |
| ようきのつぶ | Aura Grain | | | |
| ようきどりんく | Aura Drink | | | |
| ようきばくだん | Aura Bomb | | unused | |
| みがわりふだ | Proxy Talisman | | | |
| めざめのはり | Waking Needle | | | |
| どくけしこ | Antidote | | | |
| やみのかたまり | Lump of Darkness | | | |
| ちからふだ | Power Talisman | | | |
| ばけひるのふだ | Leech Talisman | | | |
| ようかいびいむ | Yokai Beam | | | |
| さそいのはな | Luring Flower | | | |
| しんぴのふだ | Mystic Talisman | | | |
| さぎのくちばし | Heron's Beak | | | |
| とりかぶと | Wolfsbane | | | |
| ねむりきのこ | Sleep Mushroom | | | |
| かくれみの | Hiding Cloak | | | |
| うちでのこづち | Magic Mallet | | | |
| ふるまいざけ | Party Sake | | | |
| でんげき | Shock | | | |
| らいげき | Thunderbolt | | | |
| ひかるまがたま | Shiny Magatama | | | |
| はごろも | Feather Robe | | | |
| ひみこのゆびわ | Himiko's Ring | | | |
| おうけのうつわ | Royal Vessel | | | |
| やさかのたま | Yasaka Jewel | | | |
| やたのかがみ | Yata Mirror | | | |
| くさなぎ | Kusanagi | | | |
| すいしょう | Crystal | | | |
| ひすい | Jade | | | |
| せきぎょく | Garnet | | | |
| こうぎょく | Ruby | | | |
| こんごうせき | Diamond | | | |
| かなしばり | Bind Spell | | unused | |
| しかけはなび | Trick Firework | | unused | |
| ２つめのいし | Two-Eye Stone | | goal-yokai demand in 13A | |

## Attacks (84:D73A, and main 16D-1B4 in 88px/15 bytes)
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| ごう雷 | Thunderclap | | | |
| しんきろう | Mirage | | | |
| 子牛鬼 | Little Gyuki | | | |
| 骨かなづち | Bone Hammer | | | |
| 骨なげ | Bone Toss | | | |
| 大あらし | Great Storm | | | |
| しばりつける | Bind | | | |
| おしつぶす | Crush | | | |
| 天災せんこく | Doom Decree | | | |
| 炎のおたけび | Fire Roar | | | |
| かみつく | Bite | | | |
| 暴風 | Gale | | | |
| 吸血 | Bloodsuck | | | |
| しっぽ | Tail Whip | | | |
| こいの炎 | Flame of Love | | | |
| 森のいかり | Forest's Wrath | | | |
| カキつぶて | Persimmon Pelt | | | |
| ふみつけ | Stomp | | | |
| 仲間にならんか | Join Us! | | | |
| 石になれ | Turn to Stone! | | | |
| 大ばさみ | Giant Pincers | | | |
| ほえる | Howl | | | |
| まっ赤な泥 | Crimson Mud | | | |
| 怪力 | Brute Force | | | |
| くさったにおい | Rotten Stench | | | |
| 百目とばし | Hyakume Volley | | | |
| はさみ | Snip | | | |
| ゆめを食うぞ | I Eat Dreams! | | | |
| ひき逃げ | Hit and Run | | | |
| フウコン鏡 | Soul Mirror | | | |
| ぬりこむ | Wall In | | | |
| キュウセイ | Life Drain | | | |
| てっぽう水 | Flash Flood | | | |
| まきつく | Coil | | | |
| 命をください | Give Me Life | | | |
| 大鎌 | Great Sickle | | | |
| こんなかおかい？ | This Face? | | | |
| 肉つぶて | Flesh Pelt | | | |
| 火炎 | Flame | | | |
| バリバリ食う | Crunch Munch | | | |
| くちばし | Beak | | | |
| ねむり砂 | Sleep Sand | | | |
| あたまわるぞ！ | I'll Split Ya! | | | |
| いしなげ / 石なげ | Stone Toss | | | |
| 石をなげる | Throw Stones | | | |
| ひとりズモウ | Solo Sumo | | | |
| 死へのさそい | Call of Death | | | |
| むさぼる | Devour | | | |
| かっぱらい | Snatch | | | |
| ゼニなげ | Coin Toss | | | |
| 手をいただく | A Hand, Please! | | | |
| 砂かけ | Sand Toss | | | |
| ツナミせんこく | Tsunami Warning | | | |
| だきつく | Cling | | | |
| せっぽう | Sermon | | | |
| 小豆なげ | Bean Toss | | | |
| すべり油 | Slick Oil | | | |
| ごう雨 | Downpour | | | |
| あたしキレイ？ | Am I Pretty? | | | |
| ほうちょう | Kitchen Knife | | | |
| オゴメわらい | Ogome Cackle | | | |
| ゆかいなおどり | Merry Dance | | | |
| あそんでくれよう | Play With Me! | | | |
| やめてくれよぉ | Pleeease Stop! | | | |
| からみつく | Entangle | | | |
| ねんえき | Slime | | | |
| ふぶき | Blizzard | | | |
| おさらカッター | Dish Cutter | | | |
| メカラびいむ | Eye Beam | | | |
| 大かいてん！ | Big Spin! | | | |
| ゆきだるまラッシュ | Snowman Rush | | | |
| 水てっぽう | Water Pistol | | | |
| なめる | Lick | | | |
| 雨ふらし | Rainmaker | | | |

## Decisions from earlier batches
- wave 0 (controller) names and terms above; the battle nameplates 082-0C9 are generated from 01C-06C.
