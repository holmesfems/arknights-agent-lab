# 印字と潜行の検証　日本版「墨染めの書閣」870

対象はこのステージの固定出現表と契約。実機を操作しない。[battle_stage.py](battle_stage.py) は [lab_routes.py](lab_routes.py) の地形と [seven_stage.py](seven_stage.py) の連結・経路計算を使う。入力プランの `stage` 辞書で [battle_stage.json](battle_stage.json) と RULES の印字条件を上書きできる。個体別の実測撃破時刻・実測DP・実測位置は受け取らない。

## 魚を追跡する

一例として、下の短い実験は他の敵・攻撃・印字を除いた対照実験。ID30の出現条件を使う。最初の列が `stage` の内容。時刻は30 Hzでの計算。四捨五入、進入方向、フレーム境界で約1フレームずれる。

|条件|初回潜行|浮上|出口|
|---|---|---|---|
|{}|141.53 (4,3)|157.53 (3,0)|160.87|
|{"glyphs":[{"pos":[3,1],"value":"Fortune"}]}|141.53 (4,3)|164秒までなし|164秒までなし|
|上と同じ財に "swim_rule":"surface" を追加|141.53 (4,3)|153.53 (3,1)|158.53|

```python
from battle_stage import DATA, Stage
for cfg in ({}, {"glyphs":[{"pos":[3,1],"value":"Fortune"}]},
            {"glyphs":[{"pos":[3,1],"value":"Fortune"}],"swim_rule":"surface"}):
    stage = Stage(cfg)
    e = dict(DATA["spawns"][30], id=30)
    e["name"] = DATA["enemies"][e["enemy"]]["name"]
    stage.start(e)
    for k in range(1, 901):
        t = e["t"] + k/30
        if stage.move(e, t, 1/30, 1):
            print("exit", t)
            break
    print(stage.events)
```

既定の `reachable` では文字のあるマスを泳いで通過できず、次の経由点までの経路も文字で遮断されると現在地で次の4秒を待つ。中央の陸路は (3,1) に集中するため、その1文字の影響が (4,3) の段階から現れ得る。これが今回の主要な仕様仮説。占有字枠の経路コスト1000を安全閾値外とみなした。閾値の実値は未確認。`surface` は前回LABのように移動先の文字で浮上する仮説で、他の魚のいるマスへは跳べない。日本語・中国語の記述は既定の方を支持するが、同じ記録の156秒の侵入魚がどれかをこの対照だけでは決められない。

同様にID34を152秒から追うと通常歩行だけなら163.67、(6,0) 空きで潜行すると165.20、そこに山が残っていれば迂回して185.53付近（中央の字枠が空いたままの条件）。いずれも155.9より後。ID30や34を固定する描画・時刻補正はない。複数個体の競合、印字時にその区域にいた抜山、書刀で変更した文字、餉事の到達、制御効果を含めた場合は `battle.simulate` の `stage_events` と `frames[].stage` を調べる。目印は dive、swim、swim_wait、surface、stamp、print、write、wall、steal、extract。stage_events の id は出現順の番号。追加個体の番号は分岐によってずれる。

## APIと実装範囲

- `Stage(options)` を試行ごとに作る。`start(e)` に id・name・route・t を持つ敵辞書を渡す。route は JP 経路番号か同形の経路辞書。`move(e,t,dt,factor)` は時刻 t まで dt 秒進める。factor は地図係数を含まない速度比。ブロック時は0。真なら到達。`exit(e)` が餉事のDPと追加出現を返す。見えない転送・泳ぎの間も move が必要。
- 毎ステップ `tick(t,enemies,allies)` に生存中の敵・味方の列を渡し、返値の damage、stun、retreat、spawn、dp、absorb を戦闘側で反映。操戈の強化値は直接更新する。味方は name と pos、任意の suppresses を使う。操戈と強化先には atk、defense、res が必要。state() は字枠、山、次の印字、保持文字を返す。
- `device(pos,glyph,t)` は Knife による抽出、Highland・Fortune・Camp の再配置の成否。所持1文字、取出し待ち1秒、設置後0.5秒、魚の書刀免疫、刀使用時の上下左右の退場を反映。DPと味方の占有は呼び手が検査。山発生時に地上経路を更新し、撤去時に上の味方を退場させる。
- 印字20秒開始、以後40秒。味方1000、敵・中立3000の確定ダメージ、抜山は20%を仮定。0.3秒後の生存味方と抜山で連結領域の効果を抑止。魚の隠れ中は確定ダメージの対象外。強制浮上で再潜行禁止40秒とスタン10秒に契約のレジストを仮定した5秒。通常浮上の再潜行禁止は1秒。`fish_stun`、`print_lock`、`redive`、`swim_seconds`、`swim`、`ally_suppresses` 等で比較できる。
- 操戈は兵ごと2体を0.3秒間隔で生成、0.8以内の地上敵に最初の操戈の攻撃30%・防御100%・術耐性100%を3回まで付加して消滅。挟潮・来は最初の空き字枠に兵を書く。雲中墨賊・蝕は1秒ごとに字を探し、3.5秒後に回収、5秒後に速度40%へ。餉事は防衛地点に到達した時だけ+5と経路20相当の追加魚1体。
- 近似は4近傍最短路とマス境界判定、方向転換、山による再探索、同時発生順序、印字と盗みの判定位相、味方・召喚物の抑止資格、魚の変化モーションと抵抗時間。到達不能な左下 (0,5) の餉事は unreachable を記録し、穴への転落演出を省略。山で完全封鎖される場合は高コスト経路で通過を許す近似。敵固有の通過アニメーション、山上の特殊配置と各種強制退場の全例、穴への経路、斜めの経路短縮、押し合い、回避・ランダムなオフセットは未検証。隠れた魚はそのマスを予約し、同時進入は更新順。対象の ID による特別扱いはない。
- `python -X utf8 -m unittest test_bstage -v` で57体の無干渉到達時刻と旧モデルの一致、ブロック・減速、競合、印字、強制浮上、山の迂回、書刀、盗み、追加出現・吸収を検査。これは実装の回帰試験。実機一致率は別途記録との比較が必要。

## 資料と版差　2026-12-13 JST

- [日本版JPステージ](https://github.com/ArknightsAssets/ArknightsGamedata/blob/master/jp/gamedata/levels/obt/crisis/v2/level_crisis_v2_05-01.json) のローカル控え tmp/cc/jp-stage.json、runes、enemyDbRefs、branches.cai_fish、extraRoutes[0] を照合。特に餉事の基礎+7は当ステージで+5に上書き。基本の兵1体は選択契約で2体。print_sp 38 と初期18から20秒、以降は実測の周期40を優先。選択した契約の根拠は [前回記録](seven.md) と [既存資産](LAB_SOURCES.md)。日本語 [アークナイツ備忘録](https://arknights-kouryaku.com/2026/12/12/ink-soaked-book-pavilion5/) は魚4秒、盗み3.5秒などの通常仕様の照合に使用。別の契約なので敵数や書刀で魚を除去できる条件は採用しない。
- PRTS中国語 [墨染书阁](https://prts.wiki/w/大炎_墨染书阁)、[合約一覧](https://prts.wiki/w/危机合约/涤墨作战/大炎_墨染书阁_任务地图)、[浪里玄条](https://prts.wiki/w/浪里玄条)、[字格](https://prts.wiki/w/字格)、[同じ印字機構のTA-9](https://prts.wiki/w/TA-9_气合)、[書刀](https://prts.wiki/w/书刀)、[山脊](https://prts.wiki/w/山脊)、[雲中墨賊](https://prts.wiki/w/云中墨贼·蚀)、[操戈](https://prts.wiki/w/操戈)。転移候補の規則、同距離時は字枠優先かつ左右下上、スタン・再潜行、盗み中の時間を参照。中国版の解析記事であり、当該日本版契約で同一という保証はない。
- 英語 [Terra Wiki Glyph](https://arknights.wiki.gg/wiki/Glyph) は最寄り防衛地点と山による経路変更、書刀の手持ち1枚の照合用。海外コミュニティの解説・未固定版。外部ソースのコードや画像の転用なし。再配布ライセンスが確定していないデータや本文を追加同梱せず、数値と動作仮説を独自実装。
