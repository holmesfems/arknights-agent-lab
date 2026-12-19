# 挟潮・来の発射光と術弾の飛行　2026-12-16

## 録画で判別できる区間

g28/ranged/measure.json の発光・被弾候補を固定したまま、弾が移動している区間を測った。bolt_track.py は手元と着弾先の閃光を始点・終点とし、960×540のキャッシュで前コマより赤と緑が増えた明るい領域を取り出す。両端を結ぶ線から8px以内、線分の12〜91%に入る候補の中心を射影。実機時計に対し線分上の進捗を直線回帰し、両端への外挿から発射時点と所要時間を求めた。各5コマ。画面上の弾の重心と当たり判定の違い、3D投影、発光の中心や残像、1〜2F程度の読み取り幅に注意。閾値を選んだ3本であり独立検証ではない。

|録画|発光→被弾表示 F|検出区間 発光後F|推定発射 発光後F|推定飛行 F|回帰残差 RMS px|
|---|---:|---:|---:|---:|---:|
|A03|11|6〜10|4.70|6.85|3.19|
|A04|12|7〜11|5.59|6.83|2.50|
|A05|12|7〜11|5.49|7.03|2.51|

従来の目視ラベルは発光から被弾表示までの時間。術弾の飛行自体は約7Fと整合する。APKの projectile_enemy_tjgsfj は _moveType=1、_speed=10、_delayToStart=0、_delayAfterReached=0.3、_delayToReachAfterHit=0。速度単位をマス毎秒とする仮説を維持。0.3秒は着弾ダメージに加算していない。約5Fの光と弾の差もスキルの前隙として一律加算していない。

## 戦闘とGUI

速度を使う既存モードで挟潮・来の発射時の位置、対象オブジェクト、攻撃力、速度を保持。経過した30Hzのステップ数に応じて現在の対象へ進める。移動があれば残距離と到着予定を更新する。通常の静止した配置対象に対しては従来と同じ到着予定をキューに入れる。移動はlandの更新時点で観測するため、低頻度実行で複数F飛んだ場合はその間の曲がり方を補間できない。発射者の消失で弾を消さず、同名の再配置には引き継がない。速度を指定しないモードは固定12Fのまま。ログ有効時に writer_flight を記録し、比較GUIは発射者と発射時刻で対応させて実際の弾道を描く。旧来の予定線と二重描画しない。

A03 direct-ink の113.100秒発射から113.333秒着弾まで、起点(5.295, 2.837, 0)、113.200秒(4.728, 2.033, 0.175)、終点(4, 1, 0.4)。高さは仮説。GUIのHTMLをNodeで読み込み、飛行中の5時点付近を描画、起点と途中6点を持つ該当経路が1件あり、録画キャッシュを参照できることを確認。

## 残差

direct-ink の発射はA03・04で目視発光より28.99 / 27.05F遅く、推定した弾の出発に対しても約24.3 / 21.5F遅い。着弾は25.00 / 22.04F遅いまま。発光時点で最寄りの挟潮・来までの予測平面距離は2.323 / 2.316マス。現行候補の射程2と味方半径0.25の和よりも遠い。A05は2体が檻に捕まっており該当発射がない。飛行モデル単独ではこの3例の攻撃開始を直せない。初期の石の命中、書き込み直後の動きと神経損傷の発動順が引き続き重要。

## 回帰と再現

direct-retry、direct-contact、direct-ink の3モード各38チャートでtrialとmetricsが修正前後で全件一致。A03 direct-ink 113.55秒までのログ詳細オフ、交互5回の中央値は0.3463→0.3446秒。差は小さく高速化とは判定しない。テスト72+9+5件合格。録画計測は2回の出力ハッシュ一致。新しい比較GUIには手元の録画キャッシュが必要。

~~~powershell
$d = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
python -B -X utf8 g28/motion/bolt_track.py "$d/track.json"
python -B -X utf8 g28/motion/ink_shots.py "$d/shots.json"
foreach ($m in 'direct-retry','direct-contact','direct-ink') {
  python -B -X utf8 g28/motion/benchmark.py $m "$d/$m.json"
}
python -B -X utf8 g28/motion/viewer.py g28/ranged/calibrated/A03.json G3A03 113.55 direct-ink "$d/A03.html"
python -B -X utf8 -m unittest discover -s g28/motion
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/test_fish_return.py
~~~

実験ディレクトリの既存Python環境とG3A03〜05のキャッシュを使用。比較用ZIPの prior-direct-retry、contact-benchmark、ink-benchmark は変更前、bolt-direct-* は変更後。bolt-perf.json の True は変更前、False は変更後。
