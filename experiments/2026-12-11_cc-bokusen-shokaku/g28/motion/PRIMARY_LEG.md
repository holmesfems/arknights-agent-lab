# マントラS3の跳躍起点と右側の檻

2026-12-16。OPENING_ORDER.md の続き。検証用の候補を追加し既定を維持。全体目標は未達。

## 判断を変えた観測

water12・1・2の順。ice_5a30・6aab・e6bfの操作記録と動画の更新時刻差は0.10、0.08、0.08秒。操作と対応する再生区間・HUDを確認。8fps録画でゲーム内108.03〜113.75秒を通常再生コマで等分した。1コマ約3.75F、停止境界、HUD表示の遅延や操作時計の誤差もある。数字の変化は14と15の数字部分の輝度を両端各5コマの中央値と比較し各3連続で確定。動画の座標、時刻、個体番号は測定だけに使用。

|録画|15体目コマ|推定秒|選択コマ|実機の檻|解放入力秒|
|---|---:|---:|---:|---|---:|
|water12|1415|110.144|1522|HP 2/2、BLK 8|119.55|
|water1|1418|110.641|1528|HP 2/2、BLK 6|119.66|
|water2|1412|110.064|1526|HP 2/2、BLK 8|119.66|

選択画面は目視。BLKは画面の値であり捕捉人数と同一とは限らない。シミュレーションでは捕捉に要するブロック数の合計と比較。解放操作の直前まで同じ入力を再生した。実際の選択から解放入力までの時間差が残る。

water12の上段では2580、重なった2983・3281、最後に2838の赤数字が出て敵影が消える。water1では約109.5秒にも3281を確認。発生源と個別ダメージの対応は推定。マントラの麻痺中断、神経損傷爆発、余剰麻痺の跳躍が重なる。tileの予測では上段へのダメージが110.267秒の麻痺中断後も約4583不足。上段に残る敵が後続の攻撃対象になり、右側への攻撃も変わる。

## 比較仮説と根拠

AstesiaBotのマントラS3特化3（skchr_mantra_3）の攻撃力倍率1.85、跳躍1回、発動間隔1.5秒を確認。相手不在時に起点へ命中するかは説明から確定できない。片道0.1秒は従来の暫定値。APKで単体発動を確認したわけではない。

battle.py の chain_policy=primary は発動時に他の対象がいない場合も起点への1段目だけを予約し、間隔を消費。新規対象への遅延転送なし。元の配置・スキル発動ごとに予約を区別する既存のキューを使用。相手がいる場合は2段を維持。既定の相手出現待ちとはキューの有効期間も異なる。詳細イベントは trace_motion 有効時のみ。単体発動に架空の2段目を描画しない。

water12のtileでは108.03秒にクヒツムから抜山への跳躍、108.133秒にクヒツム撃破、108.233秒に抜山の神経損傷爆発。そのとき近距離の相手が消えている。tile-primaryではさらに108.333、109.833秒に抜山への起点ダメージが発生。110.267秒に麻痺中断で撃破。後の3281はwater12の映像では識別できず、同時に別の敵への単体発動もある。正しいダメージ内訳を証明しない。

## 結果

順にtile、imprint-nerve、local-exposeを基準とし、それぞれに単体発動候補を追加。direct- 接頭辞を省略。15体目の絶対誤差中央値は3本。檻は解放直前にHPとBLKの両方が一致した件数。

|設定|15体目 誤差F|予測HP / BLK（3本共通）|檻一致|既存38件成立|共通1614点 撃破 / DP / 枠の絶対誤差合計|
|---|---:|---|---:|---:|---|
|tile|278.68|2 / 8|2|25|125 / 554 / 42|
|tile-primary|6.09|1 / 7|0|24|106 / 574 / 42|
|imprint-nerve|230.68|消滅|0|24|179 / 550 / 42|
|nerve-primary|6.09|2 / 8|2|25|126 / 570 / 42|
|local-expose|278.68|消滅|0|19|155 / 793 / 40|
|local-primary|9.32|1 / 2|0|25|116 / 545 / 40|

imprint-nerveのwater12で右檻は114.30秒に生成、114.67秒に魚の攻撃、115秒に挟潮・来の弾で消失し、118.5秒に左隣で捕捉。tileでは115.33秒に壊れても115.43秒に再生成、119.03秒に新規捕捉で更新。生存だけでは挙動を判別できない。

38件のtrial.validは勝利数と異なる。local-expose→local-primaryで入力不成立14→9、敗北6→5、時間切れ18→24、勝利0のまま。共通点の撃破数誤差は16件改善、1件悪化（silver_35）。DPは10件改善、悪化なし。tileとの比較では撃破数7件とDP5件が悪化。旧版との比較に使った全1946点は入力不成立後も含むためprimary133.jsonのfullに分離。新規の独立評価ではない。

G3の既存78件3251点は各親と追加候補で撃破・DP・枠の誤差合計に変化なし。別の7録画の条件付き入力でlocal-exposeとlocal-primaryの右檻のバー変化が5F以内の件数は共に出現7/7、消失7/7、再出現6/7、再消失4/4。nerve-primaryでは再出現を再現できず。右檻の解放時の状態と両立する説明が必要。

water12の117秒まで、30Hz、詳細ログ無効、初回除外4回の実行時間中央値。tile 381→380ms、imprint-nerve 376→375ms、local-expose 377→376ms。少数試行。探索全体での保証ではない。

## 再現

実験ディレクトリから実行。ZIP内のJSONは再集計用。新規測定には空の出力先にg3-131-inputs.jsonだけをコピーする。primary_score.pyは保存されていないG3結果を再生する。旧版の封印は今回の戦闘コード差分を検出する。元の検証ファイルは維持。

~~~powershell
$d = "g28/motion"
$o = "primary-results"
python -B -X utf8 $d/cage_release.py $o/release.json
python -B -X utf8 $d/primary_panel.py 12 direct-tile-primary $o/water12.html
$modes = "tile","imprint-nerve","local-expose","tile-primary","nerve-primary","local-primary"
foreach ($m in $modes) {
  python -B -X utf8 $d/benchmark.py "direct-$m" "$o/$m-benchmark.json"
  python -B -X utf8 $d/prefix.py "direct-$m" "$o/$m-prefix.json"
}
python -B -X utf8 $d/primary_score.py $o $o/score.json
Copy-Item $d/cage_v2.json $o/marks.json
$names = $modes | ForEach-Object { "direct-$_" }
python -B -X utf8 $d/cage_window.py $o/marks.json $o/edges.json @names
python -B -X utf8 -m unittest discover -s g28/motion
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/test_fish_return.py
~~~

222+9+5件通過。3本の再測定JSONはSHA256一致。比較HTMLは模擬DOMで初期コマ1415、全ボタン、全46画像のシークを検査。実ブラウザでは未確認。
