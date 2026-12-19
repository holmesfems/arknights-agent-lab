# 操戈入場、強化と右檻の解除

2026-12-16。WRITE_CLIP.mdの続き。既定設定は変更していない。評価用の映像マーカーは戦闘から独立。

## 追加リソースと仮説

MuMuの大陸版と日本版の enemy_10164_tjgxb のSpine Startは30F、OnStartは5F。大陸版ベイクも5F。版はsoldier_start.jsonに記載。大陸版PrefabのTalents/1の目標条件は_motionMask=1、_enemyLevelMask=3、_excludeKey=1。ここから吸収半径やスタック数は決定できない。

召喚時の移動開始を5F後または30F後にする仮説。既存のルート待機を使用し、攻撃、被弾、吸収の開始は制限しない。通常ウェーブには適用しない。接触は既存の中心間距離0.8と、相手側の判定半径reachを加えた0.9を比較。敵の半径0.1はenemy_colliders.jsonに整合するが吸収範囲への適用は未確定。敵番号・時刻・配置による戦闘補正なし。

- direct-write-line に対し direct-soldier-event は5F、direct-soldier-start は30F、direct-soldier-contact は30Fと接触判定。
- direct-soldier-area はdirect-nerve-area、direct-soldier-tile はdirect-tile に30Fと接触判定のみを追加。どちらもwrite-line固有の変更を含まない。

## 7本の1倍録画

D02、D03、A05、G01、F01、A04、C01。右側の操戈2体の橙バーを抽出。24秒・28秒の前後0.2秒から2本検出できる時の上端を射影。横+42px、縦−41pxの足元推定。各時点の各バーの縦位置差を絶対値で平均した。バーの消失は3コマずつ前後を確認した最初の画像。吸収の代理観測であり、時間同期・量子化・遮蔽の誤差を含む。34秒台の石は挟潮・来の上の表示値を目視した。表示を読んだコマは発生時刻のラベルではない。

|録画|バー2→1 / 1→0のコマ|752の確認コマ|
|---|---|---|
|D02|2087 / 2101|2248|
|D03|2064 / 2078|2220|
|A05|2051 / 2065|2213|
|G01|2040 / 2054|2196|
|F01|2043 / 2057|2197|
|A04|2045 / 2061|2207|
|C01|2104 / 2119|2265|

|条件|縦位置MAE マス|吸収予測 /14|消失誤差中央値 / P90 F|石の予測ダメージ|
|---|---:|---:|---|---:|
|移動待ちなし|.557|0|算出不可|866.44|
|5F|.474|0|算出不可|866.44|
|30F|.071|14|21.91 / 25.07|752.43|
|30Fと接触|.071|14|3.39 / 5.99|752.43|

30Fと接触の5F以内は10/14。元のD02では2体が34.333秒の石で死亡する。変更後は31.100秒と31.467秒に吸収、挟潮・来の術耐性が10ポイント上昇。ダメージは既存の式で算出。実機の初期位置と強化は改善したが、発射・着弾の努力目標を示す指標ではない。

## 固定38チャートと回帰

|候補|操作成立|撃破MAE|DP MAE|配置枠一致 /1946|
|---|---:|---:|---:|---:|
|tile|25|.13720|.51131|1889|
|soldier-tile|22|.16187|.61973|1856|
|nerve-area|19|.20812|.85303|1780|
|soldier-area|22|.17934|.67112|1847|
|write-line|18|.19990|.65879|1842|
|soldier-event|18|.19990|.65879|1840|
|soldier-start / soldier-contact|18|.20247|.65879|1840|

全点は操作不成立後の診断を含む。上4候補が共通に成立する1614点の撃破数絶対誤差合計、DP絶対誤差合計、配置枠不一致はnerve-area→soldier-areaで148→145、698→698、55→42。既存holdout 178点では5→7、72→72、1→0で撃破が悪化。tile→soldier-tileは共通全体126→122、549→549、42→44。silver_356bcaの120.55秒とice_c8bc57の116.13秒のコピー、ice_5a3001の134.53秒のDPが新たに不成立。反復使用した録画で未知チャートへの保証はない。

D02の条件付き入力ではsoldier-areaで116.7秒に右檻4体捕捉、117.4秒に同時2被弾で消滅、118.3秒に5体再捕捉。119.60秒でHP2、ブロック数6と録画の表示に整合し、119.66秒の右解除も成立。再捕捉した個体の正解は未確定。cage_window.pyは同一フレーム内の全イベントを残し、バーの比較のみフレーム末尾のHPに修正した。7本で初回出現5F以内は7件、初消失5件、再出現は0件。最終HPが合っても途中は合わない。write-lineと組み合わせると111秒台の吸収とトラゴーディアの標的切替も異なり右解除が不成立。次は100秒台の操戈の入場後の経路、強化先、神経損傷伝播の検証が必要。

D02の119.60秒まで、詳細トレースなし30Hz、各1回準備後に交互6回の中央値はnerve-area 382.46ms、soldier-area 382.52ms、soldier-contact 380.58ms。テスト180+9+5通過。A05の比較GUIに入場後の移動解禁、吸収、被ダメージと録画の3画像への移動を追加。Nodeの模擬DOMで全マーカー、4860画像の参照とコマ送りを確認。ブラウザ上の外観は未確認。

## 再現

MUMU.mdの検証環境とメタデータを使用。実験ディレクトリで出力先は未使用のリポジトリ外パスを指定。obs.jsonとmarks.jsonは既存ならキャッシュとして使用。

~~~powershell
python g28/motion/soldier_start.py cn-verified.json jp-verified.json start.json
python g28/motion/soldier_window.py obs.json result.json direct-write-line direct-soldier-event direct-soldier-start direct-soldier-contact direct-soldier-area direct-soldier-tile
python g28/motion/soldier_release.py release.json direct-nerve-area direct-soldier-area direct-soldier-contact
python g28/motion/cage_window.py marks.json cage.json direct-nerve-area direct-soldier-area direct-soldier-contact direct-soldier-tile
foreach ($m in 'tile','soldier-tile','nerve-area','soldier-area','write-line','soldier-event','soldier-start','soldier-contact') {
  python g28/motion/benchmark.py "direct-$m" "$m-benchmark.json"
  python g28/motion/prefix.py "direct-$m" "$m-prefix.json"
}
python g28/motion/paired_motion.py paired.json tile-prefix.json soldier-tile-prefix.json nerve-area-prefix.json soldier-area-prefix.json
python g28/motion/viewer.py tile-panel-A05.json A05 117.5 direct-soldier-area
python -m unittest discover -s g28/motion
python g28/test_revision.py
python g28/test_fish_return.py
~~~

