# マントラS3の発射時刻　2026-12-16

## 観測と仮説

APK char_4204_mantra/Modes/S3/Body/Attack の _waitForAttackEvent は1、_animKey はAttack、_preDelay は0、_maxAnimScale は1、_projectileKey は projectile_chr_mantra_s3。対応する弾速は18。発射イベントの時刻はこの値だけでは確定できない。

D02とG3A05の2本を調整用に使用。スキル入力から1.6秒周期で区切り、各周期内でシアンの発光を最初に確認した時刻を記録。各録画の中央値を求め、その中央値を丸めて21Fを得た。mantra_phase.json はこの録画推定値である。S2の_preDelay 0.7秒とは別の根拠。攻撃者の周囲の明るい領域を抽出し、画面上の同時発射は1回と数える。発射時点の内部イベント、対象の確定時刻、SP回復の時刻は直接観測できない。

direct-contactを基準に、direct-mantraでは毎回のS3前隙を攻速補正前21Fとする。direct-mantra-startでは発動から初回の索敵までを9F、各攻撃の前隙を従来の12Fとする。どちらも通常弾速15、S2弾速10、S3弾速18、既存の攻撃間隔と3D追尾を維持。通常起動と --apk-motion 単独は変更なし。発動時のみ待つ仮説では初回の目標決定が遅れる。連射を続ける録画では区別が難しく、待機を挟む攻撃や標的消失の検証が必要。

## 発射タイミング

絶対誤差中央値 / P90、単位F。重複対応を避けるため周期ごとに予測と発光を対応させる。113.55秒まで。G3系は既存キャッシュ、他は元動画を入力ログに同期。発光開始と実際の発射の差、録画時計、停止・再開、他のエフェクトの重なりがある。

|対象|発光数|contact|mantra|mantra-start|
|---|---:|---:|---:|---:|
|調整 D02・G3A05|23|9.000 / 12.003|2.013 / 4.308|2.013 / 4.308|
|評価 D03・G3A03・G3A04・G01|45|8.997 / 11.999|1.995 / 5.996|1.986 / 5.996|

評価用の発光45回は全て対応、G3A04で予測が1回多い。4録画のうち発射数一致は3本で変更なし。追加の1回は画面選択と重なっている可能性がある。P90の5F目標には未達。4本は今回の値の推定には使用していないが、過去に他の仮説を検証しており独立した全編盲検ではない。

別のA05・C01・F01では実機の準備完了後の入力に対して、シミュレータのSP不足がそれぞれ0.14、0.11、0.01。予測を強制続行せず除外した。録画上の発動を起点とした光学的な比較だけでは34発の中央値 / P90が12F仮説で8.790 / 10.737、21F仮説で1.034 / 4.002。G3A05とA05は別録画。

## 命中と回帰

G3A05の110.9665秒の2方向への同時発射は予測が11F早かったが、両候補とも約2F早いところまで改善。direct-mantraの着弾差は近距離−13.99→−4.99F、遠距離−14.00→−5.99F。飛行は目視区間より3〜4F短い。G3A05の既存9組の絶対誤差中央値 / P90は発射1.66 / 12.59F、着弾2.34 / 12.59F。最大の発射差はクロージャ通常の63.353秒付近で、発射と着弾がともに12.59F早い。

38チャートでcontact、mantra、mantra-startは全て操作成立25件。3モデルの間で各チャートの成立判定、最初の入力エラー、勝敗区分、初回侵入時刻は変わらない。侵入時の残HP等には差がある。oldを含む共通1645点で、撃破数 / DP絶対誤差合計はoldの164 / 1391に対し3モデルは155 / 1320。未調整186点はoldが10 / 224、3モデルは10 / 213。今回の発射差の縮小だけではステージ全体の改善を主張できない。

## 再現

実験ディレクトリの既存環境で実行。指定フォルダ内にm-*.jsonがある場合は抽出済み画素数を利用する。新規フォルダなら動画とG3キャッシュから再計測する。--fitで調整用2本だけを再計測可能。GUIはローカルの録画画像を参照する。

~~~powershell
$d = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
python -B -X utf8 g28/motion/mantra_phase.py "$d"
foreach ($m in 'direct-contact','direct-mantra','direct-mantra-start') {
  python -B -X utf8 g28/motion/benchmark.py $m "$d/$m.json"
  python -B -X utf8 g28/motion/recount.py "$d/$m.json"
  python -B -X utf8 g28/motion/prefix.py $m "$d/$m-prefix.json"
}
python -B -X utf8 g28/motion/paired_motion.py "$d/paired.json" "$d/direct-contact-prefix.json" "$d/direct-mantra-prefix.json" "$d/direct-mantra-start-prefix.json"
python -B -X utf8 g28/motion/viewer.py g28/ranged/calibrated/A05.json G3A05 117.99 direct-mantra "$d/mantra.html"
python -B -X utf8 -m unittest discover -s g28/motion
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/test_fish_return.py
~~~

replay.py の --apk-motion --mantra-motion または --apk-motion --mantra-start を使う。テスト76+9+5件合格。GUIはNodeで発射区間の描画処理と録画キャッシュ参照を確認した。
