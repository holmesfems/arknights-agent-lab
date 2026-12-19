# g28 複数仮説の同時適用　2026-12-16

全適用は互換性のある候補を重ねた direct-body-stamp。相互排他的な仮説や棄却済み設定は含めない。既定変更なし。Goal未達。

## 38チャートの固定入力

4設定すべてで操作不成立または終了より前に観測できた同じ1,606点。絶対誤差の合計を表示。小さいほどよい。入力成立は別途 benchmark の trial.valid で判定。全点の値は終了後等も含む既存の1,946点で、連鎖の影響を含む。

|設定|入力成立|撃破数|DP|配置枠|全点撃破数MAE|全点DP MAE|
|---|---:|---:|---:|---:|---:|---:|
|old|20/38|144|1367|44|0.18140|0.88849|
|direct-tile|25/38|122|554|42|0.13720|0.51131|
|direct-open-stamp|19/38|156|619|42|0.27903|0.75026|
|direct-body-stamp|19/38|155|780|42|0.27133|0.88592|

全適用とtileのチャート単位の誤差は、撃破数が改善2、同じ15、悪化21。DPは改善0、同じ24、悪化14。holdout 4件186点では旧版、tile、open-stamp、body-stampの順で撃破数10、11、14、13、DPは224、78、78、78。繰り返し比較済みの群なので未知入力の精度は未証明。発射・着弾のフレーム誤差は別指標。

## 原因の切り分け

open-stampからbody-stampで変更したのは通常味方のマスとの接触に使う敵半径。追加リソースの半身幅をブロックに使うことは仮説。撃破数の合計は1改善するが、DPが11件で悪化し、残りは同じ。ice 8件のDP誤差増加126が全体の増加161の約78%を占める。

water8 の予測ログでは、open-stamp→body-stampで上段の抜山へのブロック開始82.23→81.80秒、麻痺による初回中断82.80→82.37秒、次の中断と撃破88.10→87.20秒。イネスS2の攻撃DPは14→12。90.62秒の残高は録画13に対し11→9。tileは16回で残高13だが、78.37秒には既に+2の差があり終点での一致だけでは攻撃数を確定できない。body-stampで最初の入力不成立は119.68秒の石。ice_800116、ice_bb9fbeも同じ順序で117.88秒に石のDP不足。敵全体のdynamic_speed有効化は3件とも108.03秒のスキル発動が成立せず。

water8.mp4 と gemini_review_out/telemetry/water8_telemetry_v2.csv の est_game_t を使用。約89.81〜90.03秒に11→12撃破の表示変化。上段にはその後も敵影が残る。約81秒には右上の敵影も消えている。累積撃破順と個体の対応は未確定。8fps、推定時計と停止区間、重なったエフェクトに注意。次は上段と右上のHPバーの消失順、中央の檻解放、拘束対象を先に検証する。

## 再集計

実験ディレクトリの既存環境で実行。添付のJSONを使う場合は最後の2行のみ。joint_error の各行は群、指標、観測点数、旧版と引数順の絶対誤差合計、最後の設定が各比較元より改善・悪化した件数。

~~~powershell
foreach ($m in 'tile','open-stamp','body-stamp') {
  python -B -X utf8 g28/motion/prefix.py "direct-$m" "$m-prefix.json"
  python -B -X utf8 g28/motion/benchmark.py "direct-$m" "$m-benchmark.json"
}
python -B -X utf8 g28/motion/benchmark.py old original123-benchmark.json
python -B -X utf8 g28/motion/joint_error.py tile-prefix.json open-stamp-prefix.json body-stamp-prefix.json
python -B -X utf8 g28/motion/recount.py original123-benchmark.json tile-benchmark.json open-stamp-benchmark.json body-stamp-benchmark.json
~~~

ZIP展開先で再集計するときは最後の2行から g28/motion/ を外す。
