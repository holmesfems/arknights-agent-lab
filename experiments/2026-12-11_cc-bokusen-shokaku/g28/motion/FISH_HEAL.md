# 兵の経路、魚の移動開始、右の檻の再被弾

2026-12-16。ESCORT_HITS.mdの続き。すべて比較専用で既定は維持。Goal未達。

## 局所の因果関係

既存の通常再生7本でnot_beforeを使用。D02で原因を調べているため未知チャートの評価ではない。

1. direct-inset では110.3秒に操戈と左の魚の距離が約1.45マス。direct-local では1.147マスで周囲半径1.3に入る。短い直線の手前で次の完全なマスへ向かい、斜め移動の後は通行可能な同一直線上の次の端までつなぐ仮説。既存の余白0.4を使用。敵個体・座標・録画時計を経路の条件に使わない。direct-local-cage は別途既存のblock_soldierを有効にする。
2. 操戈の輪の110.3〜111.3秒の推定速度との差の大きさの中央値はinset 0.2265、trimmed 0.0846、local 0.0284マス/秒。localの開始座標の差の中央値はX −0.016、Y +0.105マス。輪の中心から縦19px引く仮定を含む。神経損傷の初回予測は全7本で111.90→110.30秒。前回の110.3秒は輪が見える時刻で、初出現の精密測定ではない。追跡開始は110.200〜110.334秒で3本は測定窓の先頭ですでに見える。
3. それでもD02の挟潮・来の1体は108.7、110.3、111.9秒の左の魚からそれぞれ1.406、1.415、1.412マス。わずかに範囲外。別計測の魚の横位置差と0.6マス/秒から移動開始を疑った。魚全体の既存待機に0、5、6、7、8、9、12F追加して感度を調べた。周囲半径は変更せず。7〜9Fで右の檻への反撃時に神経損傷が爆発し、攻撃が中断。D02で右の魚の被撃先が残り、114.133秒と116.633秒に同じ檻を攻撃する。8Fは比較用の中間値。MuMu日中両版のenemy_10168_tjglyにはStartなし。F_Skill_Beginは8Fだが移動開始に対応する根拠はない。F_Attackは30F、OnAttackは11F。出現の時刻差、移動経路、石による減速開始の寄与を分離する必要がある。
4. HUMAN_RULINGS.md D02-01は新規捕捉時の全快を支持。既存の捕捉対象だけの爆発でもHPを戻すかは未確定。prisonerでは同じ檻の捕捉対象が爆発し新規捕捉がない場合にHPだけ全快。攻撃周期・檻の実体を保持する。D02で114.433秒に全快してバーが消え、116.633秒に再表示。表示差は順に−0.56、−0.49、−2.47F。映像だけでは破壊、再生成、遮蔽を排除できない。

|direct- 以下|113/115/116秒台の発光横ずれ中央値 px|右檻の表示・消失・再表示が5F以内 /7|120秒まで成立 /7|
|---|---|---|---|
|local|12.70 / 22.46 / 162.12|7 / 7 / 0|1|
|prisoner 全快のみ|12.70 / 22.46 / 162.12|7 / 7 / 0|1|
|fish-wait 移動待機のみ|12.70 / 22.46 / 3.70|7 / 0 / 0|6|
|fish-heal 両方|12.70 / 22.46 / 3.33|7 / 7 / 6|7|
|tile-heal tileに両方|197.65 / 128.65 / 41.79|0 / 0 / 0|6|

fish-healの再表示の例外はF01 −5.513F。3撃目の横ずれP90は13.37px。2撃目はG01、A04、C01で抜山を選び、横ずれP90は126.75pxのまま。紫の光は着弾の代理観測で正解個体は未確定。3撃の時間差中央値は1.05、2.48、1.55Fでlocalと同じ。

## 固定入力38件

全1,946点は終了後や操作不成立後も含む。全候補の有効区間に限った共通1,598点を別記。成立はbenchmarkのtrial.validで、観測終了前の敗北も不成立になる。

|候補|成立|全点撃破数MAE|全点DP MAE|配置枠一致|共通点絶対誤差合計 撃破数/DP/枠|
|---|---:|---:|---:|---:|---|
|tile|25|0.13720|0.51131|1889|116/548/42|
|body-stamp|19|0.27133|0.88592|1789|149/774/42|
|local / prisoner|18|0.30987|1.18705|1688|143/774/46|
|fish-wait|19|0.17934|0.71686|1828|143/774/40|
|fish-heal|18|0.16650|0.71326|1837|149/774/40|
|tile-heal|26|0.13875|0.50771|1897|119/548/40|

fish-wait→fish-healでsilver_356bの初漏れが150.533→138.467秒。観測終了138.47秒の直前に敗北。tile→tile-healでwater8とD03が成立するがice_c8bcの116.13秒Copyがno free clone。共通holdout 178点の撃破数絶対誤差合計もtile 5に対し両heal候補は7。繰り返し比較済み。既定への昇格根拠なし。

## 再現

既存の実験ディレクトリとPython環境で実施。入力JSONがなければescort_motionとescort_hitsが既存録画から観測を作る。モードごとにbenchmarkとprefixを実行。比較GUIはdirect-fish-healでcage_healを表示する。HTMLはローカル画像参照。A05を117.5秒まで出力しNodeの模擬DOMで3つの発光目印、1F移動、画像参照と全快イベントを確認。実ブラウザでの外観は未確認。

~~~powershell
$env:PYTHONPATH="g28/ranged"
python g28/motion/escort_motion.py rings.json rings-report.json direct-local
python g28/motion/ring_track.py rings.json track.json direct-inset direct-trimmed direct-local direct-local-cage
python g28/motion/escort_hits.py hits.json hits-report.json direct-local direct-prisoner direct-fish-wait direct-fish-heal direct-tile-heal
python g28/motion/fish_wait_probe.py hits.json probe.json direct-local 0 5 6 7 8 9 12
python g28/motion/fish_wait_probe.py hits.json heal-probe.json direct-prisoner 0 7 8 9
python g28/motion/benchmark.py direct-fish-heal fish-heal-benchmark.json
python g28/motion/prefix.py direct-fish-heal fish-heal-prefix.json
python -m unittest discover -s g28/motion
python g28/test_revision.py
python g28/test_fish_return.py
~~~

205 + 9 + 5テスト成功。追加の検証は経路長、壁・経由点、モード初期化、待機、同じ檻の保持と回復条件。操作探索なし。

