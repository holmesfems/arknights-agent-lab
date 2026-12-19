# MuMu追加リソースからの攻撃時刻の復元

2026-12-16。既定モードは維持。Goal未達。HOSTILE.mdの「追加データ不足」は大陸版の対象8種について解消した。

## 取得範囲

停止中のMuMu 15のdata.vdiを読み取り専用で開き、Android/data配下の対象2パッケージのfiles/Bundlesを参照した。クライアントの変更、通信、ゲームアセットの保存は行っていない。出力は時刻、イベント、座標、出典等のメタデータ。更新一覧から.idxの論理名と依存先を辿る。32桁MD5のある読込対象は照合し、バンドルごとのSHA-256を記録した。sourceでnullは参照先が更新フォルダに存在しないことを表す。

- 大陸版 com.hypergryph.arknights 26-12-04-09-48-45-58069949。提供APK 26-11-20-07-13-06-54636737とは版が異なる。固定編成13人の前後Spine、標準衣装のベイク済みイベント、敵8種のPrefab、Spineとベイク済みイベントを取得。味方のロジックは別途提供APKのcharpackを参照するため、同一版かは要確認。
- 日本版 com.YoStarJP.Arknights 26-12-02-09-30-43_0b971b。13人の前後と敵6種のSpineを取得。共通19対象のOnAttackを含む106クリップ（向き・バリエーション別）は、名前、全長、OnAttack列が0.001F単位で一致。日本版の旺財、真面目な「クヒツム」のSpineと敵Prefab、ベイク済みイベントは今回の更新フォルダから取得できなかった。日本版の同版公式APKまたは完全ダウンロード済みデータから、jp-verified.jsonのsourceで欠けたrefs/arts/enm_art、battle/enm_pfbと、idx上のgamedata/bakemuzzledata対応データを照合する必要がある。日本版にデータがないとは断定できない。
- ベイク済みlocalは発射イベント時のマウント候補のローカル座標。ウァンAttack_1_Aの9FでFrontとBackのF/B_Muzzleに対応する値を骨座標のX/100、−Y/100と突き合わせた。戦場のXYZへの変換は未確定。高台0.4は仮説のまま。敵ルートの_heightは雲中墨賊・蝕が約1.3、残り7種は0。身長や着弾点の高さと同一とは限らない。

## 攻撃時刻

大陸版で通常攻撃の_waitForAttackEvent有効、_maxAnimScale 1、アニメーションキー、Spineとベイク済みOnAttackの一致を確認したものだけを採用。全長はSpineのduration。単位は30Hzでのフレーム数。

|対象|OnAttack|全長|
|---|---:|---:|
|旺財|17|49|
|操戈|11|30|
|抜山|17|40|
|挟潮・来|20|35|
|浪裏玄跳|11|30|
|雲中墨賊・蝕|15|30|
|真面目な「クヒツム」|12|30|

餉事は該当なし。抜山の17Fは既存録画の姿勢変化から打撃光までの17〜18Fと整合する。観測誤差は少なくとも1〜2F。録画値はシミュレータの設定には使用していない。

direct-resourceは攻撃周期が全長以上なら固定、短い場合は周期/全長を掛け、発生と終了予定を絶対時刻で30Hzに切り上げる。閾値と丸めは仮説。抜山の実効攻速72と30で開始82.5333→83.1秒、87.8111→88.4秒。後者は開始がフレーム境界外。direct-recoveryは成功時のみ終了まで停止。direct-altitudeは飛行中に限り抽出した正の高さを使う。A05冒頭の飛行3体で1.3を確認。117.99秒までのlaunchの行先421件は全て地上で高さの検証材料にならない。

味方は前後とも一致した単発イベントをally_timing.jsonに記録。direct-allyはイネスS2装備時に通常Attack 14F、Combat 10F、発動中は両方14F、全長30Fを使用。現在の攻撃前の速度で周期を計算。direct-dualはこれと敵のresourceを併用。他の味方は既存動作を維持。マントラS3のLoop 14Fと開始時の処理、クロージャのBegin 6FとLoop 12Fの連結、トラゴーディアS3のLoop 0Fと明示遅延6Fの区別が必要。単純な一括置換は避けた。

## 38本の比較

直前の比較基準はdirect-income。全1946観測点は入力失敗後の診断を含む。右端は入力成立中の共通1644点での撃破数・DP絶対誤差合計。既定旧モデルは同じ1644点で164 / 1390。

|direct-以下|trial.valid|撃破数MAE|DP MAE|共通点|TIMEOUT / INVALID / DEFEAT|
|---|---:|---:|---:|---:|---:|
|income|25|0.15313|0.43577|158 / 626|23 / 9 / 6|
|resource|25|0.15879|0.52364|171 / 574|24 / 9 / 5|
|recovery|25|0.13515|0.54214|155 / 585|24 / 10 / 4|
|ally|26|0.15262|0.41161|157 / 590|24 / 8 / 6|
|dual|25|0.15005|0.51901|169 / 566|24 / 9 / 5|
|altitude|25|0.15313|0.43577|158 / 626|23 / 9 / 6|

全候補でfirst_invasion記録38件。診断を含み、全ステージ勝敗の一致率ではない。未調整holdout共通186点はincomeとallyが11 / 78、resourceが13 / 78、recoveryが14 / 78、dualが11 / 78。未調整群改善は未確認。A05 117.99秒まで詳細ログなし6回交互の実行中央値は旧0.342秒、income 0.366、resource 0.361、recovery 0.364、ally 0.365、dual 0.362。読込と設定を除外。

A05の対応できた命中9件で発射絶対誤差の中央値 / P90はincome 1.66 / 5.59F、ally 1.41 / 5.59F。着弾は両方2.34 / 5.99F。近い発射に対応付けた少数標本で、標的正解率を示さない。A03〜06の保存済み粗いHUD観測で最初の撃破数不一致は各99.7秒、実測11対予測10。細かい観測ではA05の10体目が96.114〜96.1469秒。9本の10体目の遅れ中央値は約82Fのまま。11体目以降にはこの乖離の連鎖が含まれる。別のice試行で抜山の麻痺時撃破は88.1111から88.4秒に移るが、先行する標的選択や追加ダメージの検証が必要。攻撃回数と生存者はauditのsamplesに保存。録画上の全標的、全攻撃回数と生存状況は未確定。これらの制約から既定化は保留。

## 再現

実験ディレクトリから既存のg28環境、UnityPy 1.25.4とNodeの@pixi-spine/runtime-3.8を使用。必要に応じNODE_PATHを設定。MuMu停止中に実行。VDI対応は確認したMuMu 15の第3パーティション、4KiB ext4レイアウトに限定。出力先はリポジトリ外に指定。

```powershell
$d = Join-Path $env:TEMP ('g28-' + [guid]::NewGuid())
New-Item -ItemType Directory $d
$v = 'C:\Program Files\Netease\MuMu\vms\MuMuPlayer-15.0-0\data.vdi'
python -B -X utf8 g28/motion/mumu_extract.py "$d/cn.json" $v --spine
python -B -X utf8 g28/motion/mumu_extract.py "$d/jp.json" $v --spine --jp
foreach ($t in 'resource_timing','ally_timing','flight_heights') {
  python -B -X utf8 "g28/motion/$t.py" "$d/cn.json" "$d/$t.json"
  Get-FileHash "$d/$t.json","g28/motion/$t.json"
}
$ms = 'income','swing','resource','recovery','ally','dual'
foreach ($m in ($ms + 'altitude')) {
  python -B -X utf8 g28/motion/benchmark.py "direct-$m" "$d/$m-benchmark.json"
  python -B -X utf8 g28/motion/prefix.py "direct-$m" "$d/$m-prefix.json"
}
python -B -X utf8 g28/motion/recount.py (Get-ChildItem "$d/*-benchmark.json").FullName
$files = $ms | ForEach-Object { "$d/$_-prefix.json" }
python -B -X utf8 g28/motion/paired_motion.py "$d/paired-mumu.json" @files
python -B -X utf8 g28/motion/selection_audit.py "$d/audit.json" direct-income direct-resource direct-recovery direct-ally direct-dual direct-altitude
python -B -X utf8 g28/motion/viewer.py g28/ranged/calibrated/A05.json G3A05 117.99 direct-resource "$d/A05.html"
python -B -X utf8 -m unittest discover -s g28/motion
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/test_fish_return.py
```

replay.pyは--apk-motionと--resource-motion等を併用。GUIはローカル録画画像を参照。Node模擬描画で時刻切替と3877画像の参照を確認。ブラウザでの見た目は未確認。
