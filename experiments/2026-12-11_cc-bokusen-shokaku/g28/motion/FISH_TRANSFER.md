# 操戈の軌跡と浪裏玄跳への石、累積比較

2026-12-16。既定は維持。今回の組み合わせは direct-body-stamp。競合する仮説は同時には使っていない。以下は実験用で、達成条件の未調整チャート改善を証明しない。

## 元のg28からの差

同じツリーで old を再実行し、従来の撃破MAE 0.18140を再確認。30Hzで38チャート1946観測点。操作不成立後も含む診断値。

|モデル|操作成立|撃破数MAE|DP MAE|配置枠一致|
|---|---:|---:|---:|---:|
|old|20|.18140|.88849|1868|
|tile|25|.13720|.51131|1889|
|soldier-contact|18|.20247|.65879|1840|
|open-leg|18|.20195|.65879|1840|
|wave-eight|19|.27852|.74923|1789|
|open-stamp|19|.27903|.75026|1789|
|body-leg|18|.20504|.74101|1840|
|body-stamp|19|.27133|.88592|1789|

old→body-stampの撃破数絶対誤差合計は353→528。悪化16件、改善9件、同値13件。両方成立18件で+7、従来のみ成立2件で+2、新候補のみ成立1件で−8、両方不成立17件で+174。water8が+69、ice_800116が+44、ice_bb9fbeが+36。新候補では順に119.68、117.88、117.88秒のDP不足が最初の操作不成立。前後の差をすべてDPの影響と断定できない。

両者の最初の操作不成立・終了より前の共通1620点。絶対誤差合計は撃破152→165（平均.0938→.1019）、DP 1375→789（平均.849→.487）、配置枠不一致44→52。holdoutの186点は撃破10→13、DP 224→78、配置枠不一致0→0。既存群は反復評価済み。

G3A05の目視9組、絶対誤差の中央値 / P90を30Hzフレームで表示。README.mdの近傍対応と実ダメージ確認を使用。発射9.65 / 12.41→3.59 / 10.61、着弾7.40 / 17.99→3.66 / 10.61、飛行時間2 / 8→1 / 3。標的の個体同定は未完。目視誤差約1〜2F、同時発射を含む小標本。

## 観測と仮説

- fish_transfer.py はD02を参照に通常画面で兜を追跡。8本で各37〜38画像、G3A05は区間不足。足元を兜中心の80px下と仮定し、既存の射影を適用。縦変位に対する横変位は0.796〜0.813。上下10pxの感度も保存。重なり・姿勢変動や同型個体の入れ替わりを含み得る。9本の最大相関の画像で魚の上の「980」を目視した。表示を読んだ画像と着弾の先頭は区別する。
- direct-open-leg はsoldier-contactから、斜めを出た直後に1マスだけ進んで同じ側へ折れる経路で、2×3マスが通行可能なら途中を直進する仮説。経由点、壁、待機を飛ばさない。予測の傾き1.4→0.7。D02の1体目の吸収は108.233→107.300秒。実機で107.3秒付近に発光を確認したが、吸収の対象・時刻を直接示す証明はない。
- direct-wave-eight は従来の印字ごとの出現遅延を6→8F。魚の影が見える102.7〜102.82秒からの仮説で、内部の出現時計は未確定。9本の影と予測出現の絶対差中央値 / P90は5.00 / 6.12→1.00 / 2.25F。direct-open-stamp は経路と出現遅延の両方。単独では魚の吸収1体で1037、両方では石の前に2体を吸収して980.44、表示980と9/9で整合する。強化の合計からの推測で、吸収の瞬間は未確定。
- body_width.py で大陸版MuMuの対象8種のルートから全て _halfBodyWidth=0.2 を抽出。CircleCollider2Dの0.1とは別。direct-body-leg と direct-body-stamp はそれぞれ open-leg、open-stamp に通常ブロックのマス外縁からの距離判定だけを0.2とする仮説を追加。石の線幅、吸収半径、トークン、明示的なattack_block_radiusはそのまま。移動用の値がブロックにも使われるかは未確定。

## 連鎖

D02のopen-stampでは95.533秒にクヒツムが縦0.653でイネスに拘束され、ブロックに届かず麻痺中断が起きない。99.667秒の印字で撃破。body-stampではブロックが先に成立して麻痺中断が起きる。9本の第10撃破の誤差中央値 / P90はsoldier-contact 1.98 / 6.41F、open-stamp 112.90 / 117.19F、body-stamp 1.80 / 9.81F。第11撃破は読めた3本で中央値85.80Fの差が残る。右檻初出現の7本はbody-stampで中央値8.52F、再出現0件。D02の119.66秒の解除は不成立。soldier-areaでの成立を維持できていない。既定採用を見送る。

D02で119.60秒まで詳細トレースなしの交互6回中央値はsoldier-contact 383ms、open-stamp 385ms、body-stamp 380ms。単体試験183+9+5。A05の比較GUIに2回の吸収、録画の980、予測の被弾を追加。模擬DOMでマーカーのジャンプ、4860画像の参照、1コマ送りを確認。ブラウザ外観は未確認。

## 再現

MUMU.mdと同じ検証環境、MuMu停止中の読み取り専用VDI、FISH_LINE.mdのline111.jsonを使用。出力名は新規のリポジトリ外パスに置き換える。transfer.jsonは既存なら観測再利用。

~~~powershell
python g28/motion/body_width.py width.json $v
python g28/motion/fish_transfer.py line111.json transfer.json direct-soldier-contact direct-open-leg direct-wave-eight direct-open-stamp direct-body-leg direct-body-stamp
python g28/motion/selection_audit.py selections.json direct-soldier-contact direct-open-stamp direct-body-stamp
python g28/motion/soldier_release.py release.json direct-soldier-contact direct-open-stamp direct-body-stamp
python g28/motion/benchmark.py old original.json
foreach ($m in 'tile','soldier-contact','open-leg','wave-eight','open-stamp','body-leg','body-stamp') {
  python g28/motion/benchmark.py "direct-$m" "$m-benchmark.json"
  python g28/motion/prefix.py "direct-$m" "$m-prefix.json"
}
python g28/motion/recount.py original.json body-stamp-benchmark.json
python g28/motion/paired_motion.py common.json body-stamp-prefix.json
python g28/motion/viewer.py tile-panel-A05.json A05 117.5 direct-body-stamp
python -m unittest discover -s g28/motion
python g28/test_revision.py
python g28/test_fish_return.py
~~~

