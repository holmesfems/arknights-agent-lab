# トラゴーディアの潜在と神経損傷の初回周期　2026-12-16

FISH_LINE.md の続き。既定は維持。再現用の独立候補と録画測定を追加した。

## 根拠

g28/battle.json は trago_potential=3 で周囲・直撃とも+0.03。r7/TRAGO.md は固定編成の手持ちを潜在2と記録。15コストだけで潜在2と3は区別できないため、手持ちの記録を根拠に2を採用した比較。r7/TICK.md は別の録画で継続損傷の初回だけが2〜3録画コマ後の仮説を検討。2Fまたは3F後として、以降の1秒周期と再命中で時計をリセットしない処理を維持。スキル中に付与した新しい継続損傷にのみ適用。実機の内部Fは未確定。

既存の周囲半径1.6はg25_next/REPORT.mdでデータの1.3に幅0.3を足した仮説。直接の攻撃範囲とは別。新案では攻撃設定のelement_radiusをそのまま使う。スキルの前隙は提供APKで確認した0.2秒、直接命中のまま。モデルへの潜在や半径の明示は優先する。

## 実機照合

nerve_window.py はFISH_LINE.mdで横の発光を拾えた9本のうち、スキル操作が異なるG3A05、06を除く7本を比較。D02で観測窓を検討。106.7〜107.3秒の上段の紫光と、112.25〜113.25秒の下段の明るい稲妻とその下の発光を別に抽出。白色の強度だけでは斬撃も拾うため、上段は紫成分が2画像連続した先頭を採用。A04の下段は稲妻が出た画像で下の光が弱く、次の画像でも光が強いことを条件に初期の閾値を緩めた。7本は測定法の調整にも使用。表示の遅れ、手動操作間の時計の段差、複数の攻撃の重なりがある。上段の領域は実機の標的個体の同定ではなく、下段の発光と対象の対応も仮説。通常攻撃全体の精度目標とは区別する。

|direct- 以下の候補|107秒台に上段を攻撃|上段の差 中央値/P90 F|下段の差 中央値/P90 F|固定入力成立 /38|撃破数MAE|DP MAE|
|---|---:|---:|---:|---:|---:|---:|
|stone-rank|0/7|対応なし|49.03/51.44|19|0.21377|0.64543|
|potential 潜在2のみ|7/7|1.00/3.00|22.97/23.85|23|0.19373|0.61922|
|nerve2 潜在2、初回2F|0/7|対応なし|47.03/49.54|21|0.20966|0.65725|
|nerve-area 潜在2、初回2F、半径1.3|7/7|1.00/3.00|1.05/2.43|19|0.20812|0.85303|
|nerve-area3 同上、初回3F|7/7|1.00/3.00|1.97/2.85|19|0.23587|0.84121|

D02では92.967秒の巻き込み距離が1.310マス。nerve2で抜山の累計は105.5秒に907.71、105.567秒に983.65、106.567秒に1059.58。爆発中のため次の攻撃が魚に移る。nerve-areaでは巻き込みが1つ減り、107.1秒の直撃で抜山が爆発。録画の紫光は107.033秒。魚への初撃が108.7秒に移り、その後の爆発は112.767秒。録画の稲妻は112.731秒。撃破時刻や敵番号での補正なし。

## 回帰と限界

固定入力の1946点には操作不成立後の診断を含む。tile、stone-rank、potential、nerve2、nerve-area、nerve-area3の共通成立1622点ではstone-rankからnerve-areaで撃破数誤差合計165→152、DP 688→698、配置枠不一致48→55。既存holdout 178点では11→5、72→72、0→1。tileの全体129、549、42には届かない。反復評価済みのため新規チャートへの証明はない。D02は(6,3)の檻が113.767秒に2体を捕捉、浪裏玄跳が114.133と116.633秒に攻撃し破壊。118.3秒に(5,3)の檻へ移り119.66秒の(6,3)解除が不成立。実機の被弾者、再生成、捕捉と麻痺の順を要検証。第11撃破の3録画での誤差中央値85.8Fも残る。

stone-rank、potential、nerve-areaのstrict_outcome時間切れ/入力不成立/敗北は17/14/7、20/12/6、17/17/4、勝利なし。trial.validとは異なる。G3A05の117.99秒まで詳細ログなし各6回中央値0.370、0.371、0.372秒。新候補で詳細ログを有効にするとトラゴーディアの標的順位と神経損傷が確認可能。GUIに予測命中・爆発・録画の発光位置へのジャンプを追加。A05はnot_before条件付き。模擬DOMで新案の11箇所のジャンプ、順位26件、4860画像の参照を検査。実ブラウザ外観は未確認。

## 再現

FISH_LINE.mdの手順でline111.jsonを生成。color107.jsonに既存の観測があれば再利用するため、再抽出には未使用の出力名を指定。nerve_marks.jsonはcolor107.jsonの各録画からupper、lowerのみ保存。テスト165+9+5件合格。

~~~powershell
python g28/motion/nerve_window.py line111.json color107.json direct-stone-rank direct-potential direct-nerve2 direct-nerve-area direct-nerve-area3
foreach ($m in 'tile','stone-rank','potential','nerve2','nerve-area','nerve-area3') {
  python g28/motion/benchmark.py "direct-$m" "$m-benchmark.json"
  python g28/motion/prefix.py "direct-$m" "$m-prefix.json"
}
python g28/motion/paired_motion.py paired-area107.json tile-prefix.json stone-rank-prefix.json potential-prefix.json nerve2-prefix.json nerve-area-prefix.json nerve-area3-prefix.json
python g28/motion/selection_audit.py nerve-area-audit.json direct-nerve-area direct-nerve-area3
python g28/motion/viewer.py tile-panel-A05.json A05 117 direct-nerve-area
python -m unittest discover -s g28/motion
python g28/test_revision.py
python g28/test_fish_return.py
~~~

