# 挟潮・来の書き込みと術弾　2026-12-16

## 出典と仮説

同梱APKの assets/AB/Android/pkgrps/btl_pfb_fx_enemy_17.560208.ab に enemy_tjgsfj_skill_01_start を確認。enemy_fx.py は同バンドルの enemy_tjg 系22演出について親子関係をたどり、ParticleSystemとMonoBehaviourの設定を抽出。Glow の2回目の発光と WaterSplash02 の開始はともに0.6秒。Glow02 は0.57秒、center は0.62秒、FlowRing01 は0.65秒。ルートの _isLoop は1で _delayToFinish は0.5秒。後者を攻撃後隙としていない。再抽出した2ファイルのハッシュ一致。

JPのステージ上書きに技能・前隙時間はなく、ローカル敵情報では初めて文字のない字枠に入った時の書き込み。APKから得た値はあくまで演出用。対応するスキル本体とSpineは未取得で、発動の論理時刻を示す確証はない。

direct-ink は direct-rejoin、direct-ink-edge は direct-rejoin-edge に対する実験。既存の秒単位の空きマス判定が成功したら書き込み開始。抽出した共通の発光時刻まで移動と通常攻撃を保留し、既に始まった経路の待機は続行。確定時にマスを再検査する。スタン・非表示・占有時の中断処理も仮説。追加の停止時間を設けていない。既定は変更なし。比較GUIは書き込み開始・確定・中断を表示。従来のedge、rejoin派生モードで高さ表示が有効にならなかった分岐も修正した。

## 録画との比較

ink_audit.py が各字枠に見える明るい画素の増加を追跡。通常速の連続3画像で閾値を超える最初の画像を表示候補にした。映像用の検査窓は戦闘に使わない。2番目は手前の敵とHPバーに隠れ、輪郭の一部を短時間しか検出できない。3番目も前景の影響があり、以下は論理時刻の正解ではない。3本は共通の操作が多い。G01は未調整群の事後解析。

|録画|表示候補 秒|rejoinの差 F|inkの差 F|
|---|---|---|---|
|D02|43.817 / 52.900 / 70.054|−54.50 / −26.99 / −31.61|−36.50 / −8.99 / −13.61|
|D03|42.890 / 52.780 / 69.987|+3.31 / −23.41 / −29.60|+21.31 / −5.41 / −11.60|
|G01|43.847 / 52.959 / 70.087|+4.60 / +31.23 / −32.60|+22.60 / +49.23 / −14.60|

9点の絶対差中央値29.60→14.60F。101〜105秒の下段の敵の位置誤差中央値はD02で0.434→0.284マス、D03で0.445→0.295、G01で0.407→0.257。先行する石の境界判定だけで最初に書く個体が変わり、1回目と2回目は一方向に改善していない。

## 挟潮・来からトラゴーディアへの攻撃

g28/ranged/measure.json の目視発光と退場候補を利用。ink_shots.py で実際に術弾の対象となり同じ攻撃元のダメージが発生した例を集計。発射と命中の誤差は予測から観測を引いた値。

|録画|実機 発光→退場 秒|ink 発射→着弾 秒|発射 / 着弾 差 F|
|---|---|---|---|
|A03|112.134→112.500|113.100→113.333|+28.99 / +25.00|
|A04|112.165→112.565|113.067→113.300|+27.05 / +22.04|
|A05|117.050→117.450|該当なし|評価外|

oldとrejoinでは0/3。inkとink-edgeで2/3を再現。A06も含めた既存の比較終了時点でのトラゴーディア生存一致は1/4→3/4。A03・04は113.55秒、A05は117.99秒、A06は119.55秒。A03・04は照準自体が遅く、飛行7Fは発光から退場の11〜12Fより短い。発光と弾の生成が同一フレームかは不明。全攻撃の標的一致率とは区別する。

## 回帰

|候補|38件の操作成立|共通1622点 撃破数 / DP絶対誤差合計|未調整186点 撃破数誤差合計|
|---|---:|---:|---:|
|old|20|157 / 1375|10|
|contact|25|145 / 1297|10|
|rejoin・rejoin-edge 各|21|158 / 1297|13|
|ink|19|164 / 1297|19|
|ink-edge|19|166 / 1297|19|

未調整群で回帰したため採用保留。D02のinkで119.66秒に撤去対象の檻がなく、後続操作は評価できない。書き込みの判定周期と開始位相、石の被弾数、神経損傷の伝播範囲が次の切り分け対象。テスト67+9+5件に合格。A03比較GUIは113.1秒に術弾が出ることをログで確認し、NodeでHTMLのスクリプト読み込みと録画画像参照を確認。ローカルの録画キャッシュが必要。

## 再現

実験ディレクトリの既存環境で実行。ink_audit.py は空の出力先で3本の録画から再集計できる。

~~~powershell
$d = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
python -B -X utf8 g28/motion/enemy_fx.py "$d/fx.json" "$d/marker.json"
Get-FileHash "$d/marker.json",g28/motion/ink_marker.json
python -B -X utf8 g28/motion/ink_audit.py "$d"
python -B -X utf8 g28/motion/ink_shots.py "$d/shots.json"
foreach ($m in 'direct-contact','direct-rejoin','direct-rejoin-edge','direct-ink','direct-ink-edge') {
  python -B -X utf8 g28/motion/benchmark.py $m "$d/$m.json"
  python -B -X utf8 g28/motion/recount.py "$d/$m.json"
  python -B -X utf8 g28/motion/prefix.py $m "$d/$m-prefix.json"
}
python -B -X utf8 g28/motion/paired_motion.py "$d/paired.json" "$d/direct-contact-prefix.json" "$d/direct-rejoin-prefix.json" "$d/direct-rejoin-edge-prefix.json" "$d/direct-ink-prefix.json" "$d/direct-ink-edge-prefix.json"
python -B -X utf8 g28/motion/viewer.py g28/ranged/calibrated/A03.json G3A03 113.55 direct-ink "$d/ink.html"
python -B -X utf8 -m unittest discover -s g28/motion
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/test_fish_return.py
~~~

replay.py は --apk-motion --ink-motion で指定。石の境界処理を含める場合は --edge-motion を併用。
