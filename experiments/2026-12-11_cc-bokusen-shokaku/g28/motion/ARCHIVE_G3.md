# 墨染めの書閣　G3録画の追加検証

2026-12-16。既定の戦闘処理は変更していない。WATER_ENTRY.md と併読。全体目標は未達。

## 比較条件

old は比較用旧モデル。direct-tile はマス単位のブロックを使う比較候補。direct-water-expose はこれに魚の8F待機、檻回復、水影の入場・被弾・新規照準制限等を追加。direct-local-expose は折り返し移動・接触判定、石の優先度、神経損傷処理など別の候補群もまとめた実験設定。後者を「全部入り」と呼ぶ。排他的な仮説すべての同時適用はできない。水影Start 30F、AttackのOnAttack 9FはAPK由来。待機、無敵、照準、移動等の解釈には仮説を含む。構成は modes.configure を参照。比較から個々の変更の因果は特定できない。

G3A15〜116の単独フォルダで102、113を除く100件を対象に、事前に操作・ログとソースのSHA256および映像用10件を保存。動画そのもののハッシュは含まない。初版で不成立時の指標が空のため停止し、partial_metrics参照と追記ファイル許容を修正した第2版で再実行。入力の再生成はSHA256一致。映像10件は名前のハッシュ順で選定。イネス以外の映像評価は追加の探索的分析。

初期状態から trago_again まで（上限120秒）。操作エラー、未対応ジェスチャーで打ち切り。82件が指定操作まで、12件が記録エラー、3件が未対応、1件が記録末、短い2件を除外。98件は時刻込みの操作列が異なる。過去参照が判明した65、89、104、115、116を除く93件のうち指定操作まで記録された78件を主に比較。中央リセット1回マゼラン上47件、2回上27件、2回右4件。近縁の操作が多く、完全な未使用や独立性を保証できない。

## 同時刻比較

同一時刻では最後の操作後のHUDのみ採用。全モデルが停止前に観測できた共通時刻だけで絶対誤差を加算。成立は対象区間での入力受理。勝敗とは別であり全区間の漏れ・生存・勝敗は判定できない。

|固定時刻 78件 3163点|成立|撃破数|DP|配置枠|実行時間中央値 ms|
|---|---:|---:|---:|---:|---:|
|old|21|166|2698|0|246|
|direct-tile|28|136|689|0|279|
|direct-water-expose|28|136|689|0|280|
|direct-local-expose|26|56|789|14|280|

時間は途中停止を含むため等長の速度比較ではない。tileでSP不足49、DP不足1。local-exposeでSP不足50、配置枠または対象不適合2。全98件3832点の撃破数・DP・枠の誤差合計はold 185/3244/0、tile 154/827/0、local-expose 67/916/14。

記録されたスキル準備待ちを許す補助評価では入力時刻を下限、元の待機期限を上限とした。SPや録画時刻は補正していない。評価期限は末尾操作時刻まで。78件3328点で成立はold 63、tileとwater-expose 77、local-expose 74。各絶対誤差合計は263/2811/0、222/739/0、129/839/21。固定時刻と採点点数が異なる。

既存38件1946点は終了後も含む別集計。tile→local-exposeで撃破数MAE 0.13720→0.17318、DP MAE 0.51131→0.77852、配置枠一致1889→1829、成立25→19。既定採用は保留。

## 30F/sの映像比較

|10録画|old|direct-tile と direct-water-expose|direct-local-expose|
|---|---:|---:|---:|
|イネス発射の絶対誤差 中央値 / P90 F|8.39 / 13.41|2.35 / 4.40|4.05 / 7.11|
|発射比較数 / 観測116|113|113|106|
|予測発射数 / 回数一致録画|114 / 6|114 / 6|107 / 1|
|トラゴーディア着弾領域一致 / 30|24|24|29|
|領域一致時の着弾 中央値 / P90 F|11.91 / 12.80|2.91 / 3.80|2.91 / 3.80|
|HUD 2→3 絶対誤差 中央値 / P90 F|28.80 / 30.09|43.80 / 45.09|3.40 / 4.29|

イネス12〜26秒は従来の発射の視覚指標と連射内順序を使用。38.9〜43.5秒は紫の発光から手前と上段の2領域を判別。内部標的IDの正解率ではない。発光開始、描画、ポーズを除いた時計の推定に少なくとも1〜2F程度の不確かさがあり、厳密な上限は不明。中央値2F以内は未達。比較可能な母数も変わる。

初撃は82、79、93、76、112、103で手前、36、96、22、44で上段。2、3発目は全て上段。tileは全て上段。local-exposeは96の初撃のみ不一致。G3A82の3体目は録画39.590秒、tile 38.133秒、local-expose 39.733秒。手前の敵が早く倒れると次の攻撃は上段に切り替わる。前の攻撃での神経損傷蓄積、移動と接触順を要検証。初撃の弾速だけでこの差は説明できない。これがステージ最初の乖離とは断定しない。

集計上は操戈等の召喚物をbattle.pyと同じ条件で撃破数から除外。元素ダメージで倒すと術ダメージが残らないので、最終版はimpactを使用。contact.json は上段のみの途中集計で、最終値は131e-target.jsonを参照。録画由来の座標と時刻は検証専用。

## 再現

実験ディレクトリから既存の録画、HUDテンプレート、Python環境で実行。新しい空の出力ディレクトリを指定する。保存済み第2版を検証する場合はfreezeの代わりにg3-131b-seal.jsonをseal.jsonに置く。

~~~powershell
$d = "g28/motion"
$o = "archive-results"
New-Item -ItemType Directory $o
python -B -X utf8 $d/archive_g3.py freeze $o/seal.json
python -B -X utf8 $d/archive_g3.py inputs $o/seal.json $o/inputs.json
python -B -X utf8 $d/archive_g3.py visual $o/seal.json $o/visual.json
foreach ($m in "old","direct-tile","direct-water-expose","direct-local-expose") {
    python -B -X utf8 $d/archive_g3.py $m $o/seal.json "$o/fixed-$m.json"
    python -B -X utf8 $d/archive_wait.py $m $o/inputs.json "$o/wait-$m.json"
}
foreach ($p in "fixed","wait") {
    python -B -X utf8 $d/archive_scores.py "$o/$p-" $o/inputs.json $o/seal.json $o/visual.json "$o/$p-scores.json"
}
python -B -X utf8 $d/archive_contact.py $o/inputs.json $o/seal.json $o/contact.json
python -B -X utf8 $d/archive_target.py $o/inputs.json $o/contact.json $o/131e-target.json
python -B -X utf8 $d/archive_panel.py $o/inputs.json $o/131e-target.json G3A82 $o
python -B -X utf8 -m unittest discover -s g28/motion
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/test_fish_return.py
~~~

テスト215+9+5件通過。比較HTMLはNodeの模擬DOMで初期録画2450コマ、マーカーボタン、表示区間のシークを確認。実ブラウザでの操作確認は未実施。

