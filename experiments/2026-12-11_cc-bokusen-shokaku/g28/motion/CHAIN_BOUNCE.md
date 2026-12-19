# マントラXの倍率とS3跳躍の検証

## 確認できたこと

提示画像の特性とマントラのXモジュール（uniequip_002_mantra）の記述が一致。g28/battle_ops.jsonとbattle.pyのhitには既に1.1倍があり、攻撃者が残っている場合に着弾時の敵のburstで判定する。倍率は追加せず、詳細ログでburst_active、burst_multiplier、上限適用前のnominalとHP減少amountを比較できるようにした。2983×1.1は3281.3。表示2580に対応する計算値2579.89前後なら1.1倍で約2838。倍率の有無だけでは攻撃種別、攻撃回数、対象を確定できない。撤退後に倍率が維持されるかは未確認。

提供APK内の[uc]projectiles.abf58c.abでprojectile_chr_mantra_s3_2に連鎖フラグ1、初速30、初回到達後4、跳躍待ち0、跳躍ごとの倍率1、同一対象への再命中不可を確認。S3通常弾の速度18は変更なし。S3跳躍への対応、マス毎秒の解釈、初回の発射元、両対象の発射時確定は仮説。direct-{tile,nerve,local}-bounceのみ、対応するprimaryの各段固定3Fを3D追尾に置換。各段最短1F。初段で撃破しても次へ進み、初段消失時は停止。単独対象での発動条件は親の仮説を継承。標準設定は変更していない。

## 12体目

録画の上段を目視。crop135.jpgの各行は下表順、2列目が撃破数12への変化。全件で同じコマに3281。2983の初出までの録画フレーム差を記録した。表示遅延、重なり（特にA05の2580）、時計の誤差があり、表示差と実着弾差の一致は未確定。録画の数値は検証専用。シミュレーション側は12体目の致死打から同一発動の第2段を追い、近い別の攻撃で代用しない。

|録画|3281初出|2983まで|tile-primary撃破誤差F|tile-bounce撃破誤差F|
|---|---:|---:|---:|---:|
|D02|5448|1|+0.1|−0.9|
|D03|5429|1|+1.0|0.0|
|A05|5399|1|+7|+6|
|G01|5386|1|−1|−2|
|F01|5417|2|−32|−33|
|A04|5439|3|−43|−44|
|C01|5489|2|−42|−43|

tileで数字の組は両条件7/7一致。予測間隔3F→1Fで平均絶対誤差10/7→4/7F。D02の計算値3281.3、HP減少1747.43。撃破時刻の絶対誤差中央値7→6F、P90は43→44F、平均18.01→18.42F。106.1〜109.5秒の上段14表示を時系列順で対応させると値の一致9/14のまま、時刻中央値6.01→7.01F、P90は11.69→12.69F。localではD02、D03、F01の致死打が跳躍にならない。D02は100.567秒のキャンセルに伴う2837.88。先行する攻撃中断と損傷爆発開始、対象間距離の検証を優先する。7本は調査に使用した条件付き入力で独立評価ではない。

## 広域比較

38チャート共通区間の絶対誤差合計（撃破数1637点）。各行primary→bounce。親の保存済み結果を使用。

|系統|撃破数|DP|配置枠|有効入力|
|---|---:|---:|---:|---:|
|tile|108→104|590→600|44→44|24→24|
|nerve|128→124|586→596|44→44|25→25|
|local|117→117|545→545|40→40|25→25|

tileの変化はsecondaryの3件に集中。holdoutの改善なし。各系統の判定件数も不変。tile-bounceは敗北4、無効11、時間切れ23。G3既存78件3251点の各親との集計差なし。未知チャートの改善は未確認。採用保留。

## 再現

実験ディレクトリで既存のPython環境、録画、提供APKを使用。空の出力フォルダに同梱のg3-131-inputs.jsonを置く。GUIはD02をF01に変えても実行可能。

~~~powershell
$d = "g28/motion"
$o = "bounce-results"
python -B -X utf8 $d/chain_resource.py $o/resource.json
python -B -X utf8 $d/chain_prefix.py $o/prefix.json
python -B -X utf8 $d/chain_display.py $o/popup.json
python -B -X utf8 $d/bounce_audit.py $o/prefix.json $o/popup.json $o/audit.json
python -B -X utf8 $d/bounce_panel.py D02 $o/prefix.json tile-bounce $o/D02.html
foreach ($m in "tile","tile-primary","tile-bounce","nerve-primary","nerve-bounce","local-primary","local-bounce") {
  python -B -X utf8 $d/benchmark.py "direct-$m" "$o/$m-benchmark.json"
  python -B -X utf8 $d/prefix.py "direct-$m" "$o/$m-prefix.json"
}
python -B -X utf8 $d/bounce_score.py $o $o/scores.json
python -B -X utf8 -m unittest discover -s g28/motion
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/test_fish_return.py
~~~

230+9+5件通過。D02とF01のHTMLは模擬DOMで初期画像と全ボタン、全コマのシークを検査。実ブラウザの見た目は未確認。
