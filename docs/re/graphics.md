# Graphics-text survey (Phase 1)

Complete static survey across **100% of graphics assets** in `Tsubasa Chronicle (Japan).nds`:
- All **502** `graph/*.bgd` files (8bpp tiled backgrounds; 0/502 format mismatches; OCR + full visual inspection of all 82 UI/special files)
- All **986** composite OBJ sprites in `graph/objrom.pcg` (`obj_000..985`; 0 unused chunks; OCR + full visual inspection of all 986 sprites)
- All **embedded ARM9 graphics** (`0x0C3314..0x0E77BC` and `0x1A1868..0x1AE48C`; full visual inspection)
- All **713** 3D textures in `SWF_DATA/SWF_DATA.R00` (OCR + visual inspection of all text-bearing entries)

Per Decision **D5**, all titles, menus, banners, cards, name plates, and buttons are in scope for English redraw (and *Tsubasa: RESERVoir CHRoNiCLE* has an official English title logo).

---

## 1. NitroFS backgrounds (`graph/*.bgd`) (**verified**)

Format: 8-byte header `<HHHH` (`num_tiles, map_w, map_h, pal_colors`) + `num_tiles * 64` bytes 8bpp tiles + `map_w * map_h * 2` bytes NDS tilemap + `pal_colors * 2` bytes BGR555 palette.

| File | Screen / Use | Japanese text | Scope / Notes |
|---|---|---|---|
| `graph/#01.bgd` | Character card / eyecatch (Syaoran) | `ツバサクロニクル` logo | Translate (official EN logo) |
| `graph/#03.bgd` | Character card / eyecatch (Kurogane) | `ツバサクロニクル` logo | Translate (official EN logo) |
| `graph/#04.bgd` | Character card / eyecatch (Sakura) | `ツバサクロニクル` logo | Translate (official EN logo) |
| `graph/#05.bgd` | Character card / eyecatch (Fai) | `ツバサクロニクル` logo | Translate (official EN logo) |
| `graph/#06.bgd` | Character card / eyecatch (Mokona) | `ツバサクロニクル` logo | Translate (official EN logo) |
| `graph/btl_point_bg0.bgd` | Level-up / stat points BG (ref `0x020407C0`) | `Level`, `攻撃力`, `防御力`, `残りポイント` | Translate |
| `graph/mes_deck.bgd` | Deck edit warning popup (ref `0x02058158`) | `注意！ / デッキ内のカードの枚数が１６枚ありません。 / デッキ内のカードの枚数は１６枚になるようにしてください。` | Translate |
| `graph/mes_gomi.bgd` | Trash-bin warning popup (ref `0x02058004`) | `注意！ / ごみ箱にカードが入っています。 / このまま編集を終了すると、ごみ箱内のカードはなくなります。 / 編集を終了しますか？` | Translate |
| `graph/t_double01.bgd .. t_double04.bgd` | Battle tutorial (4 screens) | `決定` button baked into tutorial screenshot | Translate |
| `graph/t_hensyu01.bgd .. t_hensyu02.bgd` | Deck-edit tutorial (2 screens) | `バトル開始`, `デッキ編集` baked into tutorial screenshot | Translate |
| `graph/t_hensyu03.bgd .. t_hensyu06.bgd` | Deck-edit tutorial (4 screens) | `持ち物`, `デッキ`, `攻順`, `小狼`, `サクラ`, `桃矢`, `雪兎`, `編集終了` baked into tutorial screenshot | Translate |
| `graph/t_sitagamen05.bgd` | Bottom-screen battle tutorial (1 of 5; `01..04` have no text) | `決定` button baked into tutorial screenshot | Translate |
| `graph/t_tokusyu01.bgd .. t_tokusyu03.bgd` | Special-ability tutorial (3 screens) | `桃矢`, `クロウ国`, `攻撃力`, `防御力`, `発動条件`, `引いた時`, `特殊能力`, `HP20回復` baked into tutorial screenshot | Translate |
| `graph/b05_05.bgd` | Hanshin Republic okonomiyaki shop BG | Storefront sign `星月 / お好み焼き` | **Keep Japanese (diegetic scenery)** — background art |
| `graph/menubg.bgd`, `graph/config.bgd`, `graph/soundtest.bgd` | Unused developer debug menu assets | `テストモード`, `テキストパート`, `明るさ`, `サウンド・テスト`, etc. | **Unused** (0 xrefs in `arm9.bin`); skip |

---

## 2. Composite OBJ sprites (`graph/objrom.pcg`, descriptors at ARM9 `0x184C74`) (**verified**)

Each sprite `obj_NNN` is defined by an OAM descriptor in ARM9 `0x09DAD4..0x0C3313` (pointed to by `0x184C74[NNN]`), referencing 4bpp 128-byte chunks in `graph/objrom.pcg` (`0x0000..0x8876`) and 16-color BGR555 palettes at ARM9 `0x185BDC`.

### 2a. Title, logos, chapter header, and major menu buttons

| Sprite ID(s) | Japanese text | State variants / Notes |
|---|---|---|
| `obj_017` | `ちゃぷたー1` | Chapter banner (`144×32`) |
| `obj_135`, `obj_136` | `もどる` | Button (selected / unselected) |
| `obj_137`, `obj_138` | `終了` | Button (2 states) |
| `obj_139`, `obj_140` | `買う` | Shop Buy button (2 states) |
| `obj_141`, `obj_142` | `決定` | Confirm button (2 states) |
| `obj_143`, `obj_144` | `購入` | Purchase button (2 states) |
| `obj_145`, `obj_146` | `セーブ` | Save button (2 states) |
| `obj_147`, `obj_148` | `売る` | Sell button (2 states) |
| `obj_149`, `obj_150` | `やめる` | Cancel button (2 states) |
| `obj_151`, `obj_152` | `決定` | Small Confirm button (2 states) |
| `obj_166`, `obj_167` | `はじめから` | New Game button (2 states) |
| `obj_168`, `obj_169` | `ヘルプカード` | Help Card button (2 states) |
| `obj_170`, `obj_171` | `もらう` | Receive button (2 states) |
| `obj_172`, `obj_173` | `次へ` | Next button (2 states) |
| `obj_174`, `obj_175` | `再選択` | Reselect button (2 states) |
| `obj_176`, `obj_177` | `通信対戦` | Wireless Battle button (2 states) |
| `obj_178`, `obj_179` | `カードトレード` | Card Trade button (2 states) |
| `obj_180`, `obj_181` | `続ける` | Continue button (2 states) |
| `obj_182`, `obj_183`, `obj_184` | `つづきから` | Continue/Load button (3 states: normal/disabled/selected) |
| `obj_185`, `obj_187` | `ストーリーモード` | Title Story Mode banner (2 states) |
| `obj_186` | `通信モード` | Title Wireless Mode banner |
| `obj_192` | `注意！` | Warning header (New Game overwrite / popups) |
| `obj_195` | `©CLAMP・講談社/NHK・NEP / ©ARIKA / 開発：アリカ＆キャビア` | Title screen copyright |
| `obj_196` | `ツバサクロニクル` | Main title logo (official English logo: *Tsubasa: RESERVoir CHRoNiCLE*) |
| `obj_262`, `obj_263` | `決定` | Battle Confirm button (2 states) |

### 2b. Battle / deck / card-screen UI sprites

| Sprite ID(s) | Japanese text | Notes |
|---|---|---|
| `obj_283` | `カードを選択してください` | Battle/deck prompt strip |
| `obj_284` | `次へ` | Next strip |
| `obj_285` | `捨て札がありません` | No discard pile strip |
| `obj_286` | `デッキがありません` | No deck strip |
| `obj_287` | `WIN！！` | Battle win banner (fullwidth `！！` -> ASCII `WIN!!`) |
| `obj_288` | `LOSE。。。` | Battle lose banner (ideographic `。。。` -> ASCII `LOSE...`) |
| `obj_289` | `延長戦に入ります！` | Entering overtime strip |
| `obj_295`, `obj_296` | `バトル開始` | Start Battle button (2 states) |
| `obj_297`, `obj_298` | `デッキ編集` | Edit Deck button (2 states) |
| `obj_303`, `obj_304` | `編集終了` | Finish Editing button (2 states) |
| `obj_305`, `obj_306` | `決定` | Deck Confirm button (2 states) |
| `obj_315`, `obj_318` | `持ち物` | Inventory tab (selected / unselected) |
| `obj_316`, `obj_319` | `デッキ` | Deck tab (selected / unselected) |
| `obj_317`, `obj_320` | `ごみ箱` | Trash tab (selected / unselected) |
| `obj_321`, `obj_327` | `攻順` | Sort by ATK (2 states) |
| `obj_322`, `obj_328` | `防順` | Sort by DEF (2 states) |
| `obj_323`, `obj_329` | `LV順` | Sort by LV (2 states) |
| `obj_324`, `obj_330` | `国順` | Sort by World (2 states) |
| `obj_325`, `obj_331` | `名順` | Sort by Name (2 states) |
| `obj_326`, `obj_332` | `☆順` | Sort by Rarity (2 states) |
| `obj_337`, `obj_341` | `攻撃力` | Attack gauge label (small / wide) |
| `obj_338`, `obj_342` | `防御力` | Defense gauge label (small / wide) |
| `obj_519` | `ジャッジ` | Battle callout ("JUDGE") |
| `obj_520` | `Ｖカードマッチ` | Battle callout ("V-CARD MATCH") |
| `obj_532` | `ターン` | Turn callout ("TURN"; paired with `obj_522..531` digits and `obj_533..536` `st/nd/rd/th`) |
| `obj_549` | `攻撃力` | Battle buff popup ("ATK") |
| `obj_550` | `防御力` | Battle buff popup ("DEF") |
| `obj_554` | `回復` | Battle effect popup ("HEAL" / "RECOVER") |
| `obj_555` | `特殊能力 無効化` | Battle effect popup ("ABILITY NULLIFIED") |
| `obj_556` | `カード並び替え` | Battle effect popup ("SHUFFLE CARDS") |
| `obj_563` | `発動条件` | Card detail header ("TRIGGER") |
| `obj_564` | `特殊能力` | Card detail header ("ABILITY") |

### 2c. Character name plates (`obj_443 .. obj_508`, 66 sprites)

All 66 card/dialogue character name sprites (including small `obj_468` = `嵐`):
`obj_443` 小狼, `444` サクラ, `445` 桃矢, `446` 雪兎, `447` 藤隆, `448` サクラの父, `449` 女主人, `450` 遺跡調査員, `451` 国民, `452` 警備兵, `453` 飛王兵, `454` 黒鋼, `455` 知世, `456` 蘇摩, `457` 刺客, `458` 次元の魔女, `459` 四月一日, `460` マル, `461` モロ, `462` モコナ(白), `463` モコナ(黒), `464` ファイ, `465` チィ, `466` アシュラ王, `467` 空汰, `468` 嵐, `469` 笙悟, `470` 蟹夫, `471` 正義, `472` 蟹夫の手下, `473` 蟹夫の手下, `474` 親衛隊, `475` プリメーラ, `476` 炎の巧断, `477` 水の巧断, `478` 中華巧断, `479` 竜の巧断, `480` 甲殻巧断, `481` 風の巧断, `482` 翼竜巧断, `483` 声の巧断, `484` チュニャン, `485` タンバル, `486` ブルガル, `487` キィシム, `488` チェニャン, `489` 密偵衆, `490` 密偵衆, `491` 密偵衆, `492` おやじさん, `493` 秘術兵, `494` 町の勇士, `495` 兵士, `496` 怪物, `497` カイル, `498` グロサム, `499` エメロード姫, `500` 若者, `501` 町長, `502` 店主, `503` 女の子, `504` 母親, `505` 町の人, `506` 男の子, `507` 飛王, `508` 星火.

### 2d. World / Country name plates & chapter scroll banners

- **Small card/map world plates (`obj_509 .. obj_516`, 8 sprites):** `509` クロウ国, `510` ニホン国, `511` 日本, `512` セレス国, `513` ハンシン共和国, `514` ナユタヤ国, `515` ジェイド国, `516` ？？？.
- **Large chapter/world scroll banners (6 sprites):** `obj_658` クロウ国, `obj_720` ニホン国, `obj_730` セレス国, `obj_752` ハンシン共和国, `obj_847` ナユタヤ国, `obj_894` ジェイド国.

---

## 3. Embedded ARM9 wireless UI 4bpp buttons (`0x1A196C .. 0x1A6950`) (**verified**)

Used by the Wireless Mode subsystem (`0x02068000..0x02078000`). Stored as raw 4bpp OAM tile blocks (64×32 + optional 16×32 or 32×32 extension) directly in `arm9.bin`:

| ARM9 offset | Size | Palette offset | Japanese text |
|---|---:|---|---|
| `0x1A196C` | 1,536 B (96×32) | `0x1A18AC` | `ルームを作る` (Create Room) |
| `0x1A1F6C` | 1,536 B (96×32) | `0x1A18CC` | `ルームを探す` (Find Room) |
| `0x1A3550` | 1,024 B (64×32) | `0x1A2E54` | `決定` (Confirm) |
| `0x1A3950` | 1,280 B (80×32) | `0x1A2E14` | `もどる` (Back) |
| `0x1A3E50` | 1,280 B (80×32) | `0x1A2E74` | `終了` (End) |
| `0x1A4350` | 1,280 B (80×32) | `0x1A2E94` | `やめる` (Cancel) |
| `0x1A4850` | 1,280 B (80×32) | `0x1A2EB4` | `もらう` (Receive) |
| `0x1A4D50` | 1,280 B (80×32) | `0x18667C` | `再選択` (Reselect) |
| `0x1A5250` | 1,280 B (80×32) | `0x1A2F34` | `続ける` (Continue) |
| `0x1A5750` | 1,536 B (96×32) | `0x1A2DB4` | `通信対戦` (Wireless Battle) |
| `0x1A5D50` | 1,536 B (96×32) | `0x1A2DD4` | `カードトレード` (Card Trade) |
| `0x1A6350` | 1,536 B (96×32) | `0x1A2DF4` | `ヘルプカード` (Help Card) |

(Other embedded ARM9 graphics `0x0C5654..0x0E77BC`, `0x1A8D14`, `0x1A9314` = `"COMPLETE!!"` contain no Japanese text.)

---

## 4. 3D SWF animation textures (`SWF_DATA/SWF_DATA.R00`, index at ARM9 `0x1AA3F8`) (**verified**)

Format: 20-byte header (`<HHIHHHHHH`: `fmt, pal_sz, tex_sz, s_idx, t_idx, w, h, w2, h2`) + `pal_sz` BGR555 palette + `tex_sz` linear 4bpp pixels.

| Texture index(es) | Dimensions | Japanese text | Use / Notes |
|---|---|---|---|
| `swf_289 .. swf_291` | 32×32 each (×3) | `攻 撃 力` | Battle cut-in (`ATTACK_UP` / `ATTACK_DOWN`, paired with `swf_287..288` `UP`, `swf_319..322` `DOWN`) |
| `swf_292 .. swf_293` | 32×32 each (×2) | `防 御` (+ `291` `力`) | Battle cut-in (`DEFENSE_UP` / `DEFENSE_DOWN`) |
| `swf_294 .. swf_318` | 32×32 each (×25) | `・ 地 竜 陣 円 舞 天 魔 昇 龍 閃 破 魔 竜 王 刃 蟹 鍋 旋 回 動 落 喰 砲 台` | Character-by-character animated special attack names (e.g. `地竜陣`, `円舞`, `天魔昇龍閃`, `破魔竜王刃`, `蟹鍋`, `旋回`, `動/落/喰/砲台`) — note: check how SWF scripts `726..900` place/animate these tiles before redrawing in Phase 6 |
| `swf_325 .. swf_326` | 32×32 each (×2) | `回 復` | Battle cut-in (`HP 回復`, paired with `swf_323..324` `HP`) |
| `swf_327 .. swf_333` | 32×32 each (×7) | `特 殊 能 力 無 効 化` | Battle cut-in (`TOKU_NOU*`: Nullify Special Ability) |
| `swf_334 .. swf_340` | 32×32 each (×7) | `カ ー ド 並 び 替 え` | Battle cut-in (`TOKU_NOU*`: Rearrange Cards) |
| `swf_341 .. swf_344` | 32×32 each (×4) | `使 用 禁 止` | Battle cut-in (`TOKU_NOU*`: Disabled / Sealed) |
| `swf_375` | 128×32 | `ターン` | Battle turn cut-in (`BT_START*`, paired with `swf_365..374` digits and `swf_376..379` `st/nd/rd/th`) |
| `swf_725` | 256×96 (64×24 thumb; `0x3034` B) | `ツバサクロニクル` logo | Opening / ending SWF title logo |

Note: Entries `640..652` in `SWF_DATA.R00` are 13 unused C source files (`unsigned short swf_05060...`) accidentally archived at build time; no Japanese text.
