# イネスS2終了後の通常弾と初撃拘束

## 発射・着弾の観測

CANCEL_WINDOW.mdの続き。条件付きnot_before入力。調査中のD02、D03、A05、G01、F01、A04、C01の後にA01、A03を追加した。追加2本も過去の検証で使っており、独立な未知チャートとは扱わない。

mountainの再生区間で91秒以降、イネスの手の右に現れる菱形の弾を照合。A04の4997コマをグレースケールの参照とし、正規化相関0.60以上の画像を抽出。9本とも3発、連続する初出は各28コマ差。初出を発射候補、弾の先端にピンクの光が出るコマを着弾候補とした。各録画の1・2発目は初出から4コマ後、A05の初弾のみ5コマ後。3発目は別の演出が重なるため着弾比較を全件保留。knives.jpgは上記順、各行の左7コマが初弾、右7コマが2発目。画面上の初出と内部時刻は1〜数Fずれ得る。敵の同定は未確定。

## 変更

実験用direct-local-bounce-transitionとdirect-nerve-bounce-transitionでMuMuから抽出済みのintro_timing.jsonとally_timing.jsonを併用。イネスのSkill_2_Begin 5Fを次の攻撃までの最短待ちに使い、通常Attack 14F、Combat 10F、S2両動作14Fを30Fのクリップから算出。周期より長い場合だけ短縮する既存のclip_timesを利用。各動作の数値は抽出値、5F全体を待つことは仮説。攻撃中断のクールタイム、標的消失時の再試行、小数ダメージ、速度10の弾は変更なし。比較用に-knivesは攻撃モーションのみ、-beginは開始待ちのみを適用する。

D02のlocal-bounceではS2最終発射90.500秒の後、90.767秒にもう一度開始、90.900秒に中断。クールタイム中のため通常攻撃は91.333秒に開始し91.733秒に発射。併用時は90.633秒の発射後、次の開始が90.933秒となりS2終了を越える。通常弾は91.367秒に発射、91.500秒に着弾。観測は91.340秒、91.474秒。録画別補正は使用していない。

## 定量比較

予測はS2終了後の先頭3発を順に対応。観測窓を越えた3発目も時刻誤差に含め、窓内発数は別に計数。各欄は絶対誤差中央値 / P90、単位F。最初の7本。

|local-bounceに追加|発射21発|着弾14発|91〜93.59秒内の発射|
|---|---:|---:|---:|
|なし|12.82 / 15.82|12.83 / 15.81|14|
|攻撃イベントのみ|13.82 / 16.82|13.83 / 16.81|14|
|開始待ちのみ|全7件で配置DP不足|計測不可|不成立|
|併用|1.82 / 4.82|1.83 / 4.81|21|

追加2本の発射6発は14.80 / 16.80から3.80 / 5.80、着弾4発は14.80 / 16.80から3.80 / 5.80。全9本では発射27発が12.82 / 16.78から1.82 / 5.78、着弾18発が12.83 / 16.79から1.83 / 5.79。発射窓内18→27。2系統とも発射・着弾誤差は同じだが、D02の通常初弾の標的は併用時localとnerveで異なる。

## 後続の回帰

D02のlocalでは通常弾より前に既に差がある。敵#13への初撃拘束は72.533→72.167秒。旧案94.133秒は#15が#13より残距離0.02717マス短く、94.633秒に#15を拘束。併用時は94.667秒の判断で#13が#15より0.02620マス短い。#15と#14が連続してブロックされ、95.767秒と95.833秒に麻痺中断。95.6秒に狙った#15が発射前に消え、95.8秒に再攻撃を開始する。これらの番号は予測内のみ。

7録画の上段の2580表示と同値で±5Fの中断は7/28→9/28。A04とC01の11体目撃破誤差は約86〜88F遅れから約1〜4F遅れへ改善。残る5本は約1〜4F早めから約84〜89F早めへ悪化。分岐するべき標的順位を全件一方に倒している。上流の初撃拘束と移動を検証する必要がある。

固定38チャートの親子共通区間で撃破数・DPの絶対誤差合計はlocalが129→135、563→559、nerveが131→144、602→560。localの評価用G01の撃破数誤差合計8→11。固定入力の有効数はlocalが25→25、nerveが25→26。勝利確認なし。G3の全比較条件共通3079点でlocalの撃破数・DP・枠の誤差合計は54/750/5→55/700/19。D02の105.25秒まで詳細ログなし、交互実行で初回を除く6回の中央値313.73→314.16ms。既定変更は保留。

## 再現

実験ディレクトリの既存環境で空の出力先を使用。scoreには同梱のg3-131-inputs.jsonを置く。7本の中断観測はcancel_window.pyで生成。比較HTMLはD02の2条件とも模擬DOMで全ボタン、103コマのシークを確認。実ブラウザでの外観は未確認。

~~~powershell
$d = "g28/motion"
$o = "transition-results"
python -B -X utf8 $d/cancel_window.py observe $o
python -B -X utf8 $d/ines_transition.py observe $o
python -B -X utf8 $d/ines_transition.py audit $o
foreach ($m in "local-bounce","local-bounce-transition") {
  python -B -X utf8 $d/transition_panel.py D02 $o/knives.json $m "$o/D02-$m.html"
}
foreach ($m in "tile","local-bounce","local-bounce-knives","local-bounce-begin","local-bounce-transition","nerve-bounce","nerve-bounce-transition") {
  python -B -X utf8 $d/benchmark.py "direct-$m" "$o/$m-benchmark.json"
  python -B -X utf8 $d/prefix.py "direct-$m" "$o/$m-prefix.json"
}
python -B -X utf8 $d/ines_transition.py score $o
python -B -X utf8 -m unittest discover -s g28/motion
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/test_fish_return.py
~~~

236+9+5件通過。
