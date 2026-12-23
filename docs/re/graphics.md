# Graphics: formats and the Japanese-lettering survey

## Formats

**verified** (1,913 pictures and 4,908 textures decode; maps and menus match the game's screens). `tools/nitro.py` renders 2D files,
`tools/nitrotex.py` model textures, `tools/gfxsheets.py` makes contact sheets.

- Standard Nitro files, uncompressed: NCGR (tiled) or NCBR (linear) tiles, NCLR palettes, NSCR screens, NCER cells, NSBMD
  models. Where both NCGR and NCBR exist they hold the same picture, except `/combat/effect/eff01`, whose NCGR is a stub.
  ARM9 names the one it loads.
- OBJ mapping 0 is 2D (32 tiles a row); 0x10, 0x100010, 0x200010, 0x300010 are 1D with 32, 64, 128, 256-byte steps.
- NSCR maps wider than 256 px are stored in blocks of 32x32 tiles, narrower at the right and bottom edges.
- Map layers `x_1`, `x_2`, `x_3` share `x.NCLR`, layer 1 on top. `x_200`... are alternative screens for layer 2. Map
  sprites use `x_obj.NCLR`.

## Survey: every picture with Japanese lettering

Method: every 2D file and model texture rendered and looked at on contact sheets (UI by the main session, maps, objects, battle
art and textures by six read-only reviewers, hidden map layers included). "State" is from the file names in ARM9. Normal and pressed copies
are one row. All rows are to be redrawn in English unless the last column says otherwise.

Second pass (2026-12-24, after the phase-6 review found `cmd_obj01` missing): every 2D group outside this list was drawn again, cell by
cell, and looked at, except `/map/dungeon`, `/map/char` and `/map/tank` (the six reviewers' part). That found `file_obj01`. The rest is
English, digits or pictures; 22 groups hold no tiles of their own (a palette, cell or screen file only).

### Menus and battle

| Resource | Screen | Japanese | State |
|---|---|---|---|
| `/system/title/title_d_obj` | title, lower screen | 冒険をはじめる, ファイルを消す (normal, pressed) | loaded |
| `/system/title/title_u` | title, upper screen | メタルサーガ badges, 鋼の季節 plate | loaded |
| `/system/name/nme_obj01` | name entry | かな カナ 英数 漢字 小 ゛ ゜ tabs (English: Hira Kata ABC, and abc instead of 漢字: D18), はい いいえ (normal, pressed); cells 3 and 4, a letter's slot, are redrawn 8 px wide | loaded |
| `/map/dungeon/sys_obj01` | field menu | はい いいえ どうぐ そうび とくぎ つよさ せんれき のりおり ヘルプ (normal, greyed), 所持金 x3 | loaded |
| `/map/world/sys_obj01` | world map menu | same set as `/map/dungeon/sys_obj01` | loaded |
| `/minigame/mg_bang/sys_obj01` | shooting minigame menu | same set as `/map/dungeon/sys_obj01` | loaded |
| `/combat/sys/cmd/btl_obj01` | battle commands | はい いいえ こうげき のる おりる とくぎ どうぐ ぼうぎょ ほうだん にげる ぶきを変える, ミス tag | loaded (NCBR) |
| `/combat/sys/btl_obj01` | older copy of the battle commands | はい いいえ こうげき のる おりる とくぎ どうぐ ぼうぎょ ほうだん にげる | not loaded: leave |
| `/system/status/sts_obj02` | status, character ailments | どく ひえ もえ さん らん ねる まひ しに | loaded |
| `/system/status/sts_obj03` | status, vehicle ailments; the game blinks an icon of this file and never draws the words | 自走不能 けむ さん もえ ひえ | loaded |
| `/system/cmd/cmd_obj01` | every list menu: status, equipment, bag, vehicle, shops | せいとん いれかえ (cells 38, 39), つよさ そうび とくぎ どうぐ ほうだん ぶき とくしゅ (52 to 58) | loaded |
| `/system/cmd/file_obj01` | file select | クリア badge on a finished file (cells 13, 20; story flag 0) | loaded |
| `/system/cmd/tnk_shp` | tank shop | 所持金 | loaded |
| `/system/vendor/obj/jihanki_obj01` | vending machine | 売切, 当たり, 所持金 | loaded |
| `/jukebox/jukebox_bg02` | jukebox | もどる | loaded |
| `/jukebox/jukebox_obj01` | jukebox | もどる | loaded |
| `/poster/pos_03` | wanted posters | 済 stamp | loaded |

### Computers

| Resource | Screen | Japanese | State |
|---|---|---|---|
| `/system/computer/com_s_door` | door control | 扉開閉制御, 扉開, 扉閉, (C)2006 神話 | loaded |
| `/system/computer/com_s_hor` | hologram control | 立体映像制御, 景色, 人物, 怪物, 神話 | loaded |
| `/system/computer/com_s_hor_obj` | hologram control | 切 入 全 鳥 獣 虫 花 | loaded |
| `/system/computer/com_s_rift` | lift control | 昇降機制御, 神話 | loaded |
| `/system/computer/com_s_rift_obj` | lift control | 地下一階 地下二階 地下三階 地下四階 | loaded |
| `/system/computer/com_s_lift` | copy of `com_s_rift` | 昇降機制御, 神話 | not loaded: leave |
| `/system/computer/com_s_lift_obj` | copy of `com_s_rift_obj` | 地下一階 地下二階 地下三階 地下四階 | not loaded: leave |
| `/system/computer/input_device_obj` | computer input | ハッキング button | loaded |

### Minigames

| Resource | Screen | Japanese | State |
|---|---|---|---|
| `/minigame/mg_bang/mg_bang01` | shooting game | 撃破 (Point), 残り弾数 | loaded |
| `/minigame/mg_bang/mg_bang04` | shooting game logo | 戦車でバンバン | loaded |
| `/minigame/mg_slot/mg_slot01` | slot machine, upper | ハンター☆スロット logo | loaded |
| `/minigame/mg_slot/mg_slot02` | slot machine, lower | ハンター☆スロット logo, やめる | loaded |
| `/minigame/mg_slot/mg_slot04` | slot machine | やめる | loaded |

### Opening, event screens and credits

`bst_NNd` screens are loaded through the name pattern `system/bs/bst_%02d%d.`

| Resource | Screen | Japanese | State |
|---|---|---|---|
| `/system/bs/bst_103` | opening credit | Story 宮岡 寛 | loaded |
| `/system/bs/bst_104` | opening credit | Artwork 今井修司 | loaded |
| `/system/bs/bst_105` | opening credit | Music 門倉 聡 | loaded |
| `/system/bs/bst_106` | opening logo | メタルサーガ, 鋼の季節 | loaded |
| `/system/bs/bst_107` | opening text | 21世紀初頭‥‥ / 深刻な環境破壊から / 地球を救うため、人類は / 超巨大電子頭脳"ノア"を / 完成させた。 | loaded |
| `/system/bs/bst_108` | opening text | だが、ノアは突如、 / 人類に対して反乱を起こす。 | loaded |
| `/system/bs/bst_109` | opening text | それが伝説の"大破壊"の / 始まりだった。 / わずか10年のうちに / 人類の文明は崩壊し、 / 地上は不気味なモンスターや / 無人殺戮兵器のうろつく / 地獄と化した‥‥ (last line cut; goes on in `bst_270`) | loaded |
| `/system/bs/bst_270` | opening text | lower half of 地獄と化した‥‥ | loaded |
| `/system/bs/bst_271` | caption | その翌日‥‥ | loaded |
| `/system/bs/bst_272` | title loop, 4 frames | メタルサーガ, 鋼の季節 | loaded |
| `/system/bs/bst_260` | password screen | hint ソクラテスの大好物 | loaded |
| `/system/bs/bst_261` | password, 1 of 7 | わ + hint | loaded |
| `/system/bs/bst_262` | password, 2 of 7 | わん + hint | loaded |
| `/system/bs/bst_263` | password, 3 of 7 | わんわ + hint | loaded |
| `/system/bs/bst_264` | password, 4 of 7 | わんわん + hint | loaded |
| `/system/bs/bst_265` | password, 5 of 7 | わんわんグ + hint | loaded |
| `/system/bs/bst_266` | password, 6 of 7 | わんわんグル + hint | loaded |
| `/system/bs/bst_267` | password, 7 of 7 | わんわんグルメ + hint | loaded |
| `/system/bs/bst_268` | password accepted | hint, lower half only | loaded |
| `/ending/ending00` | staff roll | エグゼクティブプロデューサー 吉成隆杜; プロデューサー 永嶋克規; 企画・ゲームデザイン 宮岡寛 | loaded |
| `/ending/ending01` | staff roll | ディレクター 田内智樹; 原画／プロダクションデザイン 今井修司; 音楽 (cut) | loaded |
| `/ending/ending02` | staff roll | 音楽 門倉聡 園部祐輔; ラインプロデューサー 樋口浩路 宮田大輔; プログラム (cut) | loaded |
| `/ending/ending03` | staff roll | プログラム 5 names; グラフィックデザイン 山岸悟史 | loaded |
| `/ending/ending04` | staff roll | graphic design, 11 names | loaded |
| `/ending/ending05` | staff roll | 2 names; スクリプト 前田晃 黒川智紀; デバッグ | loaded |
| `/ending/ending06` | staff roll | 新島有香; DTPデザイン 高岡冊; WEBデザイン 松村慎也 | loaded |
| `/ending/ending07` | staff roll | 宣伝・広報 5 names; 営業 | loaded |
| `/ending/ending08` | staff roll | 6 names; スペシャルサンクス 市崎裕康 | loaded |
| `/ending/ending09` | staff roll | 4 names; 株式会社サクセス, 有限会社クレアテック, 有限会社パパイヤ電池開発, next (cut) | loaded |
| `/ending/ending10` | staff roll | 株式会社モバイル＆ゲームスタジオ, 株式会社IMJエンタテインメント, 株式会社六面堂, 有限会社光遊社 | loaded |

The staff roll is one tall picture cut every 256 px: lines cross the cuts, so redraw it whole and cut it again. Read the names from zoomed
pictures at redraw time; the ones here are a first reading.

### Battle and map art

| Resource | Screen | Japanese | State |
|---|---|---|---|
| `/combat/mon/m080` | enemy truck | 男の花道 on its side | loaded |
| `/combat/mon/m081` | same truck, other colours | 男の花道 | loaded |
| `/combat/bg/btl_bg00` | battle mock-up | あああああ, レオーニ, ポチ, どく | not loaded: leave |

### Lettering-like marks that no one can read (kept as they are)

Wall calligraphy (about 5 px tall) and torn posters in `/map/dungeon/*_exobj`, signposts in `d12ohro_obj`, subway wall signs and train plates in
`t04sabu01`, a light-box sign in `t04sabu00`, a scoreboard in `t00suto05`, the green "digital rain" of `d17last04`-`08`, vending-machine item
labels in `/system/vendor/model`. No character can be made out even enlarged.

## Limits

- Not a tour: text drawn as pictures was found by rendering files, not by playing. Phase 2's scene states are the first
  chance to see each row on its real screen; add any missed row here.
- About 40 map layers with almost no detail (9 colours or fewer) that lie under other layers were not opened one by one.
- Large vehicle textures (128 px and up) were read at sheet size only. Some battle sprites were checked in false colour because their
  palette is picked by code.
- Already English: MENU, BACK, OK, INN, Welcome, WANTED, THE END, the `com_v_*` screens ("DNA Baio Control").
