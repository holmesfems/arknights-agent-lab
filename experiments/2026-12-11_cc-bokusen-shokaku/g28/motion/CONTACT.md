# 挟潮・来の接近と攻撃範囲　2026-12-16

通常起動と --apk-motion の既定 direct-retry は維持。実験用に direct-capture を基にした direct-tangent（--apk-motion --tangent-motion）、さらに判定円を使う direct-contact（--apk-motion --contact-motion）を追加。通常弾を変更する direct-orb は含まない。

## APK

colliders.py は提供APKの固定編成13人のcharpackと btl_pfb_tokens_0、btl_pfb_tokens_4、enm_pfb_base_ を読み取る。本体のUnity CircleCollider2Dでレイヤー10、トリガー有効、オフセット0、拡大縮小なしのものをactor_radii.jsonへ出力した。13人と召喚物等11件は全て半径0.25。別のレイヤー12の探索用らしい大きな円は含めていない。再抽出してハッシュ一致。対象ステージ敵の同版専用prefabはまだ不足している。

direct-contact では敵の遠距離索敵円と味方本体の円の接触を仮定。対象に該当データがなければ中心判定。飛行時は従来どおり発射点から着弾点までの距離を使う。録画から推定した停止39Fと半径0.3の固定は自動承認レビューで録画への合わせ込みのリスクを指摘され、実装から除外。APKから得た半径の用途は未確定。

## 幾何計算

既存の斜め進入に加え、地上で直角に曲がった後に2マス以上直進する区間を対象にした。直進長L、既存の通行幅に対応する a = diagonal_entry とすると、角の aL/(L−a) 手前から直進区間の端へ向かう。進行方向にaだけ進んだところで内側の角から両軸0.5−aの余白を確保する。中間点は同じ直線上に置き、残距離も更新。必須チェックポイントや待機で区切る。地形変更後は今いる辺を戻る場合に、必須でない端点まで一度歩く処理を省く。単一マスの短い連続コーナーは未解決。

## 映像との比較

3本の普通画角で、赤橙の敵HPバー左端に26px、上端に−22pxを加えて既存の射影で概算した。発射マーカーの前後0.16秒で観測した先頭候補の中央値と、シミュレーションでトラゴーディアに最も近い挟潮・来の中心を比較。映像はバーの重なり、角度、1〜数pxの誤差、個体取り違えがあり得る。標的一致の証明にはならない。

|録画|録画発射→接触 秒|推定距離 マス|位置誤差 capture→contact マス|contact 照準開始 秒|
|---|---|---:|---:|---:|
|A03|112.134→112.500|2.289|0.690→0.219|113.400|
|A04|112.165→112.565|2.304|0.671→0.208|113.367|
|A05|117.050→117.450|2.280|0.760→0.322|なし|

位置の改善は経路変更による。索敵半径2の中心判定では3本とも照準なし。判定円込みでもA03・04は実機の発射後に照準を開始し、113.55秒で比較終了。A05は114.9秒に檻が標的となりトラゴーディアへの弾が出ない。実機と対応する発射は0/3。発射がない場合は着弾誤差を0と扱わない。

A03・04・05の画面右下のHPバーが縦403〜405pxに留まった観測窓は69.287〜70.620、69.319〜70.686、69.320〜70.653秒。書き込み付近の停止候補。表示の量子化や他の行動もあり、内部停止時間は確定していない。書き込みと同時のクールタイムや待機処理は未変更。次に検証すべき差は、既に98秒時点で異なる3体の間隔、地形変更時の斜め移動中の折り返し、A05の神経損傷と檻による捕捉。

## 回帰判定

38チャート。1946点は操作不成立後を含む診断。共通1637点は5モデルが全て操作成立中の同一時刻。

|モデル|操作成立|1946点 撃破数誤差合計|共通 撃破数 / DP 絶対誤差合計|未調整178点 撃破数 / DP|
|---|---:|---:|---:|---:|
|old|20|353|158 / 1386|4 / 219|
|direct-retry|20|325|151 / 1176|4 / 195|
|direct-capture|24|313|147 / 1308|4 / 210|
|direct-tangent|25|284|151 / 1317|6 / 210|
|direct-contact|25|284|151 / 1317|6 / 210|

未調整群の回帰があり採用保留。A03〜06で最初の操作ログ上の撃破数差は109.46〜109.58秒。A05の9組の絶対誤差中央値 / P90 は発射1.66 / 12.59F、着弾2.34 / 14.00F。上段のトラゴーディアS3は12件3.46 / 4.20F。別7録画のイネスS2は81発一致、2.96 / 6.47F。全体勝敗と個体別の全攻撃は未検証。

A05を117.99秒まで30Hzで実行。詳細ログ無効、順序を反転し各6回の中央値はold 0.367秒、capture 0.386秒、tangent 0.398秒、contact 0.400秒。半径取得のキャッシュ追加後、38チャートのtrialと集計値が追加前と一致。52+9+5件のテストに合格。

## 再現

実験ディレクトリで既存録画キャッシュ、NumPy、OpenCV、UnityPy 1.25.4を使う。比較HTMLは既存のローカル画像に依存。Nodeで描画処理の模擬実行を確認。

~~~powershell
$d = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
python -B -X utf8 g28/motion/colliders.py "$d/colliders.json" "$d/actor_radii.json"
python -B -X utf8 g28/motion/approach.py "$d/approach.json"
foreach ($m in 'direct-retry','direct-capture','direct-tangent','direct-contact') {
  python -B -X utf8 g28/motion/benchmark.py $m "$d/$m.json"
  python -B -X utf8 g28/motion/recount.py "$d/$m.json"
  python -B -X utf8 g28/motion/prefix.py $m "$d/$m-prefix.json"
}
python -B -X utf8 g28/motion/paired_motion.py "$d/paired.json" "$d/direct-retry-prefix.json" "$d/direct-capture-prefix.json" "$d/direct-tangent-prefix.json" "$d/direct-contact-prefix.json"
python -B -X utf8 g28/motion/contact_perf.py "$d/perf.json"
python -B -X utf8 g28/motion/viewer.py g28/ranged/calibrated/A05.json G3A05 117.99 direct-contact "$d/contact.html"
python -B -X utf8 -m unittest discover -s g28/motion
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/test_fish_return.py
~~~
