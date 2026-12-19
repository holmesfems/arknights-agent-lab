# 斜め移動の出口と麻痺中断　2026-12-16

PULSE_BARS.md の続き。既定は維持。Goal未達。A05はパネル録画で、G3A05とは別。

## 映像からの経路推定

exit_bend.py は16本で短いHPバー左端を追う。r6/foot.py の射影を使い、原寸の左端に横42px、縦−41pxを加えた点を足元の近似とした。幅約84pxと、3行目の直進区間のバー上端y=498付近からの仮定。各±5pxの感度も出力する。内部位置の直接測定ではない。

斜め区間とその次の区間で x を y の一次関数として独立に回帰した。傾きの中央値は1.393と0.189。交点中央値は(3.457, 2.291)。5本で形状を検討し残りも同じ方法で測った。経路の後半は縦の直線から外れる。既存の0.4マス手前から入る処理と同じ距離で斜め移動を終え、次の直線の終点へ進む仮説では交点(3.4,2.286)、後半の傾き0.175。後半の同じ高さで水平位置の誤差中央値を録画ごとに取り、16本の中央値は0.338→0.050マス。カメラとHPバー基準の不確かさを含む。

## 比較した処理

- direct-mag-disk が比較元。direct-bend-disk は斜めの出口だけを変更。direct-bend はパルスを中心判定に戻して出口を変更。
- direct-tile はブロックを味方マスと敵円の接触で判定。既定の0.69マスの中心間距離を使う代わりに、通常の敵半径0.1でマスの辺から0.1以内、角では最近点までの距離を見る。半径は大陸版追加リソース enemy_colliders.json と一致する。ブロックにこの円を使うことは仮説。トークン、山、正の attack_block_radius 指定は既存処理。
- direct-bend-tile は両変更。経路処理では地上の1マス斜め移動の後に同じ向きの成分がある直進が続く場合に限り、必須点、待機、ワープを残して残距離を更新。実機と同じ残距離順位になるかは未確認。録画の時刻や敵個体による分岐なし。

|候補|固定入力成立|撃破数MAE|DP MAE|配置枠一致 / 1946|G3A05秒|
|---|---:|---:|---:|---:|---:|
|mag-disk|25/38|0.15622|0.62795|1863|0.367|
|bend-disk|20/38|0.15416|0.67472|1894|0.373|
|tile|25/38|0.13720|0.51131|1889|0.371|
|bend-tile|21/38|0.14594|0.60740|1894|0.371|

1946点には入力不成立後の診断を含む。実行時間は詳細ログなし、117.99秒まで交互6回の中央値。mag-disk と tile の共通の入力成立区間1626点では、撃破数絶対誤差合計157→141、DP 571→553、配置枠不一致59→53。holdout 177点の同じ順は6→4、72→72、2→0。操作可否の集計が同じでもseven23は敗北から119.66秒の檻欠落による入力不成立へ、G01は119.55秒のイネス不在から入力成立後の敗北へ変わった。G3A03〜06の観測末までの撃破数14、14、15、16と漏れ0、最初のHUD不一致109.58、109.46、107.29、105.19秒は両候補で同じ。

## 攻撃への影響

ice_bb9fbe… の抜山では経路変更でブロックが82.533→81.833秒、攻撃開始時の速度72→79、初回麻痺83.100→82.400秒。次の麻痺で死亡する時刻88.400→87.233秒。イネスのS2によるDP獲得が14→12回となり117.88秒に石を置けなくなる。操作ログと予測を用いた原因分析。該当iceの連続録画は確認できない。

pulse_cancel.py で9本の mag_wait 区間の長いHPバーの停止と、mantra_s3 区間の赤い数字を測った。停止判定は後方のバーが移動後の高さ付近に3画像連続で達した先頭。84秒台の停止は目視でも確認。マゼランのスキル発動を周期の起点とする既存パルスに対して絶対誤差中央値5.16F、P90 9.99F。配置起点に戻すとA05の麻痺回数は近づくが、移動中の84.4〜84.8秒の説明がつかず採用していない。

赤色の強度を測り、A05で目視した2580表示を含む範囲で3画像以上続く群を抽出。数字のOCRや被弾者の特定ではない。A03、A04、C01は26〜29画像にわたる重複候補で発数評価から除外。残り6本で別々の2群。A05は95.847と96.7465秒。4候補ともこの6本で同じ窓の麻痺中断数が2回となった例は0。tileは6本中1本しか中断がなく、A05で97.500秒。bend-disk の初回誤差中央値は18.99F。第10撃破の9本の中央値はmag-diskとtileが3.20F、bend-diskが91.11F。撃破時刻が近くても麻痺と標的の一致は未確認。D02、F01、G01で第8撃破前の拘束が1攻撃早い差も残る。次の優先課題は残距離順位の更新時点と、ブロック直前にイネスが拘束した対象の実機照合。

## 再現

実験ディレクトリで既存の録画と依存関係を使用。pulse8-stop.json は PULSE_BARS.md の手順で生成。cancel_marks.json は pulse-observed.json の各録画から window、marks、clear の3項目を抽出。GUIには録画の画像番号と麻痺中断・撃破を別々に表示し、不明な対象は結び付けない。詳細ログ時のイネスの複数候補も残距離順位を表示。A05はREADY.mdのnot_before条件付き。GUIの画像はローカルキャッシュに依存する。模擬DOMで時刻ジャンプ、順位56件、画像4860件の参照を確認。実ブラウザ外観未確認。

~~~powershell
python g28/motion/exit_bend.py pulse8-stop.json exit-fit.json
python g28/motion/pulse_cancel.py pulse-observed.json pulse-cancels.json direct-mag-disk direct-tile direct-bend-disk direct-bend-tile
foreach ($m in 'mag-disk','tile','bend','bend-disk','bend-tile') {
  python g28/motion/benchmark.py "direct-$m" "$m-benchmark.json"
  python g28/motion/prefix.py "direct-$m" "$m-prefix.json"
}
python g28/motion/selection_audit.py tile-audit.json direct-tile direct-bend-tile
python g28/motion/viewer.py tile-panel-A05.json A05 103 direct-tile
python -m unittest discover -s g28/motion
python g28/test_revision.py
python g28/test_fish_return.py
~~~

replay.py は --apk-motion と --tile-motion、--bend-motion、--bend-disk-motion、--bend-tile-motion のいずれか。テスト152+9+5件合格。

