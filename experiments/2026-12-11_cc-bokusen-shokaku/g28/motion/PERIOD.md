# イネスS2の攻速と発射周期

2026-12-16。いずれも検証用。通常起動、--apk-motion、direct-ines の計算は維持した。標的消失で発射できなければ再攻撃可能、スタンなど発射前中断は周期を残す。発射後の失中では周期を戻さない。これはユーザー確認仕様。

## 比較方法

direct-ines は今回分の攻速を加算してから次の攻撃時刻を求める。今回の3候補ではS2装備時の通常・スキル両方で、攻撃開始時の加算前の攻速を採用。攻速スタックの内部更新自体は従来通りで、命中時加算という仕様を確定したものではない。direct-carry は従来通り端数を繰り越す。direct-interval は開始時刻と周期を30Hz単位で切り上げ、direct-nearest は開始時刻を切り上げて周期を四捨五入。いずれも仮説。弾速10はAPK値、前隙・斬撃の条件は INES.md に従う。

ines_cadence.py は READY.md の not_before で録画9本の3回目の発動を比較する。録画のHUDで一時停止を除去し、操作ログ間のゲーム時刻に変換。イネス付近で青成分220超かつ赤成分180超の画素数が300を超え、前後0.31秒で最大になる時刻を採用。領域と閾値はA05を見て決めた観測専用の設定。A05を独立評価とは扱わない。画像番号と画素数は carry-ines_cadence.json に保存。C01、F01、G01を含む8本で18ピーク。A01は途中に38Fの間隔があり17ピーク。欠落の疑いがあるため順序対応の集計から除外。全候補の先頭18発と対応させて144点と136区間を比較。余分な19発目は発数で別評価。スキル中に開始し終了後に発射した分も含む。

|候補|予測発数/本|ピークと発射の差 中央/P90 F|周期差 中央/P90 F|固定入力成立|撃破数MAE|DP MAE|
|---|---:|---:|---:|---:|---:|---:|
|direct-ines|19|13.11 / 16.21|0.99 / 2.02|26/38|0.15057|0.82323|
|direct-carry|19|4.66 / 5.51|0.05 / 1.67|26/38|0.15211|0.86691|
|direct-interval|18|1.86 / 4.60|0.05 / 1.97|25/38|0.15622|0.85046|
|direct-nearest|19|4.19 / 5.47|0.02 / 1.31|25/38|0.15108|0.88643|

発光ピークには表示遅延、別の攻撃との重なり、ポーズの前後での欠測がある。A05はマントラ配置で時刻原点が0.104秒戻る。最初のピークは全案とも予測発射より4.6F遅い。切り上げ案では最後は3.9F早く、途中で誤差の符号が逆転する。ピークの差は内部発射・着弾の精度目標を判定する値には使えない。

## 回帰

固定38チャートのMAEはエラー後を含む診断用1946点。全案で入力が成立している共通1646点での撃破数/DP絶対誤差合計は表の順に159/1310、162/1380、164/1372、161/1410。holdout 186点は11/213、11/206、11/191、10/218。ice 436点では71/314、73/360、73/452、73/370。全体への採用は見送る。38本の計測合計は33.68、38.82、35.58、36.04秒。並行実行の負荷差があり速度の優劣は未確定。

dp-period.json は固定入力で新たに失敗した2本の発射時DP獲得記録。ice_9cde06… は切り上げで発動別11/19/15から11/18/13に低下し、140.17秒の石配置でDP不足。ice_bb9fbe… は四捨五入で11/19/15から11/19/13に低下し、138.46秒の石配置でDP不足。配置時刻を補正していない。発射可能な標的がいる時間、S2終了直前の未発射分、発動中のDP表示の実測を優先して調べる必要がある。F01では10体目がdirect-inesの96.37秒から切り上げで100秒まで遅れる。発光の一致だけでは拘束や撃破の改善を保証できない。

## 再現

実験ディレクトリで実行。アーカイブ中の split は direct-ines を指す。replay.py では --apk-motion に --carry-motion、--interval-motion、--nearest-motion のいずれかを追加。全119テスト成功。

~~~powershell
$d = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
python -B -X utf8 g28/motion/ines_cadence.py "$d/carry-ines_cadence.json"
foreach ($m in 'ines','carry','interval','nearest') {
  python -B -X utf8 g28/motion/benchmark.py "direct-$m" "$d/$m.json"
  python -B -X utf8 g28/motion/prefix.py "direct-$m" "$d/$m-prefix.json"
}
python -B -X utf8 g28/motion/recount.py "$d/ines.json" "$d/carry.json" "$d/interval.json" "$d/nearest.json"
python -B -X utf8 g28/motion/paired_motion.py "$d/paired.json" "$d/ines-prefix.json" "$d/carry-prefix.json" "$d/interval-prefix.json" "$d/nearest-prefix.json"
python -B -X utf8 -m unittest discover -s g28/motion
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/test_fish_return.py
~~~
