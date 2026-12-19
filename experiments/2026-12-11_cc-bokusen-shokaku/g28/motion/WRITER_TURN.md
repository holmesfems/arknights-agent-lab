# 右の檻に近づく挟潮・来の位置と神経損傷　2026-12-16

CHAIN_WINDOW.md と CAGE_WINDOW.md の続き。既定設定を維持。Goal未達。

## 固定入力の回帰

tile→tile-onceで失敗に転じる4件は全てice。5a3001は119.55秒、6aabd9とe6bf1dは119.66秒の右檻解除で檻がない。800116は142.98秒に石の配置マスが使えない。tile-lockでも同じ4件。後者1件の上流の理由は未確定。

5a3001のログでは、跳躍を保留しないとトラゴーディアの通常攻撃が変わる。挟潮・来の1体に入る神経損傷が、96.23秒に77.62の1回から94.93〜98.13秒に計232.86の3回になる。114.63秒に右檻が生成されるのは同じ。115.30秒の反撃で累積935.56→1090.80の差が生じ、後者は攻撃前に爆発、麻痺で中断。前者は115.33秒に檻が壊れ115.43秒に再生成。後者は117.50秒に檻が壊れ、119.03秒の爆発は隣のマスに移る。これはシミュレーション上の分岐。実機で同じ個体が捕捉されたとは確定していない。

## 映像の横位置

D02で計測範囲を検討し、A05、D03、A04、C01、F01、G01にも同条件を適用。既存の反復検証群。固定38件とは分け、not_before入力を使用。writer_turn.pyで109.8〜112.5秒の橙色バーを観測。手前の1本と後続の重なった1本を同時に分離できた画像だけを採用。各63〜67画像、合計453画像。バーの左端+42px、上端−41pxを既存の射影で盤面に変換。重なったバーの左端は中央の個体のものと仮定して、横位置順の先頭2体を照合。個体番号には依存しない。基準点±5pxの感度をJSONに併記。1px未満の精度を保証する測定ではない。

|direct- 以下|横位置MAE マス|間隔MAE マス|水色バー初出現の差 中央値F|再出現を予測 /7|
|---|---:|---:|---:|---:|
|tile|0.2309|0.3534|既存記録で検出3件のみ|0|
|soldier-area|0.2245|0.3154|−0.52|0|
|soldier-contact|0.0353|0.0189|−8.52|0|
|body-stamp|0.0213|0.0189|−8.52|0|

負値は予測が早い。横位置と間隔の誤差は録画ごとに絶対値を平均し7件を等重みで集計。水色バーはcage_v2.jsonの観測を使用。HPバーが見えない原因には全快、破壊、遮蔽などがあり、再出現だけで再生成は確定できない。

## 次に切り分ける点

D02の113.30秒は、body-stampで挟潮・来の残距離7.086、右の浪裏玄跳7.443。soldier-areaでは7.394、7.323で優先順位が逆転する。挟潮・来の損傷は835.26で、113.50秒に直撃なら+227.80で爆発。周囲なら+151.87で987.13にとどまり、113.77秒の継続損傷で爆発。魚の最初の攻撃は113.87秒と114.13秒に分かれる。録画のバー初出現は114.152秒。横位置誤差の小さいモデルで右の魚の経路、残距離、範囲判定と実際の攻撃先を次に検証。録画の時刻は戦闘処理に使わない。

## 範囲対象確定の独立試験

従来の範囲判定では同一攻撃中に檻が敵を移動させると、次の対象の距離判定が変わり得る。新しいsnap-tile、snap-body、snap-once、snap-areaはそれぞれtile、body-stamp、tile-once、soldier-areaを基に命中時の対象を先に列挙。詳細ログでnerve_areaを出力し比較GUIで対象を確認できる。合成テストでは中心移動時の対象集合が列挙順で変わらなくなった。全38件の各チャートで4組とも共通成立区間の全サンプルとbenchmarkの個別metricsは一致。この変更で今回の差は解消しない。既定への採用は保留した。

## 再現

実験ディレクトリで実行。turn127.jsonがなければ再計測。cage_window.pyは入力の計測ファイルを再保存するためコピーを使用する。

~~~powershell
python -B -X utf8 g28/motion/writer_turn.py turn127.json turn127-report.json direct-tile direct-soldier-area direct-soldier-contact direct-body-stamp
Copy-Item g28/motion/cage_v2.json cage127-copy.json
python -B -X utf8 g28/motion/cage_window.py cage127-copy.json cage127-report.json direct-body-stamp direct-soldier-contact direct-soldier-area
foreach ($m in 'tile','tile-once','body-stamp','soldier-area','snap-tile','snap-once','snap-body','snap-area') {
  python -B -X utf8 g28/motion/benchmark.py "direct-$m" "$m-benchmark.json"
  python -B -X utf8 g28/motion/prefix.py "direct-$m" "$m-prefix.json"
}
python -B -X utf8 -m unittest discover -s g28/motion
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/test_fish_return.py
~~~

196+9+5テスト成功。git diff --checkの対象は追跡済みファイル。
