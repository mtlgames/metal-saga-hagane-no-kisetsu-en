# Glossary - Metal Saga: Season of Steel (メタルサーガ 鋼の季節)

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.
Names of items, tank parts, monsters, places and apps are not repeated here: their English in `script/h_item_name.json`, `t_item_name.json`, `mon_name.json`,
`places.json` and `appliname.json` is just as binding, and `tools/batches.py` enforces it.

## Rulings (options and reasons in docs/decisions.md)
- Honorifics: kept and hyphenated on names (`-san`, `-sama`, `-chan`, `-kun`). Name order: Western.
- Names: official English (PS2 *Metal Saga*, the 2026 remaster's title) first, then Hepburn without macrons. Names that are a joke or a riddle in Japanese get an
  English name that does the same job (D11).
- Credits: English.
- Abbreviations: none. Full names and terms everywhere; change the engine before shortening.
- Register: spoken American English, rough and funny. Swearing up to "damn", "hell", "ass", "bastard".

## Style rules
- `ジェシィ「...` -> `Jesse: ...` as often as the Japanese shows the name; `「...` without a name -> the words alone, no quotation marks. Quotations inside speech: "...".
- `・・・・`, `…` -> `...`; `！？` -> `!?`; full-width letters and digits -> plain ones; `Ｇ` -> `100 G`; `ＨＰ` -> `HP`; `Ｌｖ` -> `Lv`.
- クルマ is any vehicle: "ride", "wheels" or "car" in speech, "vehicle" in menus and help. 戦車 is "tank".
- 坊主 / ぼうず -> "kid"; ぼうや (Zaza, Ingrid) -> "boy"; おっさん -> "old man", "pops"; お兄ちゃん -> "mister" from a strange child.
- The player is a boy of about twelve to fifteen, son of Rebanna, brother of Karen: "he", "boy", "kid".
- System messages (shops, saving, repair) use one wording everywhere: see `docs/style-reference.md`, System text.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| ジェシィ/ジェシイ | Jesse | | man, hunter, "Jesse the Gale" | Jessie, Jessy, Jecy |
| カレン | Karen | | the player's elder sister | |
| クリフ | Cliff | | old mechanic, foster father | Clif |
| レバンナ | Rebanna | | the player's dead father, he | Levanna, Rebana |
| キキ | Kiki | | little girl at the farm | |
| イングリッド | Ingrid | | veteran soldier | Ingred |
| ナノ・アダム | Nano Adam | | robot double of Ingrid | |
| サージ | Surge | | boy hacker | Serge, Sarge |
| カイエ | Cahier | | Surge's dead grandfather, the legendary hacker | Kaye, Caye |
| ザブ | Zabu | | Jesse's self-made henchman | Zab |
| ドクター・ミンチ/Ｄｒ．ミンチ/Dr.ミンチ | Dr. Minchi | | revives the dead | Minch, Mince |
| ミンチ | Minchi | | | |
| イゴール | Igor | | Minchi's servant | |
| ローラ | Laura | | a brain in a jar | |
| ムルア | Mulua | | head of the traders | |
| サシバ | Crown | | apprentice safecracker; 差し歯 = false tooth | Sashiba |
| ギンバ | Silvertooth | | toothless master safecracker; 銀歯 | Ginba |
| タニア | Tania | | Gappone's daughter | Tanya |
| レオーニ/レオ－ニ/レオーに | Leoni | | cook, man | Leonie |
| メグ | Meg | | mechanic, girl | |
| マリオン | Marion | | soldier, woman | |
| ポチ | Pochi | | the dog | |
| ファング | Fang | | bounty hunter, "Eternal Fang" | |
| ザザ | Zaza | | マダム・ザザ = Madam Zaza | Madame |
| イリヤキン | Ilyakin | | Zaza's cook | |
| ツナデ | Tsunade | | diver, says her own name | |
| ユウヤケ | Sunset | | orphan boy of Paradise Isle | Yuyake |
| ヤシノキ | Palmtree | | old man of Paradise Isle | Yashinoki |
| コーリー | Cowrie | | Ingrid without her memory: don't say so early | Corey |
| シリング | Shilling | | old man at Baroque Bridge | Schilling |
| ツリソゲ | Skilling | | his drunk ex-partner; the two names must look alike | Tsurisoge |
| マシュー | Matthew | | boy, leader of the Baroque Gang | Mathew |
| デアボラ | Diabola | | snake woman | Deabola |
| デシャン | Deschamps | | her cold strategist | Deshan |
| デウード | Dewood | | her brute | Deudo |
| ペッパーマン教授 | Professor Pepperman | | | |
| ペッパーマン | Pepperman | | | |
| 教授 | Professor | | | |
| Ｂナス | Aubergina | | his adoring assistant; 米ナス = big eggplant, also "Venus" | Venus |
| ナジモド | Nadimod | | hermit of the swamp | |
| ブヒッパー | Flippork | | his pet | |
| ミレイ | Mirei | | hostess on the ferry | |
| セルゲイ | Sergei | | ferry guard | Sergey |
| ドナ | Donna | | | |
| 超タナカ/超タカナ | Super Tanaka | | broken puns | |
| ベコ | Beko | | country hunter from Subwai | |
| イー | Yi | | eldest of three crooks | |
| アル | Er | | second | |
| サン | San | | third, only ever "Yeah, yeah!" | |
| サトル | Satoru | | boy with a sick sister | |
| ノア | Noah | | the computer | |
| イオン船長 | Captain Ion | | | |
| イオン | Ion | | | |
| アリッサ | Alyssa | | his dead wife | |
| アニー/アニ－ | Annie | | waitress and dancer | |
| ハン爺 | Old Han | | | |
| ロボ | Robo | | Surge's robot | |
| イクラ | Ikura | | daughter of the Toro family | |
| ケイジ | Keiji | | her brother | |
| チュウトロ男爵 | Baron Chutoro | | | |
| オートロ爺 | Old Otoro | | | |
| シルベスター | Sylvester | | the Baron's dog | |
| ロイ | Roy | | guard, food first | |
| ウド | Udo | | factory doorman | |
| ジム | Jim | | factory guard | |
| カーバイ | Carbuy | | car dealer | |
| ジョニーＤバッド/ジョニ－Ｄバッド | Johnny D. Bad | | mutant rocker | |
| ジョニー/ジェニー | Johnny | | | |
| ガッポーネ | Gappone | | boss of Flamingo Ville | Capone |
| ザギ | Zagi | | his man | |
| アイカ | Aika | | hostess | |
| サトミ | Satomi | | dancer | |
| トオル | Toru | | her suitor | Tooru |
| メロン | Melon | | parody of "Run, Melos!" | |
| エバ・グレイ | Eva Gray | | scientist | Grey |
| エバ・ブレイ | Eva Bray | | Minchi's mistake for Gray | |
| エバ | Eva | | | |
| マンデー | Monday | | her robot | |
| サタデー | Saturday | | her robot | |
| マリリン・グレイ | Marilyn Gray | | killer android | Grey |
| マリリン | Marilyn | | | |
| Ｄｒ．Ｌ/Ｄｒ．レジェンド | Dr. L / Dr. Legend | | scrap scholar of Quattro Hole | |
| エリー | Ellie | | his android | Elly |
| タッカー | Tucker | | raft builder | |
| マチコ | Matchiko | | match girl | Machiko |
| 老人 | Old Man/old man | | | |
| 少女 | Girl | | | |
| 旅の男 | Traveler | | | |
| 女の声 | Woman's Voice | | | |
| 店主 | Shopkeeper | | | |
| メイド | Maid | | | |
| コック | Cook | | | |
| 親方 | Boss/Master | | | |
| 子分 | Henchman/Henchmen/Lackey/Lackeys | | | |
| ガッポーネの部下 | Gappone's Man/Gappone's Men | | | |
| 酒場のオヤジ | Barkeeper | | | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| ホタル街 | Firefly Row | | shanty town of the Mutes | |
| 迷いの森 | Lost Woods | | | |
| ソウコ街 | Warehouse Row | | Toro's slum | |
| 地獄谷 | Hell Valley | | | |
| 聖なる泉 | Holy Spring | | | |
| ご神木 | Sacred Tree | | | |
| 神の煙突 | God's Chimney | | | |
| トロ酒場 | Toro Tavern | | | |
| バー・フラミンゴ | Bar Flamingo | | | |
| ロケット基地 | Rocket Base | | the Rocket Graveyard when it still worked | |
| サンタ・ピーク | Santa Peak | | | |
| サンタ・ピーク村 | Santa Peak | | | |
| ニードルロック | Needle Rock | | | |
| 第二フリーザ | Freezer No. 2 | | | |
| 海鳴 | Seasong | | one word for cape, cave, kelp and soup | Uminari |
| 海鳴りコンブ/海鳴コンブ/海鳴ワカメ | Seasong kelp | | the everyday name of Bewitching Kelp | kombu |
| ハンターオフィス | Hunter's Office | | | Hunter Office |
| メモリーセンター | Memory Center | | saving | |
| トランクルーム | Trunk Room | | storage | |
| 満タンサービス | Fill-Up Service | | | |
| 満タン | Fill-Up/full/fill up/filled up | | | |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 大破壊 | Great Destruction | | | Great Cataclysm |
| 賞金首/賞金クビ | bounty/bounties/Outlaw/Outlaws | | speech: "bounty"; menus: "Outlaw" | |
| 賞金稼ぎ | bounty hunter/bounty hunters | | | |
| ミュート | Mute/Mutes | | mutant people | |
| ミュート族 | Mutes/Mute | | | |
| クラン・デアボリカ | Clan Diabolica | | her own name for them | |
| デアボラ一家 | Diabola Gang | | what everyone calls them; she hates it | Diabola Family |
| バロック団 | Baroque Gang | | children | |
| 疾風のジェシィ | Jesse the Gale | | | |
| 妖炎のイングリッド | Ingrid the Witchfire | | | |
| 神の手のクリフ | Cliff of the Godly Hands | | | |
| 白い牙 | White Fang | | | |
| エターナル・ファング | Eternal Fang | | | |
| 崇高な使命 | noble mission | | | |
| 伝説のハッカー | legendary hacker | | | |
| 無敵産業 | Invincible Industries | | | |
| 神話コーポレーション | Shinwa Corporation | | | |
| サウザンド・イヴ | Thousand Eve | | how 1000-Eve is read | |
| 零九式 | Type 09 | | | |
| 安全神話 | Safety Myth | | | |
| 砂ザメ/スナザメ | sand shark | | | |
| Ｃ－ユニット/Ｃユニット | C-Unit | | | C Unit, C-unit |
| シャシー/シャーシ | Chassis | | | |
| エンジン | Engine | | | |
| 主砲 | Main Gun | | | |
| 副砲 | Sub Gun | | | |
| Ｓ－Ｅ | S-E | | special equipment | SE |
| 特殊砲弾 | special shell/special shells/special ammo | | | |
| 修理キット | Repair Kit | | | |
| グラビタイト | Gravitite | | | |
| グラビトン | Graviton | | | |
| レンタルタンク | rental tank | | | |
| 用心棒 | bodyguard/guard/bouncer | | | |
| ノア・シード | Noah Seed | | | |
| ノア・システム | Noah System | | | |
| ソルジャー | Soldier | | class | |
| ハンター | Hunter | | class | |
| メカニック | Mechanic | | class | |
| ハッカー | Hacker | | class | |
| トレーダー | Trader | | | |
| なまりたけ | Leadshroom | | grows on tanks | |
| 伝説のターバン | legendary turban | | | |
| 金のターバン | Golden Turban | | | |
| 鉄くず | scrap/scrap metal | | | |

## Decisions from earlier batches

These bind as well (the table is checked, the list is for reading):

| JP | EN | Reading | Notes | |
|---|---|---|---|---|
| ハイテク海女 | high-tech diver | | Tsunade's trade: she dives for old machines | |
| 群知能 | swarm intelligence | | | |
| ごうつくババァ | greedy old bat | | Zaza | |
| バトルパソコン | Battle Computer | | skill | |

- `がんばれ` as an answer to Tsunade: "Do your best!" (she repeats it). `やめる` in choices: "Never mind" when it answers a person, "Cancel" in a menu-like list (lift floors, inn rooms, vehicle menus). `またね` in choices: "See you".
- The hero is "Hunter" with a capital wherever the Japanese has ハンター. `ハンターさん` is "Mr. Hunter"; job words never take -san. `用心棒` is "bodyguard".
- `チビッコハンター`: "itty-bitty Hunter" (Fang says it, Meg repeats it).
- `設計図`: "blueprint", never "plans". The unnamed cook is "chef" when Fang speaks to him, not "boss".
- Inn rooms: Pine, Bamboo, Plum, Crane, Sparrow, Phoenix, Iron and Steel Room. `洗車`: "car wash". `気功マッサージ`: "qigong massage".
- Tsunade often says her own name for "I", as the Japanese does.
- Jesse calls Swamba "it". The dog in Dog Territory is "he".
- Battle lines never say "you".
- Dish names: `厳選` "Choice", `絶妙` "Fine", `極上` "Finest". Parts with `改`: "Custom".
