# イネスS2の切替と檻の引き寄せ

2026-12-16。MUMU.mdの続き。全候補は実験用。既定の計算は維持。攻撃時刻と標的の同時再現が不十分なためGoal未達。

## 観測の区別

A05とG3A05は別の録画。9本の比較はA05、D02、A01、A03、A04、C01、F01、D03、G01。READY.mdのnot_beforeを使用し、元の期限までにSPが貯まることを要求する条件付き診断。38本の比較は入力変更なし。A05は観測法の検討に使い、holdoutにも同じ操作系列が含まれるため、独立な未知チャートへの汎化を断言しない。

## 仕様候補

- direct-allyは前回のイネス通常14F、近接10F、S2中14Fを使う比較基準。ゲーム内では周期による短縮あり。direct-rescaleではS2終了時の残りクールタイムに終了前の攻速/通常攻速を掛ける。中断時も周期を保持。既に準備完了なら待ちを増やさない。経過率を保つ仮説。
- direct-stealは攻速上昇をS2の有効命中時に移す。対象の残り奪取枠と自身の上限を考慮し、発射失敗で以前の命中分を巻き戻さない。共通処理では通常弾がS2開始後に着弾しても以前の奪取量を減らさないよう修正。速度が0の通常プロファイルで負の差分を算出する可能性があった。S2の終了後に飛行中のS2弾が命中するとDPは加算、攻速奪取はなし。実機仕様は要確認。
- direct-introはMuMu大陸版の前後Spine両方で一致したSkill_2_Begin 5Fを発動後の攻撃待機に使用。Skill_2_End 20Fは表のみ。開始・終了モーションが攻撃を必ず止める根拠は得ていない。
- direct-pullは引き寄せで敵の次の移動先までの距離が変化した分を残経路長に反映する。待機を飛ばし、再出現や経路なしで打ち切る。既存のランダムな引き寄せ先と経路は維持。direct-pull-baseはincomeとの組合せ。direct-pull-dualは敵モーションも導入。direct-pull-steal、direct-pull-rescale、direct-pull-introはそれぞれの変更を併用。direct-fullcycleはpull-dualとrescaleを併用。詳細ログ時はpull、expiry_cycle、steal_speedを記録。GUIでも距離差と再攻撃の変更を表示。
- enemy_colliders.pyで大陸版更新データの8種のルートCircleCollider2Dを抽出。全種で半径約0.1、オフセット0、等倍、トリガー有効。7種がレイヤー9、餉事は28。味方の0.25とは別。攻撃の範囲判定に利用する証拠は不足。reachを0.1にする予備試験ではA05、A04、A03、C01、D02の10体目の遅れが解消せず、モデルへの採用は保留。

## 最初の分岐とその影響

A05の49.5秒に檻が抜山を引き寄せ、次の移動先までの距離が0.20436マス短くなった。残経路長は元の4.26663に対し更新後4.06227。この差で2体の抜山の標的順が入れ替わり得る。pullのみではA05の10体目は99.267秒まで遅れる。檻の乱数だけを0〜7で変えた9本×8試行では、10体目絶対誤差中央値/P90はallyの82.2/86.19Fからpullの6.02/102.81F。中央値の改善と引き換えに裾が悪化。乱数試行は録画の独立標本に数えない。

A05のrescaleでは91.033秒にS2が終わり、準備完了が91.467から91.748秒に移る。95.10秒にイネスが後続を拘束し、先行個体は95.567秒にブロック。95.867秒の攻撃が麻痺で中断され、マントラのダメージで撃破される。直前のイネスの攻撃は発射前に対象消失、95.9秒に再試行。9本の10体目絶対誤差中央値は1.10Fまで下がるが、11体目は観測できた3本で95.8Fまで悪化。別の原因が残る。

## 固定38本と条件付き9本

1946点は操作エラー後の診断を含む。10体目は9本のHUD変化の先頭と時刻順に対応。単位F。欠測および表示遅延のため内部撃破時刻の正解ではない。

|direct-以下|入力成立|撃破数MAE|DP MAE|10体目 中央 / P90|
|---|---:|---:|---:|---:|
|ally|26|0.15262|0.41161|82.20 / 86.19|
|steal|26|0.15262|0.41213|82.20 / 86.19|
|pull|26|0.15057|0.42857|6.02 / 102.81|
|rescale|26|0.14543|0.41470|1.10 / 8.41|
|pull-rescale|26|0.14594|0.43114|3.20 / 14.81|
|intro|22|0.15519|0.51336|123.81 / 127.19|
|pull-intro|22|0.14337|0.51387|8.11 / 18.83|

paired-cycle.jsonは観測、旧版、income、ally、steal、pull、pull-steal、rescale、pull-rescaleの順。操作成立中の共通1653点の撃破数/DP絶対誤差合計は旧版166/1396、ally 163/596、rescale 157/600。holdout共通186点は10/224、11/78、9/78。allyとrescaleはどちらもTIMEOUT 24、INVALID 8、DEFEAT 6、診断を含むfirst_invasion記録38。勝敗の改善を示していない。G3A05の117.99秒まで詳細ログなし交互6回の実行中央値は旧版0.339秒、ally 0.372秒、rescale 0.366秒、pull 0.399秒。並列負荷あり。

## 撃破結果とは別の検証

normal_marks.pyでは一時停止を除いた1600×900録画の投射付近で青−緑>60かつ赤>105の画素数が160以上の2コマ連続を検出。0.4秒内の重複を除外。A05とD02で色・領域を決め、残る7本の発射数一致時だけ順番に比較。発光は内部発射の代理。重なりや画面更新で少なくとも1〜2F、ポーズ時の時計ずれによる追加誤差がある。

- closure_again区間で9本とも5発を検出。ally、rescaleは全本5発。7本35発の絶対誤差中央値/P90はally 1.91/7.89F、rescale 10.90/16.89F。introは2本で6発、残り評価25発で10.10/17.89F。rescaleには明確な回帰がある。
- mountain区間末尾で通常投射3発が見える。A03とA04では90.91秒付近の直前の光も拾い4件となるため発数不一致として除外。allyとrescaleは各2発、introは各3発で5本15発の1.81/2.78F。発射数が異なる条件で都合の良い近傍発射だけを選んでいない。
- ines_modes.jsonの目視による95〜96秒台の投射と斬撃では、ally、rescale、intro、pull-introは全て投射9/9、斬撃0/9。introの時刻は投射1.56/5.69F、斬撃に最も近い発射2.69/5.31F。種別が違うため正しい発射の再現とは扱わない。標的個体を直接識別できない。G3A05の9件の発射1.41/5.59F、着弾2.34/5.99Fも依然目標外。
- 優先課題はS2発動時の進行中の通常攻撃と開始演出の重なり、発動時刻の時計誤差、Combatの選択時点、ブロック成立前後の麻痺と初撃拘束、11体目のダメージ不足。攻撃種別と拘束時刻の両方を検証するまで候補を既定にしない。

## 再現

MUMU.mdと同じ環境で$dと$vを準備し、cn.jsonを生成する。敵半径の抽出は停止中のMuMuでのみ行う。

~~~powershell
python -B -X utf8 g28/motion/intro_timing.py "$d/cn.json" "$d/intro_timing.json"
python -B -X utf8 g28/motion/enemy_colliders.py "$d/enemy_colliders.json" $v
$ms = 'income','ally','steal','pull','pull-steal','rescale','pull-rescale'
foreach ($m in ($ms + 'intro','pull-intro','fullcycle','dual','pull-dual','pull-base')) {
  python -B -X utf8 g28/motion/benchmark.py "direct-$m" "$d/$m-benchmark.json"
  python -B -X utf8 g28/motion/prefix.py "direct-$m" "$d/$m-prefix.json"
}
$files = $ms | ForEach-Object { "$d/$_-prefix.json" }
python -B -X utf8 g28/motion/paired_motion.py "$d/paired-cycle.json" @files
python -B -X utf8 g28/motion/recount.py (Get-ChildItem "$d/*-benchmark.json").FullName
foreach ($a in 'closure_again','mountain') {
  python -B -X utf8 g28/motion/normal_marks.py "$d/marks-$a.json" $a direct-ally direct-rescale direct-intro direct-pull-intro
}
python -B -X utf8 g28/motion/pull_audit.py "$d/pull-seeds.json" 8 direct-ally direct-pull direct-pull-dual
python -B -X utf8 g28/motion/pull_audit.py "$d/rescale-seeds.json" 1 direct-rescale direct-pull-rescale direct-fullcycle
python -B -X utf8 g28/motion/pull_audit.py "$d/intro-seeds.json" 1 direct-intro direct-pull-intro
python -B -X utf8 g28/motion/selection_audit.py "$d/audit.json" direct-ally direct-rescale direct-intro direct-pull-intro
python -B -X utf8 g28/motion/contact_perf.py "$d/cycle-perf.json" old direct-ally direct-rescale direct-pull direct-steal
python -B -X utf8 g28/motion/viewer.py g28/ranged/calibrated/A05.json G3A05 117.99 direct-rescale "$d/rescale.html"
python -B -X utf8 -m unittest discover -s g28/motion
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/test_fish_return.py
~~~

replay.pyは--apk-motionと--rescale-motion等を併用。GUIは録画のローカル画像を参照。Node模擬描画で時刻変更と3877画像を確認。実ブラウザの外観は未確認。
