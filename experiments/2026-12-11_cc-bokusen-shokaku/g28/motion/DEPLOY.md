# 配置直後の入場と初弾　2026-12-16

既定動作を維持。今回の比較は direct-rank 基準。Goal 未達。

## 出典と仮説

提供APKの13人の charpack で無敵時間を直接表す値は特定できなかった。MUMU.md の大陸版・日本版の追加リソースの標準衣装で前後の Spine Start が一致。大陸版で OnStart がある12人は前後のベイク済みイベントとも照合。30Hzで全員が30F尺。これはクリップ長であり、無敵時間や実再生速度を保証しない。

|対象|OnStart（F）|
|---|---:|
|ウァン|20|
|トラゴーディア、マントラ|15|
|テキサス|10|
|ash2|8|
|ミュルジス、スズラン|7|
|イネス、クロージャ（Onstart）|6|
|マゼラン|5|
|ズィマー、Lancet-2|4|
|バグパイプ|なし。OnAttack 5Fを代用しない|

通常 Start のみ。特殊な入場や別衣装、召喚物への転用なし。配置したゲーム時刻を最寄りフレームに丸め、その時点からの期限を持つ。通常攻撃開始と被ダメージ処理に別々の判定を置いた。ブロック、敵の照準、SP自然回復、状態異常の免疫は変更しない。スキル発動を妨げず、発動時に入場を打ち切る。全スキル共通の中断と保護同時終了は暫定。G3A05 のクロージャは0秒配置、0.26秒の発動で30F版の入場を中断。S2 Begin の待ちは独立に残る。

- direct-wang-entry はウァンの通常攻撃のみ Start の全長を待つ。無敵は変更しない。録画で支持された範囲の候補。
- direct-guard は OnStart まで被ダメージのみ無効。direct-born は同じ期間に通常攻撃も待つ。イベントなしなら待たない。
- direct-arrival は全員 Start 全長まで被ダメージ無効と通常攻撃待ち。回帰あり。無敵中に防いだダメージでは被撃SPを付与しない。
- 38本の従来の固定入力を最終操作+1秒まで追った範囲で、配置から30F以内の直接被弾を確認できず。照準とブロックだけでは無敵の証明にならない。入場中にスキルを使わず、攻撃が到達する録画を優先してHPバーを再確認する。

## 観測と比較

960×540の一時停止除外済み画像でウァンの輪から黒い弾頭が明瞭に出た画像を目視選択。発射判定そのものとは映像上のずれがあり得る。目視境界は概ね1〜2Fの幅、操作ログと録画の同期にも別途不確かさがある。正は予測が遅い。比較は必ず初弾同士。A05発見、残りは同一系統の反復で未知チャートではない。

|G3|画像|推定秒|従来 F|OnStart F|全長 F|
|---|---:|---:|---:|---:|---:|
|A05|1399|16.9891|−27.67|−8.67|+1.33|
|A03|1400|17.0797|−27.39|−8.39|+1.61|
|A04|1404|16.9999|−28.00|−8.00|+2.00|
|A06|1393|16.9999|−28.00|−9.00|+1.00|

A05 入力15.74秒。従来は即攻撃、16.0667秒発射。全長版は16.7333秒攻撃開始、17.0333秒発射。初弾の絶対誤差中央値27.835→1.468F、最近順位P90は27.997→2.003F。4本ともウァンの予測攻撃回数が1回減り107/108/112/111回。全実測回数や初弾着弾は未確定。既存A05混合9標本の発射中央値1.66→1.99F、着弾2.34→3.34F。後続ウァン1例で着弾−0.66→+3.34F。周期の丸めと標的消失を要検証。

38本で direct-rank と direct-wang-entry はチャート別集計と終端分類が一致。strict_valid 25/38、TIMEOUT 24、INVALID 11、DEFEAT 3。1946点（入力不成立後の診断を含む）で撃破数MAE 0.15365、DP MAE 0.62795、枠一致1863。共通の成立区間1626点で撃破数絶対誤差合計157、DP 571。A05 117.99秒まで詳細ログなし6回の中央値0.370→0.372秒。並行処理ありの参考値。

全員版では seven23 だけ診断集計が悪化し撃破数MAE 0.15622。第8撃破68.7→68.9秒（観測68.003）、第10撃破96.4→99.367秒（観測96.2）。全長待ちをマゼランだけに設定しても再現、マゼランだけ除くと両方とも元に戻る。マゼラン通常前隙と入場の重複を調べる。第10撃破以降の差を独立な原因と数えない。

## 再現

実験ディレクトリで実行。MUMU.md の抽出結果、従来の録画ディレクトリと依存関係を使用。比較HTMLは同じPCの録画キャッシュを参照。GUIのJSは模擬DOMで時刻を動かして確認、実ブラウザの外観は未確認。

~~~powershell
python g28/motion/deploy_timing.py cn-verified.json check-cn.json
python g28/motion/deploy_timing.py jp-verified.json check-jp.json
python g28/motion/deploy_audit_g3.py deploy-g3.json
python g28/motion/viewer.py g28/ranged/calibrated/A05.json G3A05 117.99 direct-wang-entry
python g28/motion/viewer.py g28/ranged/calibrated/A05.json G3A05 117.99 direct-arrival
python g28/motion/benchmark.py direct-wang-entry wang-entry-benchmark.json
python g28/motion/prefix.py direct-wang-entry wang-entry-prefix.json
python g28/motion/selection_audit.py check-entry.json direct-rank direct-wang-entry direct-arrival
python -m unittest discover -s g28/motion
python g28/test_revision.py
python g28/test_fish_return.py
~~~

replay.py は --wang-entry-motion、--arrival-motion、--born-motion、--guard-motion を選択。詳細は --trace-motion。テスト140+9+5成功。
