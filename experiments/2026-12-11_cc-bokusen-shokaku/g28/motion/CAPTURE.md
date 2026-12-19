# 檻の捕捉とトラゴーディアの着弾　2026-12-16

通常起動と --apk-motion の既定 direct-retry を維持した。--apk-motion --capture-motion で direct-capture、--apk-motion --orb-motion で direct-orb を試せる。両方とも direct-entry の移動、発射失敗時の再攻撃、3D弾道を含む。明示的な model.cage_radius を優先。クライアントは変更していない。

## 檻が後続を捕まえる条件

A05で最初の檻を生成する時、direct-entry では敵の中心が檻の中心から0.656マス離れ、隣のマスにいる。録画では撃破数が2になった約0.5秒後にHPバーが現れ、約2秒後に消える。後続の敵による檻への攻撃2回と整合する。direct-capture は全ての檻で一辺1の正方形の外接円（半径√0.5）を捕捉対象に加える。ゲーム内の正確な半径は未確定。APKの char_1042_phatm2 配下 SpawnToken で phatm2_s_3[token] を確認したが、半径を直接示す数値は特定できなかった。

|録画|2撃破 秒|青バー出現〜消失 秒|3撃破 秒|capture の2・3撃破誤差 F|
|---|---:|---:|---:|---:|
|A03|35.017|35.516〜37.510|38.143|+1.50 / +3.70|
|A04|35.060|35.560〜37.553|38.153|+0.21 / +3.40|
|A05|35.017|35.517〜37.543|38.143|+1.48 / +3.70|
|A116|35.017|35.517〜37.532|39.099|−16.50 / −24.97|

HUDの分子が3画像連続一致した最初の時刻を使う。青バーは固定範囲の青画素数による観測で、ダメージ適用から表示までの遅れは不明。A03〜05で檻への攻撃予測はバーより4.30〜5.79F早い。2撃破からバーまでの約15Fを個別の敵前隙に固定する案は、敵別の帳尻合わせになるリスクで自動承認レビューに拒否され、未適用。照準開始を独立観測する必要がある。

A05では先行する撃破を遅らせずに後続も捕まえ、反撃による神経損傷90が2回発生する。3撃破は39.867秒から38.267秒に変わる。A03〜05とA116の上段3回ずつで照合可能な接触が9/12から12/12へ戻り、絶対誤差中央値3.46F、P90 4.20F。上段という位置での判定に限る。A116は発動が早く、33.467秒の直撃と33.867秒の反撃後、34.467秒の継続損傷で合計1027.36になり先に爆発する。檻への攻撃は未再現。

## 通常攻撃を独立した弾にした試験

direct-orb では非スキル時のみ projectile_chr_phatm2_logic の速度10を使用。通常 Attack_1 はイベント待ち。前隙6FはA05で推定した攻撃開始23.033秒と紫の弾の出現23.250秒の差からの仮説。攻速に従い伸縮し発射フレームを切り上げる。既存の合計delayを加算しない。S3中はAPKの0.2秒で直接命中。発射後にS3に切り替わっても通常弾がS3の継続効果や檻を発生させない。S2のイベント時刻は未確定。

22.5〜24秒の初弾のみ。A05の1773画像から弾の見本を採り相関の立ち上がりと標的地点の白紫の発光を検出。発射・着弾の符号付き誤差、正は遅れ。判読幅は約1〜2Fで録画時計の系統差が別にある。

|録画|capture 予定発射 / 着弾 F|orb 発射 / 着弾 F|
|---|---:|---:|
|A03|+5.53 / +4.52|−0.47 / +0.52|
|A04|+6.20 / +5.20|+0.20 / +1.20|
|A05|+5.52 / +4.51|−0.49 / +0.51|
|A116|−2.36 / −2.38|−8.36 / −6.38|

A116は最初の通常弾から早い。後のS3や継続損傷だけで解消できない。操作区間時計と射程進入を再確認する。ice_f8c0b3 の例は通常攻撃着弾が34.733→34.567秒となり、34.72秒のスキル発動をまたがなくなる。従来の着弾時スキル参照が消え、39.733秒の神経損傷爆発が通常の継続損傷からS3直撃によるものに変わる。上段への攻撃が1回遅れ、7撃破は49.833→51.233秒。実機は50.24秒に既に7撃破。radius_sensitivity は敵半径を加える仮説の診断専用。

## 38チャートの比較

|モデル|操作成立|1946点 撃破数絶対誤差合計|共通1636点 同左|同DP絶対誤差合計|共通未調整178点 撃破数 / DP|
|---|---:|---:|---:|---:|---:|
|old|20|353|158|1385|4 / 219|
|direct-retry|20|325|151|1175|4 / 195|
|direct-entry|24|384|208|1318|19 / 210|
|direct-capture|24|313|147|1307|4 / 210|
|direct-orb|21|318|177|1316|4 / 210|
|orb＋敵半径|22|302|162|1307|4 / 210|

1946点には操作不成立後も含む。共通区間は全候補で最初の不成立または終了より前。全点で最良の半径加算でも共通区間に回帰がある。A05 117.99秒、詳細ログ無効、実行順を交互にした4回の中央値は old 0.355秒、capture 0.359秒、orb 0.371秒。

capture でA03〜06の最初の操作ログ上の撃破数不一致は90.50秒から109.46〜109.58秒へ。録画を細かく読むと上記のとおりもっと早く短時間の差がある。各試行の終了時は15撃破、漏れ0、耐久1で継続中。A05単純攻撃9組の発射中央値1.66F・P90 12.59F、着弾2.34F・14.99F。別7録画のイネスS2は81/81発、発射中央値2.96F・P90 6.47F。DPの回帰、A116、終盤の敵弾、全体勝敗と全標的の照合が残り、目標は未達。

## 再現

実験ディレクトリから既存の録画・比較キャッシュ、OpenCV、NumPyを使用。HTMLは同じPCの画像に依存。描画スクリプトをNodeで模擬実行した。

~~~powershell
$d = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
python -B -X utf8 g28/motion/cage_clock.py "$d/capture-clock.json"
python -B -X utf8 g28/motion/orb_study.py "$d/orb-clock.json"
foreach ($m in 'direct-retry','direct-entry','direct-capture','direct-orb') {
  python -B -X utf8 g28/motion/benchmark.py $m "$d/$m.json"
  python -B -X utf8 g28/motion/prefix.py $m "$d/$m-prefix.json"
  python -B -X utf8 g28/motion/recount.py "$d/$m.json"
}
python -B -X utf8 g28/motion/radius_sensitivity.py benchmark "$d/disk.json"
python -B -X utf8 g28/motion/radius_sensitivity.py prefix "$d/disk-prefix.json"
python -B -X utf8 g28/motion/paired_motion.py "$d/paired.json" "$d/direct-retry-prefix.json" "$d/direct-entry-prefix.json" "$d/direct-capture-prefix.json" "$d/direct-orb-prefix.json" "$d/disk-prefix.json"
python -B -X utf8 g28/motion/viewer.py g28/ranged/calibrated/A05.json G3A05 117.99 direct-orb "$d/orb.html"
python -B -X utf8 -m unittest discover -s g28/motion
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/test_fish_return.py
~~~

48+9+5件合格。direct-orb は direct-capture を含む。通常弾の効果はこの2候補の差で比較する。
