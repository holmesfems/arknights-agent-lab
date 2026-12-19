# HPバーから測った中央の標的切替

2026-12-16。画像はG3A05の録画4508コマ目、推定81.941秒付近。シミュレータの表示時刻は81.933秒。比較基準は画像と同じdirect-resource。既定モードを変えていない。

## 見つかった差

イネスとウァンは既存ログでもこの時点で抜山#13に照準を合わせている。ウァンは71.833秒、イネスは71.933秒に#6から#13へ移る。#13の番号札は重なりを避けて左へ移動するので、#6に向かうように見える。実機で両者がどちらを狙ったかをHPだけから個別に特定することはできない。

クロージャS2は2体を狙い、予測は80.0秒に#13と#6、81.0秒に#13と#14。#14への初命中は81.5667秒。実機の原寸動画では4508コマ目の橙色の幅が上から84pxと38px。4538コマ目の82.9403秒で84px、84px、38pxとなる。短い方はほとんど変化せず、新たに長いバーが増える。初命中でバーが表示されると仮定すると第2標的の切替が約41F早い。

## 比較用モード

- direct-loopは大陸版MuMuの前後Spineで一致したSkill_2_Beginの10Fを発動後に確保。Skill_2_LoopのOnAttackは12F。後者は現行の0.4秒と一致し加算は一度のみ。初回選択まで待つこと自体は仮説。
- direct-loop-pullはさらにCYCLE.mdの引き寄せ後の経路長再計算。direct-loop-roundはさらに開始モーションの起点を最寄りのゲームフレームに丸める。G3A05では81.30秒に#6の残り4.06227マスと#14の4.07147マスを比較する。G3A04は#14が4.06187となり順位が逆転。
- direct-rankはこの3変更に加え、味方の攻撃開始時の標的順位に直前の完了済みフレームの残距離を使う。射程、可視性、ブロックは現在値。直前値のない敵は現在値を使う。direct-rank-baseは最後の順位変更だけを適用。ゲームの更新順は未確認。戦闘ロジックは録画番号や出現個体、特定秒数で分岐しない。

## 比較方法と限界

hp_switch.pyはG3A03〜05とCYCLE.mdの9試行で中央通路のHP色領域を原寸1600×900から抽出。短いバー1本に加え、長いバーが1本、2本と増え、元フレームで3コマ連続した先頭を観測値にした。録画分析専用の領域と色条件。約67秒以降に初被弾する抜山とクヒツムを順番に対応させる。時刻は表示遅延とポーズ前後の時計推定を含む。遮蔽、別個体の誤検出、HP1px未満の変化に注意。発射元や全標的の正解ラベルには使えない。9試行はnot_beforeによる条件付き再生。12本は類似操作の反復で、順位の仮説を検討したため独立な盲検ではない。

|候補|2本目の中央値 / P90 F|3本目の中央値 / P90 F|5F以内 / 24|固定38本 撃破数MAE|DP MAE|
|---|---:|---:|---:|---:|---:|
|resource|9.09 / 10.10|40.20 / 41.49|0|0.15879|0.52364|
|rank-base|9.09 / 10.10|40.20 / 41.49|0|0.15005|0.52261|
|loop|1.89 / 3.08|30.20 / 31.49|12|0.15673|0.52364|
|loop-pull|0.92 / 2.91|30.20 / 31.49|12|0.15468|0.63052|
|loop-round|0.89 / 1.91|2.15 / 32.11|21|0.15416|0.63052|
|rank|0.89 / 1.91|1.75 / 2.77|24|0.15365|0.62795|

rankは全24点の中央値0.945F、P90 2.77F。G3A05の#14初被弾は82.8667秒、実機の表示より2.21F早い。HP出現と初被弾の対応だけの結果。固定1946点は操作エラー後の診断を含み入力成立は全案25/38。共通の入力成立中1626点でresource→rankの撃破数・DP・配置枠の絶対誤差合計は160/562/55→157/571/59。holdout共通177点は8/72/0→6/72/2。rank-baseは全群155/562/55、holdout 5/72/0。仮説の組合せにDPと配置枠の回帰があり既定化を見送る。G3A05の117.99秒までログなし交互6回の中央値は旧版0.340秒、resource 0.362秒、loop 0.363秒、rank 0.371秒。Goal未達。今後は引き寄せの位置のばらつきと、檻消失後に短いHPバーが動き始める時刻を検証する。

## GUIと再現

実機HP幅をオンにすると録画の橙色の連続部分を囲む。2本目、3本目の出現に移動できる。予測は照準線を現在位置に向け、番号札も前隙中は黄、飛行中は水色で強調。rankingログは選択時の候補残距離。Nodeの模擬描画で4508と4538への移動、表示値、3877枚の参照を確認。ブラウザのfile URL操作制限で外観は未確認。

実験ディレクトリからMUMU.mdの環境で実行。出力先$dはリポジトリ外。GUIは既存のローカル画像を参照する。

~~~powershell
$ms='resource','rank-base','loop','loop-pull','loop-round','rank'
$modes=$ms | ForEach-Object { "direct-$_" }
foreach ($g in 'g3','panels') {
  python -B -X utf8 g28/motion/hp_switch.py "$d/hp-$g.json" $g @modes
}
python -B -X utf8 g28/motion/hp_report.py "$d/hp-g3.json" "$d/hp-panels.json"
foreach ($m in $ms) {
  python -B -X utf8 g28/motion/benchmark.py "direct-$m" "$d/$m-benchmark.json"
  python -B -X utf8 g28/motion/prefix.py "direct-$m" "$d/$m-prefix.json"
}
$files=$ms | ForEach-Object { "$d/$_-prefix.json" }
python -B -X utf8 g28/motion/paired_motion.py "$d/paired-rank.json" @files
python -B -X utf8 g28/motion/recount.py (Get-ChildItem "$d/*-benchmark.json").FullName
python -B -X utf8 g28/motion/viewer.py g28/ranged/calibrated/A05.json G3A05 117.99 direct-rank "$d/hp.html" "$d/hp-g3.json"
python -B -X utf8 -m unittest discover -s g28/motion
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/test_fish_return.py
~~~

