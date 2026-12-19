# g28 高さと弾道の検証

2026-12-16。APKから高さに関連する値を抽出し、同じ発射モデルで平面と3次元を比較した。実機が3次元距離を使うかは未確定。通常起動時の動作は維持した。

## APKで確認した値

|ソース|フィールド|観測結果|
|---|---|---|
|battle/prefabs/[uc]tiles.edf801.ab|_heightOffset|tile_passable_wall と禁止版 +0.4、tile_stairs +0.2、tile_trench −0.4|
|同上|_height、_locateHeightOffset|tile_wall と tile_road の初期値はいずれも0。通常高台の最終値を直接示さない|
|battle/enm_pfb_base_0.0f8e44.ab|_height|42件中39件は0。enemy_1005_yokai、同_2、enemy_1017_defdrn は1.2|
|同上|_headTransform|42件のルート相対座標を復元。親の縮尺、回転、平行移動を適用したUnityローカルzは−0.829〜−0.263|
|charpack|_mountPointType|クロージャ、イネスS2、ウァン通常などで2、イネスguardで7。数値は参照種別で、長さとは解釈できない|
|pkgrps/btl_pfb_tokens_4|ウァンの石1|_rewriteHeight は0.4だが _rewriteTileHeight は0。これを根拠に石を浮かせていない|

例として enemy_1000_gopro のHeadPointはローカル(0,3,−0.6)。Graphicの縮尺0.24とx軸−30度の回転、平行移動を含めるとルート相対(0,0.352,−0.545)。キャラクター表示座標を戦闘判定にそのまま流用する根拠は不足。対象敵の同版prefabと各オペレーターの戦闘用マウントの対応表が必要。

## 比較方法

シミュレータは上方向を正のzとした。マップのHIGHLANDと山を0.4、地上を0、飛行を1.2と仮定。飛行中は直下の地形に追従しない。発射・被弾オフセットは双方0で初期化し、launch_z、contact_zで個別指定できる。発射時点の原点を保存し、毎フレーム対象までの3次元ベクトルを正規化して speed/30 マス前進する。移動、ブロックと範囲効果は従来の平面判定。固定時間の投銭は表示だけを立体化した。マップの目視投影は1マス38pxの模式図で、実機カメラの推定値ではない。

|録画|同じ発射者・標的・発射時刻の着弾|変化なし|1F遅延|
|---|---:|---:|---:|
|A03|332|302|30|
|A04|333|307|26|
|A05|342|313|29|
|A06|342|312|30|
|計|1349|1234|115|

これはモデル間の感度比較。録画上で1349発を直接識別したものではない。A05の実測9組の飛行時間絶対誤差は両者とも中央値1F、P90 3F。発射は9.65F / 12.41F、着弾は9.66F / 14.40F。38チャート1946点の撃破数MAEは平面候補と3D候補で0.18397。従来の0.18140を上回る。敵円形射程にもzを適用する案、挟潮・来を速度10に変更する案も同じ群別撃破数MAE。射程2に対し実機発射時の平面距離が2.84以上という差は、高さを加えても解消しない。時間計測は並行実行の単回で平面32.13秒、立体32.46秒。

## 再現

実験ディレクトリからREADME.mdの依存関係と一時フォルダ設定を利用。Battle.apk_motion=True と Battle.motion_3d=True で有効。敵の円形射程は range_3d で別に切替可能。画面内の灰色の点は地表への投影。既存の同期画像は tmp/cc/compare/G3A0*/ に必要。

~~~powershell
python -B -X utf8 g28/motion/heights.py "$d/heights.json"
python -B -X utf8 g28/motion/test_depth.py
python -B -X utf8 g28/motion/depth_audit.py "$d/audit.json"
python -B -X utf8 g28/motion/observed.py "$d/observed3.json"
foreach ($m in 'new','3d','3d-range','3d-writer') { python -B -X utf8 g28/motion/benchmark.py $m "$d/final-$m.json" }
foreach ($k in 3,4) { python -B -X utf8 g28/motion/viewer.py "g28/ranged/A0$k.json" "G3A0$k" 113.55 3d }
python -B -X utf8 g28/motion/viewer.py g28/ranged/A05.json G3A05 118 3d
~~~

高さ4件、弾道7件、既存14件のテストが通過。3本の比較HTMLはNodeの模擬Canvasで15Fごとの描画処理まで確認。ブラウザでの全フレーム目視は未実施。
