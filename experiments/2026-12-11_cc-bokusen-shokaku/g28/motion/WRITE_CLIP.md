# 挟潮・来の書き込みとウァンの石

2026-12-16。INK.md、MUMU.md、CAGE_WINDOW.mdの続き。いずれも比較用。既定値を維持。

## データの区別

- 大陸版MuMuの enemy_10167_tjgsfj_2/Skills/write は _animKey=Skill、_waitForAttackEvent=1、_recalculatePlaybackSpeed=0。大陸版と日本版のBlack_SkillはOnAttack 20F、全長35F。大陸版ベイクも20F。版はwrite_clip.jsonに記載。提供APKの演出用Glowの0.6秒とは別。日本版のスキルPrefabは今回の確認範囲外。
- direct-write-event はdirect-nerve-areaを基に20Fで文字を確定し、そこで移動再開。direct-write-clip はさらに15F移動・通常攻撃を保留。後隙を全て使うか、確定前の中断、確定時のマス再検査は仮説。待機中の経路タイマーは継続。比較GUIには書き込み開始・文字確定・書き込み終了を追加。
- direct-write-line はclipに、石の直線幅1マスと敵半径reachを加える仮説を適用。半幅0.5+0.1。敵半径はenemy_colliders.jsonに整合、攻撃範囲への適用は未確定。line_radiusの明示値を優先。操作チャートや敵番号による分岐なし。

## 実機7本

D02、D03、A05、G01、F01、A04、C01。35.1〜36.5秒の右側で、全7本各42画像に幅60〜94pxの長い橙バーが1本。重なりや表示の有無から命中数を断定できない。従来半幅0.7では34秒台の2体目への命中が操作時刻と丸めで分かれる。0.6ではこの区間で2体目が未被弾となる。

writer_spacing.py は各時刻の±0.2秒から3本の独立したHPバーを識別できる画像を5枚以上要求。左端+42px、上端−41pxを足元と仮定し射影、縦位置順の中央値と予測を比較。隣接する2組の間隔も比較。個体番号は対応付けない。画角、HPバーの基準、記録時計のずれは残る。値は平均絶対誤差（マス）、各欄は縦位置 / 間隔。

|時刻と本数|nerve-area|write-event|write-clip|write-line|
|---|---|---|---|---|
|84秒 7|.192 / .266|.161 / .294|.142 / .320|.041 / .040|
|91秒 7|.179 / .259|.156 / .288|.150 / .309|.039 / .031|
|97秒 7|.180 / .258|.157 / .286|.155 / .310|.050 / .031|
|103秒 6|.183 / .248|.158 / .274|.131 / .294|.046 / .043|

## 回帰と影響範囲

|候補|固定操作成立 /38|撃破MAE|DP MAE|配置枠一致 /1946|右檻の初出現5F以内 /7|
|---|---:|---:|---:|---:|---:|
|tile|25|.1372|.51131|1889|0|
|nerve-area|19|.20812|.85303|1780|7|
|write-event|18|.19887|.67112|1827|7|
|write-clip|18|.18294|.65416|1842|5|
|write-line|18|.19990|.65879|1842|0|

固定操作不成立後を含む診断。5候補の共通成立1614点ではnerve-area→write-lineの撃破絶対誤差合計148→150、DP 698→698、配置枠不一致55→42。既存holdout 178点は撃破5→7、DP 72→72、配置枠1→0。繰り返し使用済みの群で未知チャートの保証はない。D02を117秒まで30Hz、詳細トレースなし、各1回準備後6回交互実行した中央値はnerve-area 375ms、write-clip 375ms、write-line 371ms。速度改善を示す差とはみなさない。

D02ではnerve-areaの右檻の初消失までに更新処理が発生せず、更新による再照準は初消失の差を説明しない。write-lineでは111.5秒に操戈が挟潮・来に吸収され、113.5秒にトラゴーディアが操戈から挟潮・来へ標的変更。同時に神経損傷が爆発し、初被弾は114.133→113.867秒（録画のバー出現114.152秒）。7本の初出現誤差中央値8.52F、P90 11.91F。再出現の予測は0/7。次の検証対象は操戈の強化上限、接触判定、魚との位置関係と範囲内の神経損傷。発射・着弾の正解をHPバーから直接同定していない。新候補の既定採用は見送り。

## 再現

実験ディレクトリ、MUMU.mdのメタデータと既存の録画環境を使用。新規の出力先を指定する。spacing.jsonとmarks.jsonは既存ならキャッシュ扱い。

~~~powershell
python g28/motion/write_clip.py cn-verified.json jp-verified.json write_clip.json
python g28/motion/writer_spacing.py spacing.json writers.json direct-nerve-area direct-write-event direct-write-clip direct-write-line
python g28/motion/cage_window.py marks.json cage.json direct-nerve-area direct-write-event direct-write-clip direct-write-line
foreach ($m in 'tile','nerve-area','write-event','write-clip','write-line') {
  python g28/motion/benchmark.py "direct-$m" "$m-benchmark.json"
  python g28/motion/prefix.py "direct-$m" "$m-prefix.json"
}
python g28/motion/paired_motion.py paired.json tile-prefix.json nerve-area-prefix.json write-event-prefix.json write-clip-prefix.json write-line-prefix.json
python g28/motion/viewer.py tile-panel-A05.json A05 117.5 direct-write-line
python -m unittest discover -s g28/motion
python g28/test_revision.py
python g28/test_fish_return.py
~~~

リプレイ用フラグは --apk-motion と --write-event-motion、--write-clip-motion、--write-line-motion のいずれか。単体試験176+9+5通過。A05はNodeの模擬DOMでマーカー、書き込み3組のログ、画像4860枚の参照、1コマ送りを確認。ブラウザでの外観は未確認。
