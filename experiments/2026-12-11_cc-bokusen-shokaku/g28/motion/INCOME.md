# イネスS2のDP獲得とスキル終了

2026-12-16。通常起動と従来の候補は維持。今回の候補はすべて比較用。既定変更とGoal達成の判断は保留。

## 検証方法

攻撃数とDP獲得数は異なる。発射後に標的を失った場合、発射数には含める。direct-income ではこのときDPが増えない。撃破時刻や録画から得た数値はシミュレータの補正に使っていない。

9本の録画を30Hzのゲーム時計で比較。A05、A01、A03、D03がvalidation、A04、D02がdevelopment、C01、F01、G01がholdout。A05は観測法の検討にも利用。既存の群分けを保持したが、同じ編成と操作の反復が含まれ、完全に未知のチャートへの汎化は保証できない。比較にはREADY.mdのnot_beforeを使用。固定38本は入力を変更せず別集計した。

ines_income.py は1600×900録画から既存HUD認識で数字を読み、1桁負数のマイナス記号を判定。DPゲージが90画素超短くなった箇所を自然回復として数える。対象区間専用の観測器で、桁数や画面サイズの異なる動画には未対応。HUDは表示遅延やフレーム欠落を含む。操作時の一時停止はcounter_wave.windowで除外。

- 初回S2はopening_income.pyで計測。開始11または12、終了0、支出37、ウァン配置還付8、自然回復2、クロージャの定期回復7または6。残差は9本とも9DP。還付率40%と30秒で15回の定期回復は既存battle_ops.jsonに基づく。クロージャの発動から2秒ごとの予定時刻周辺で増加を確認。A01とD03は最初の定期回復が観測開始時点の残高に含まれると推定。複数の収入の帰属は推定を含む。
- 2回目は他の継続収入がない区間。9本とも残高−4から5、支出2と11、自然回復4。差し引き18DP。支出と画面の減少量が一致しない場合は集計を中止。自然回復にはゲージリセットから0.15秒以内の最も近い増加を割り当てた。同時増加のどちらが先かは識別できない。
- 3回目の発光ピークはPERIOD.md参照。ピークはDP加算時刻とは別の指標。

## モデル比較

direct-inesの3D追尾、弾速10、通常と斬撃の選択はINES.mdを参照。攻速と周期の仮説はPERIOD.mdに記載。direct-nearestをベースに、direct-expiryではスキル終了時に残っていた前隙を中断し周期を維持。飛行中の弾は継続。direct-incomeではさらにS2のDP加算を有効な着弾時に変更。標的消失で発射失敗ならクールタイムなし、スタン等の中断と発射後の失中では維持するユーザー確認仕様を継承。スキル終了が中断を起こすか、DPが実際に着弾時かは仮説。

|候補|初回DP|2回目DP|固定入力成立/38|撃破数MAE|DP MAE|共通点の撃破数/DP絶対誤差合計|
|---|---:|---:|---:|---:|---:|---:|
|direct-ines|11|19|26|0.15057|0.82323|159 / 1310|
|direct-hit（inesの着弾加算のみ）|11|19|26|0.15057|0.80216|159 / 1266|
|direct-nearest|11|19|25|0.15108|0.88643|161 / 1410|
|direct-hit-nearest（nearestの着弾加算のみ）|10|19|26|0.15108|0.89311|161 / 1376|
|direct-expiry|10|18|24|0.15313|0.82682|164 / 1259|
|direct-income|9|18|25|0.15313|0.43577|164 / 632|

初回と2回目の値は各9本で同数。A05は19.867秒発射の標的が20秒に消失、24.467秒に前隙中断。2回目も58.467秒で中断。実機の個々の消失や中断は映像で確定していない。入力不成立後を含む診断用1946点のMAEと、全候補で入力成立中の共通1646点を区別する。共通のholdout 186点ではdirect-inesからdirect-incomeで撃破数誤差合計11→11、DP誤差213→78。secondaryのDPは131→135と悪化。固定38本の処理時間合計33.68秒→40.87秒は異なる並行負荷での参考値。strict_outcomeはTIMEOUT 24→23、INVALID 8→9、DEFEAT 6→6、勝利0。trial.validとは別指標。

## 時刻の誤差と限界

2回目のDP上昇と予測DP加算を先頭から順番に対応。各録画18点、余分な加算は回数で評価。絶対差の中央値/P90はdirect-ines 16.39/26.68F、direct-expiry 7.97/14.67F、direct-income 1.77/7.67F。direct-incomeのholdout 54点は1.68/7.66F。敵個体の同定や着弾の直接観測ではなく、内部の発射・着弾誤差目標を達成した証拠には使えない。

16回目から差が拡大。A05ではマゼラン配置後にログ時計の基準が56.93から57.193に変わる。income_clock.py で全録画のgauge_sによる原点変更を除いた場合の感度を別計算すると1.40/2.99F、holdout 1.30/2.59F。補正前を主結果とする。ゲーム入力やGUIの時計には適用していない。

## 重大な回帰と原因候補

ice_bb9fbe54a9f96ae0_1797070359599964100 で138.46秒の石配置がDP不足。direct-inesでは成立。初めてのDP差は12.50秒で実機12、両案13。78.37秒の時点ですでに撃破数は8対9。85.64秒で11対11に戻った後、direct-incomeでは88.111秒にマントラが抜山を撃破し、88.133秒にイネスが標的消失で発射失敗。88.78秒の実機撃破数11に対し予測12。90.66秒までに実機DPは7→13、予測8→10。イネスはこの間未発射。敵が早く倒れたことによる収入減が候補だが、実機の標的IDと別の収入源は未確定。マントラの攻撃対象、ダメージ、残HP、イネスの再照準可能範囲を優先して確認する。後続の石配置を直接補正しない。

## 再現手順

実験ディレクトリで実行。比較GUIのG3A05は別試行。NodeでJS実行と3877枚の録画参照を確認。実ブラウザでの描画確認は未実施。アーカイブ内のsplitはdirect-ines。全123テスト成功。

~~~powershell
$d = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
python -B -X utf8 g28/motion/opening_income.py "$d/opening-income.json"
python -B -X utf8 g28/motion/income_controls.py "$d/income-controls.json"
python -B -X utf8 g28/motion/ines_income.py "$d/income-ines_income.json"
python -B -X utf8 g28/motion/income_clock.py "$d/income-ines_income.json" "$d/income-clock.json"
$names = 'ines','hit','nearest','hit-nearest','expiry','income'
foreach ($m in $names) {
  python -B -X utf8 g28/motion/benchmark.py "direct-$m" "$d/$m-benchmark.json"
  python -B -X utf8 g28/motion/prefix.py "direct-$m" "$d/$m-prefix.json"
}
$bench = $names | ForEach-Object { "$d/$_-benchmark.json" }
$prefix = $names | ForEach-Object { "$d/$_-prefix.json" }
python -B -X utf8 g28/motion/recount.py @bench
python -B -X utf8 g28/motion/paired_motion.py "$d/paired-income.json" @prefix
python -B -X utf8 g28/motion/viewer.py g28/ranged/calibrated/A05.json G3A05 117.99 direct-income "$d/income.html"
python -B -X utf8 -m unittest discover -s g28/motion
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/test_fish_return.py
~~~

replay.pyの --apk-motion --income-motion で候補を使用。比較用に --expiry-motion、--hit-motion、--hit-nearest-motion も個別に指定可能。
