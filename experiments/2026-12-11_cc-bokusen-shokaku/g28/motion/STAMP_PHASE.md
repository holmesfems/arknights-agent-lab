# 印字のダメージとイネスS2の着弾　2026-12-16

LANE_PHASE.md の続き。候補のみ追加。既定値は維持。

## 独立な映像信号

stamp_phase.py は13本の1倍録画で、初回は撃破カウンターの0→1、次の周期は3行目の敵の短いHPバー出現を測定。別に印字の絵が現れた画像も抽出した。いずれも3画像続く変化の先頭。HPバーは幅8〜16pxで左へ動くことも要求。A05の初回では直前に先頭の敵のHPバーが約44px残り、次画像で消失。2回目は約12pxのバーが現れる。3500から3000ダメージを受けた場合の84px×500/3500に近い。内部の判定を直接読み取ったものではない。

- A05 は19.6935秒に撃破表示、20.027秒に印字の絵。59.8332秒に短いバー、60.2005秒に印字の絵。
- 全26組で描画が10〜11画像遅い。初回13本とも2体目の顔の基準位置は撃破表示時x=551、描画直前x=538（960px換算）。6列目付近のx=575、1マス約65.5pxとすると、推定x=5.63→5.44。顔と足元のオフセットは未確定。これなら印字時点はマスの外で、絵が出る頃には内側になる。
- 戦闘側では周期開始の既存設定を基準に、印字ダメージとスタンを10F早く判定する仮説。文字効果の処理と召喚の時刻は維持。ステージ設定の明示値を優先。攻撃者、敵個体、録画ごとの時刻による分岐なし。実機の絶対時刻にはログ時計の再同期による誤差を含む。スタンの開始、文字効果の時刻は直接検証していない。
- direct-imprint-tile は direct-tile、direct-imprint は direct-periodic にこの変更だけを適用。direct-imprint-active はさらにイネスS2のDP獲得を同じ配置、同じ攻撃設定のスキル中に着弾した場合に限定。仮説でありAPKからの確定値ではない。終了前に発射した弾は残し、ダメージは従来どおり。

## 検証

|候補|印字信号の絶対誤差中央値/P90 F|イネス初回/2回目DP|固定入力成立/38|撃破数MAE|DP MAE|配置枠一致/1946|
|---|---:|---:|---:|---:|---:|---:|
|tile|9.62/12.05|9/18|25|0.13720|0.51131|1889|
|periodic|9.62/12.05|11/18|18|0.27030|1.08119|1810|
|imprint|2.06/4.00|10/18|18|0.20452|0.91984|1810|
|imprint-active|2.06/4.00|9/18|18|0.20452|0.73381|1810|
|imprint-tile|同じ印字設定|未集計|25|0.13875|0.51182|1889|

印字の比較は予定判定時刻と表示の差。26組は仮説の作成にも使用。発射・着弾目標の達成を示さない。DPは条件付き9録画、観測は各9/18（INCOME.md）。imprint-activeでは2回目のDP増加と着弾時刻の差が中央値1.80F、P90 7.67F。A05では第2撃破がperiodicの29.733秒から35.10秒へ戻り、24.367秒発射の弾は24.633秒に着弾。S2は24.45秒で終了し、imprint-activeだけがこの着弾のDPを加算しない。発射数や着弾数を補正しない。麻痺中断は赤数字が分離できた6録画で2回ずつ一致、差は中央値2.28F、P90 7.18F。9録画の第10撃破の誤差中央値1.98F、P90 6.41F。第11撃破の見える3本では中央値85.80Fの差が残る。

固定1946点は入力不成立後も含む。tile、imprint、imprint-activeの共通成立区間1621点で撃破数絶対誤差合計131、157、157、DP 554、1057、693。既存holdout 185点は撃破数10、9、9、DP 77、159、77。反復検証済みで未知チャートへの一般化は未証明。G3A05の117.99秒まで詳細ログなし6回の中央値はtile 0.374秒、periodic 0.373秒、imprint-active 0.374秒。固定入力のstrict_outcomeはtileで時間切れ24、入力不成立11、敗北3、periodicとimprint-activeで16、16、6。いずれも勝利なし。trial.validは別指標。

## 回帰の切り分け

ice_bb9fbe… の入力でtileからimprint-activeに変えると、102秒予定の浪裏玄跳は102.6秒出現。2回目の石の減速が110.667→111.067秒。潜伏は110.867→113.667秒。トラゴーディアの111.233秒と112.833秒の標的が両方この敵に変化。周囲への神経損傷が不足し、115秒台の挟潮・来2体の爆発と檻の再生成が起きない。119.9秒に水影がこの2体から被弾して死亡、120.54秒のコピーが不成立。複数変更間の比較であり、実機の潜伏時刻や真の標的は未確認。次は石起爆と潜伏境界、神経損傷の伝播を検証する。既定採用は見送った。

## 再現手順

実験ディレクトリで既存の録画・比較キャッシュを使用。opening-income.jsonとincome-ines_income.jsonはINCOME.md、tile-panel-A05.jsonはREADY.mdのnot_before入力を使用。比較GUIは模擬DOMでスクリプト実行、1画像差と4860件の参照を検査し、実ブラウザ外観は未確認。テスト159+9+5件合格。

~~~powershell
python g28/motion/stamp_phase.py sp20.json A05 A04 D02 A01 A03 D03 C01 F01 G01 G3A03 G3A04 G3A05 G3A06
python g28/motion/stamp_replay.py sp20.json opening-income.json income-ines_income.json stamp-score.json direct-tile direct-periodic direct-imprint direct-imprint-active
foreach ($m in 'tile','periodic','imprint','imprint-tile','imprint-active') {
  python g28/motion/benchmark.py "direct-$m" "$m-benchmark.json"
  python g28/motion/prefix.py "direct-$m" "$m-prefix.json"
}
python g28/motion/paired_motion.py paired-stamp-active.json tile-prefix.json imprint-prefix.json imprint-active-prefix.json
python g28/motion/selection_audit.py imprint-active-audit.json direct-imprint-active
python g28/motion/pulse_cancel.py pulse-observed.json stamp-cancels.json direct-imprint-active
python g28/motion/viewer.py tile-panel-A05.json A05 103 direct-imprint-active
python -m unittest discover -s g28/motion
python g28/test_revision.py
python g28/test_fish_return.py
~~~

