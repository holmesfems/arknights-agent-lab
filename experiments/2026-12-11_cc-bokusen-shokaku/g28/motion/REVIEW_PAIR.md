# 録画比較 D02 / A04

review_pair.py で direct-local-bounce-transition と direct-resource を同じ not_before の条件付き操作で再生。半身幅を使う実験は不採用。HTML と frames 以下の録画画像は同じ親ディレクトリに置く。操作時刻の同期は motion_clock のまま。モデル切替は秒数を維持する。左右キーで1F、スペースで再生と停止。

実験ディレクトリから既存の録画を使って再生成する。出力先に同名HTMLがあると停止する。

~~~powershell
$env:PYTHONPATH='g28/ranged'
python -B -X utf8 g28/motion/review_pair.py $out D02
python -B -X utf8 g28/motion/review_pair.py $out A04
python -B -X utf8 g28/motion/clock_steps.py "$out/clock_steps.json"
~~~

140秒までのindex.jsonlでenemiesがある操作行ごとに、game_t以下の最後の描画フレームのkillsをenemies[0]と比較。同時刻の異なる操作も含み、独立した試行ではない。従来→検証モデル。D02は一致73→70/85、絶対差合計12→17、敗北142.767→151.100秒。A04は一致73→83/86、絶対差合計14→3、敗北140.867→141.000秒。両録画とも81.933秒は予測8体。D02の最初の不一致は双方98.42秒で従来は1体少なく検証モデルは1体多い。A04は98.26→119.44秒。撃破数が同じ場合も個体やHP差がありうる。

## 時計の評価

clock_steps.py でines_againから各録画窓までの gauge_s と直前の game_t の差分を積算。観測側のみで経過時間を比較し、操作や戦闘には適用していない。対象38件中、録画の索引と該当操作がそろう17本。終了エフェクトが明瞭な11本では12秒からの絶対差中央値8.58→0.79F。初弾を検出した11本の誤差中央値/P90は従来のlocal-bounceでログ基準3.99/5.99F、経過基準12.04/13.61F。local-bounce-transitionでは7.01/9.02F、1.04/2.61F。前回の9本以外で検出できた3本も経過基準で12.48/12.67→1.48/1.67F。ここでの比較元はGUIのdirect-resourceとは異なる。未検出は成功に含めず、S2開始時刻を基準とした区間内の評価に限る。全体での精度改善や未調整チャートでの無回帰は未確認。

