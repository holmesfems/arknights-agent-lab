# イネスの投射と斬撃　2026-12-16

## 実装と出典

direct-ines は direct-pulse を土台にした検証候補。g28/replay.py の --apk-motion --ines-motion で有効になる。通常起動と既存モードは変更していない。比較画面の攻撃欄とイベント欄に投射・斬撃の区別を追加し、対象を選択した際にも targets 配列内の攻撃開始と発射失敗が表示されるようにした。

提供APK char_4087_ines の Modes/Default/Body と Modes/S2/Body は、いずれも Attack と Combat を持つ。両方とも _waitForAttackEvent=1、_preDelay=0、_animKey はそれぞれ Attack、Combat。Attack に projectile_chr_ines_normal、projectile_chr_ines_s2 の指定があり、各ロジックの _speed は10。Combat に弾の指定は確認できなかった。

S2装備のイネスについて、攻撃開始時に自分が対象をブロックしていれば斬撃で発生時に直接命中、それ以外は速度10の追尾弾と仮定。通常時は既存の ally_windup 0.4秒、S2中は従来の0.5秒を攻速補正して30Hzで切り上げ、従来の総遅延は加えない。前隙とモーション選択条件はAPKからの確定値ではない。標的消失による発射失敗とスタンによる中断の区別を維持。

## 画像からの照合

ines_modes.json は各録画で紫の細い投射と弧状の斬撃が現れる画像番号範囲を順に記録。元動画を切り出して目視した。例としてA05の画像5206〜5207と5237〜5238、C01の5248〜5249と5276〜5277。発光開始は内部発射イベントの代理で、画像の前後1〜2F、操作時計、他の攻撃の重なりに不確実性がある。画像から敵個体は確定できない。

9録画の入力には READY.md の not_before を適用。各観測の中点から0.5秒未満の最も近い発射を重複なく対応。旧候補の通常攻撃は発射ログが無いため予定時刻を用い、発射失敗と中断分は除外した。新候補は発射済みを確認。数値は絶対誤差の中央値 / P90、単位F。

|観測|direct-pulse予定|direct-ines発射|新候補の種別一致|
|---|---:|---:|---:|
|95秒付近の投射|2.10 / 2.76|2.10 / 2.76|9/9|
|96秒付近の斬撃|5.09 / 8.93|2.30 / 5.76|0/9|

旧候補はA05など7本で95.867秒に攻撃準備中の標的が倒れ、95.9秒に発射失敗と再攻撃が同時に記録された。中断された発射予定を比較に使うと時刻だけが近くなる。新候補の96秒付近は全て投射判定で、斬撃としての精度改善とは言えない。予測上の最初のブロックが96.067〜96.2秒で、斬撃に相当する攻撃の開始より後になる。

## 連鎖する差

A05では両候補の初撃拘束は35秒台で既に1F異なる。抜山への初撃拘束は71.967→72.100秒に遅れる。先行する攻撃と敵の残距離が変わり、旧候補の95.267秒のクヒツム1体の拘束に対し、新候補は94.333秒と95.267秒に別個体を拘束。いずれもブロックに届かず、麻痺による撃破を逃す。10体目の予測は9本中5本が100秒になり、PULSE.md と同じ9本で絶対誤差中央値1.29→115.59F、P90は124.02→125.30F。発射・着弾位置や移動速度、攻撃開始時の対象選択、ブロックのタイミングの差を引き続き検証する必要がある。

固定時刻38件の操作成立は25→26。D03は操作不成立から敗北に変化した。共通1645点の撃破数絶対誤差合計151→153、うち未調整186点は9→11。DPと配置枠は1320と42で変化なし。入力エラー後を含む1946点の撃破数診断は278→293。38件の実測合計は36.68→33.68秒、負荷が異なる単回値。回帰のため既定採用を見送る。

## 再現

実験ディレクトリから実行。録画フレームと予測ログは比較専用。

~~~powershell
$d = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
python -B -X utf8 g28/motion/ines_modes.py "$d/observed.json"
python -B -X utf8 g28/motion/counter_wave.py "$d/wave.json"
foreach ($m in 'direct-pulse','direct-ines') {
  python -B -X utf8 g28/motion/benchmark.py $m "$d/$m.json"
  python -B -X utf8 g28/motion/prefix.py $m "$d/$m-prefix.json"
}
python -B -X utf8 g28/motion/paired_motion.py "$d/paired.json" "$d/direct-pulse-prefix.json" "$d/direct-ines-prefix.json"
python -B -X utf8 g28/motion/viewer.py g28/ranged/calibrated/A05.json G3A05 117.99 direct-ines "$d/ines.html"
python -B -X utf8 -m unittest discover -s g28/motion
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/test_fish_return.py
~~~

102+9+5件成功。別試行G3A05のHTMLはNodeで投射・斬撃表示、録画3877枚への参照を確認。実ブラウザでの外観は未確認。
