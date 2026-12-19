# 地形変化時の折り返しと起爆の比較　2026-12-16

## 実装

direct-rejoin は direct-contact、direct-rejoin-edge は direct-edge を基準に、地形変化時の経路再計算だけを変更。地上の現在位置から見て現在マスの中心よりも次マス側へ進んでいる場合、隣接する上下左右の中心へ直接進む。任意の中継点だけを省き、必須の経由地、待機、飛行、斜め隣のマスを除外。残距離から旧2区間を引き、新区間長を加える。通常起動と --apk-motion 単独では無効。APKから得た規則ではなく幾何学上の仮説。

D02の印字後、斜めの辺上の敵が(6.87,0.44)付近から(7,0)を経由して(7,1)へ引き返していた。従来は3点が同一直線上にある場合だけ折り返していたため、わずかな横ずれで大きく遠回りする。現在マスの中心を経由するかどうかは敵、配置、時刻に依存させていない。

## 録画

3本の元動画を操作ログと照合。通常画角の映像を960×540相当に縮小し、HPバー上辺の左端から右26px、上22pxの点を既存の射影で盤面に変換。80〜105秒の3フレームごとに縦通路で3本だけ抽出できた場合に上から順に比較。縦順の対応なので個体同定には使えない。表示の量子化、射影、バーの重なり、時刻同期に誤差がある。比較対象のG01は未調整群の事後診断。

101〜105秒の平面距離誤差中央値。単位はマス。

|録画|観測枚数|edge 上・中・下|rejoin-edge 上・中・下|上と下の縦間隔 実測 / rejoin-edge|
|---|---:|---|---|---|
|D02|39|0.935 / 0.042 / 0.434|0.059 / 0.042 / 0.434|0.948 / 0.567|
|D03|40|0.967 / 1.187 / 0.445|0.110 / 0.303 / 0.445|0.946 / 0.600|
|G01|40|0.913 / 0.075 / 0.407|0.044 / 0.075 / 0.407|0.944 / 0.567|

下段は80〜85秒ですでに0.412〜0.427マスずれる。右下のHPバーが縮小後の縦403〜405pxに留まる窓はD02で69.254〜70.587秒、D03で69.220〜70.520秒、G01で69.287〜70.620秒。横774〜782px、幅25px超、68〜72秒の抽出。書き込み時の停止と整合し得るが、動作長は確定せず戦闘側に固定していない。

石2個の起爆間隔はedgeのD02 / D03 / G01で2 / 59 / 2F、両rejoin候補は2 / 2 / 2F。録画のHP減少間隔は2 / 4 / 2Fで、完全一致ではない。D02のrejoin-edgeでは全3体が二重に減速。最初に出現した挟潮・来は107.1秒から神経損傷が加算され、114.1秒に爆発、114.4秒に麻痺による追加ダメージで撃破。早期撃破が増える。別の録画A03〜05の挟潮・来からトラゴーディアへの発射はいずれも再現できない。

## 採用保留

38チャートのうち操作成立はcontactとedgeが25件、両rejoin候補は21件。5モデルで操作が成立している共通1630観測点の集計。

|モデル|撃破数絶対誤差合計|DP絶対誤差合計|配置枠不一致|未調整186点の撃破数絶対誤差合計|
|---|---:|---:|---:|---:|
|old|162|1381|44|10|
|contact・edge 各|149|1303|42|10|
|rejoin・rejoin-edge 各|164|1303|48|13|

A05の9組の発射1.66 / 12.59F、着弾2.34 / 14.00F、上段S3の12件3.457 / 4.202Fはedgeと同じ絶対誤差中央値 / P90。回帰テスト62+9+5件合格。元動画から2回実行してreturn-audit.jsonのハッシュ一致。A05比較HTMLのスクリプトと録画参照をNodeで確認。ローカル録画キャッシュが必要。

## 再現

実験フォルダの既存環境で実行。return_audit.py は指定フォルダに座標キャッシュがあれば再利用する。元動画から再計測する場合は空フォルダを指定する。

~~~powershell
$d = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
python -B -X utf8 g28/motion/return_audit.py "$d"
foreach ($m in 'direct-contact','direct-edge','direct-rejoin','direct-rejoin-edge') {
  python -B -X utf8 g28/motion/benchmark.py $m "$d/$m.json"
  python -B -X utf8 g28/motion/recount.py "$d/$m.json"
  python -B -X utf8 g28/motion/prefix.py $m "$d/$m-prefix.json"
}
python -B -X utf8 g28/motion/paired_motion.py "$d/paired.json" "$d/direct-contact-prefix.json" "$d/direct-edge-prefix.json" "$d/direct-rejoin-prefix.json" "$d/direct-rejoin-edge-prefix.json"
python -B -X utf8 g28/motion/viewer.py g28/ranged/calibrated/A05.json G3A05 117.99 direct-rejoin-edge "$d/return.html"
python -B -X utf8 -m unittest discover -s g28/motion
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/test_fish_return.py
~~~

replay.pyでの指定は --apk-motion --rejoin-motion。石の境界も有効にする場合は --edge-motion を併用する。
