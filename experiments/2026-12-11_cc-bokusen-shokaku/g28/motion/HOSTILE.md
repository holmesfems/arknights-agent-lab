# 敵の攻撃前隙とマントラS3の標的確定

2026-12-16。Goal未達。実装は比較用で、通常起動と --apk-motion 単独の計算は維持。APK本体、展開したアセット、録画はGitに追加していない。

## APKから攻撃イベントを読む

提供APKのリソース版は26-11-20-07-13-06-54636737。hot_update_list.jsonの敵専用本体はbattle/enm_pfb_base_0.0f8e44.abとrefs/arts/enm_art_base_0.d1bf1d.ab。加えて.idxのdyn/gamedata/bakemuzzledata/以下に576件の論理パスを確認。anon/*.binのUnityFSから同名のTextAssetを読み、先頭の長さと識別子c02f39、モード、アニメーション、イベント秒数と名前の並列配列を検査。baked_events.pyで576件を再取得できた。2回の出力SHA-256はED9449DC3AF59845E23B6EF2A568224C8D222827E7E994FDCEEA5AE99A6D8027。

- 敵42件のうちSpineと比較できた通常AttackのOnAttackは41件全て一致。例はenemy_1000_goproが18F、enemy_1002_nsabrが12F、enemy_1003_ncbowが16F、enemy_1005_yokaiが8F。各種の素の発生時刻が異なることを確認。これだけでは攻速による変化や閾値は確定できない。
- Combat等を含む敵比較は45/47件で一致。2件はSpineのみ。トークン等は79/120件。複数モードの同名アニメーションをまとめているため重複や向きの違いも不一致に含む。ウァンの石1はAttack 5F、マゼランの機体2と3は7Fと21F、水影のAttackは9F。時刻は秒×30。攻撃イベントがないレコードもある。
- 敵baseのMonoBehaviourには_maxAnimScale 1が36件、1.1が14件、−1が4件。_recalculatePlaybackSpeedは41件で0。値の意味と適用方向は保留。抜山のenemy_tjgdlb_attack_01_startとhitはエフェクト。開始エフェクトの_delayToFinish 0.5や_limitedPlaybackSpeed 2を攻撃の前隙には使っていない。
- 抜山、挟潮・来、浪裏玄跳、雲中墨賊・蝕、旺財、操戈、餉事、真面目な「クヒツム」の8種は該当する敵のベイク済みイベントを収録していない。各型の参照先はbaked-verified.jsonのstageに記録。別個体の値は転用しない。追加調査には同じ版の公式クライアントで追加データを一括取得済みのローカルバックアップから、Android版の更新一覧、idx、anon内の該当bin、battleのenm_pfb、refs/artsのenm_artと依存ABが必要。例としてenemy_10166_tjgdlbのbakemuzzledata/enemy配下のbytes相当と.skel。正確なハッシュ名は未特定。OnAttack、アニメーション長、使用モーションと制限を突き合わせる。クライアントは変更しない。

## 低攻速側の上限

ユーザーの指摘を受けて、上段の抜山が姿勢を変え始めてから檻に打撃の光が出るまでを目視。G3A05で2693→2711、2881→2899、4752→4770の3組。再生中の連続コマだけを使い、録画時計でそれぞれ17.997、18.009、17.994F。別試行G3A03とG3A04の4組は16.998〜18.009F。姿勢の境界、別の発光、内部イベントと描画の差に少なくとも1〜2F程度の不確実性がある。録画上の実効攻速は未確定。低攻速の全域や厳密なしきい値を証明する標本ではない。

hostile_marks.json、hostile_fit.py、hostile_period.jsonは観測専用。自動承認レビューは録画由来の抜山18Fを敵名別に戦闘計算へ組み込む操作をハードコード禁止に抵触するとして拒否した。シミュレータはこの観測値を参照しない。

direct-ceilingは既存の攻撃別基準前隙×min(1,基礎攻速/実効攻速)を使う。低攻速側で前隙は一定となり、次回攻撃までの周期は攻速で変化する。閾値を基礎攻速に置いたのは仮説。基準前隙は現状通常攻撃と投銭の既存設定で、抜山は暫定9Fのまま。対象8種の個別値は未導入。今回の38本ではdirect-incomeと入力成立中の観測出力が同一だった。

## 比較

direct-incomeを土台に、direct-swingは既存のswing_scaledを有効にして前隙を100/実効攻速倍する対照。direct-framesはさらに敵の発生と再攻撃時刻を30Hzで切り上げる。低速でも伸び続けるため両案は採用保留。direct-selectはマントラS3の第1標的を残し発射時に第2標的を選び直す。direct-combinedはswingとselectを併用。direct-fillはswingに加えて生存済みの標的を残し空き枠のみ発射時に補う。元の標的が全滅したら発射失敗で即再攻撃可能。スタンと中断のクールタイムは維持。

extract.pyの再抽出でchar_4204_mantra/Modes/S3/Body/Attackの_selectTargetTiming=1、通常とS2は0、_alwaysIncludeTarget=1は共通。列挙値の意味は未確定。比較GUIは標的の変更、攻速、発生予定、前隙、着弾時DPを表示。G3A05の101.3秒付近は光が重なり、画面から第2標的の同定はできなかった。Nodeの模擬描画で複数時刻と画像3877枚の存在を確認。実ブラウザの外観は未確認。

|候補|入力成立/38|撃破数MAE|DP MAE|共通1653点の撃破数/DP誤差合計|
|---|---:|---:|---:|---:|
|income、ceiling|25|0.15313|0.43577|164 / 632|
|select|25|0.15108|0.43577|161 / 632|
|swing|26|0.14697|0.40185|155 / 581|
|combined|26|0.14491|0.40185|152 / 581|
|fill、frames|26|0.14748|0.40185|155 / 581|

MAEは操作不成立後も含む1946点。共通点のholdoutはincomeとswingが11/78、combinedは10/78。validationは29/73→31/73とswingで悪化。D03で攻速80の挟潮・来の照準が114.1秒、檻が114.433秒に消失。9Fなら114.4秒に麻痺、11.25Fなら標的消失で発射失敗し、次の檻での麻痺撃破が120.025秒から122.825秒になる。122.05秒と122.16秒の差に波及した。

ice_bb9fbe…の実機記録は操作ログと静止画で連続動画を確認できない。88.0秒の術弾命中後、残HP795.99。致死要因は2回目の麻痺による元素ダメージ。攻速30の攻撃で前隙9Fなら88.111秒、30Fなら88.811秒に発動。実機の12撃破は88.78秒より後、90.66秒以下。後者は138.46秒の石配置も成立したが、録画から30Fを採用する根拠はない。前隙以外に82.53秒のブロック開始、攻速奪取中の周期、連鎖ダメージの発動回数を要検証。

録画9本の10撃破誤差中央値はincomeとswingで82.204F、combinedで98.895F。第2標的を選び直すと遅れる。A05の98.433秒でクヒツムへの弾が別個体へ移る。G3A05の目視9組の発射1.66/5.59F、着弾2.34/5.99F。マントラS3の別評価4本45回の発光誤差は1.995/5.996F、回数一致3/4。発射と着弾の目標は未達。G3A03〜06で最初の撃破表示の不一致は99.7秒に実機11対予測10。G3A05の117.99秒まで詳細ログなし交互6回の実行時間中央値は旧0.340秒、income 0.362秒、swing 0.363秒、fill 0.364秒。

## 再現

実験ディレクトリで実行。UnityPy 1.25.4と、Spine照合用にNodeから解決可能な @pixi-spine/runtime-3.8 を使用。APK抽出は読取専用。テスト118+9+5件成功。

~~~powershell
$d = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
python -B -X utf8 g28/motion/extract.py "$d/apk.json"
python -B -X utf8 g28/motion/baked_events.py "$d/baked.json" --check
python -B -X utf8 g28/motion/hostile_fit.py "$d/observed.json"
python -B -X utf8 g28/motion/selection_audit.py "$d/selection.json"
$names = 'income','select','swing','combined','fill','frames','ceiling'
foreach ($m in $names) {
  python -B -X utf8 g28/motion/benchmark.py "direct-$m" "$d/$m-benchmark.json"
  python -B -X utf8 g28/motion/prefix.py "direct-$m" "$d/$m-prefix.json"
}
$bench = $names | ForEach-Object { "$d/$_-benchmark.json" }
$prefix = $names | ForEach-Object { "$d/$_-prefix.json" }
python -B -X utf8 g28/motion/recount.py @bench
python -B -X utf8 g28/motion/paired_motion.py "$d/paired.json" @prefix
python -B -X utf8 g28/motion/viewer.py g28/ranged/calibrated/A05.json G3A05 117.99 direct-fill "$d/fill.html"
python -B -X utf8 g28/motion/contact_perf.py "$d/perf.json" old direct-income direct-swing direct-fill direct-combined direct-frames
python -B -X utf8 -m unittest discover -s g28/motion
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/test_fish_return.py
~~~

replay.pyでは --apk-motion に --ceiling-motion など候補名に対応するフラグを1つ追加する。
