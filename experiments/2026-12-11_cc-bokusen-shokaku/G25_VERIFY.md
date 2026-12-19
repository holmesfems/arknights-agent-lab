# Goal 2.5 第三者検証手順

## まず固定したものを確認

実験フォルダでPowerShell、Python 3.14を使用。映像の再読にはNumPyとOpenCV、元の tmp/cc が必要。端末、ADB、操作再生は不要。保存済み比較を保持したい場合は同じ階層構成のコピーで実行する。評価・探索スクリプトは同名の派生結果を再生成する。旧版の battle_study や第三者の監査バッチは出力先が異なるので、下記の比較スクリプトを用いる。

~~~powershell
Get-FileHash g25_results/frozen.json
python -B -X utf8 g25_freeze.py
python -B -X utf8 -m unittest discover
python -B -X utf8 -m unittest g25_data_test
python -B -X utf8 g25_accept.py
~~~

凍結台帳の期待値は[本報告](GOAL25.md)参照。g25_old/SHA256.json の検査も行う。seal は初回のみで再発行しない。最終評価後の g25_publish.py と g25_posthud.py は表示・照合専用で台帳外。通常129、データ5、監査6合格2失敗を期待。監査だけ終了コード1。原本のassertを変えていないか g25_accept.py も確認する。旧版の打切りは test_g25_main のサブプロセスで再現する。

## 結果形式

- 通常は valid=true、diagnostic=false のみ比較可。勝利は outcome=VICTORY のみ。全本隊の撃破、残敵・拠点なしを実装上の条件とする。実機のクリア例は未照合。
- DEFEAT はこの契約の耐久1を失った時点で停止。未処理の操作があれば complete=false、valid=false で採点しない。全操作済みの敗北は有効な負例。
- TIMEOUT は計算上限で未決着。metrics.censored=true。defense はこの場合下限。INVALID は不成立操作・不正入力。未実行の将来計画や未解決経路は UNKNOWN となり得る。仮説で近似した全仕様を自動検知する機能はない。
- 診断では不成立操作、仮想的なDP借越、敗北後を追跡する。実行できた診断は UNKNOWN、valid=false。入力形式自体の拒否は INVALID。CLIの diagnosis と通常の score を分ける。旧互換 status 単独では判定しない。フレームの t は要求時刻、as_of は直前の計算時刻。

~~~powershell
python -B -X utf8 battle.py battle_results/reduced.json --until 175
python -B -X utf8 battle.py D02 --until 180 --diagnostic --viewer g25_results/D02.html --out g25_results/D02_brief.json
foreach ($split in 'development','validation','holdout') {
  python -B -X utf8 g25_eval.py $split --old
  python -B -X utf8 g25_eval.py $split
}
python -B -X utf8 g25_data_match.py --old
python -B -X utf8 g25_data_match.py
python -B -X utf8 g25_study.py
python -B -X utf8 g25_mech_trace.py
python -B -X utf8 g25_probe.py
python -B -X utf8 g25_position.py
python -B -X utf8 g25_search.py
python -B -X utf8 g25_seed.py
python -B -X utf8 g25_publish.py
~~~

旧新を別プロセスで読み込む。差分検査では所要時間を除外。各 *_new.json の rows.battle は試行別 [時刻, 実測, 診断]、各値の順序は撃破、DP、残枠。全点絶対差の和を点数で割る。試行均等は各試行内で先に割る。残枠は完全一致、区間境界は30、60、100、140秒。試行単位で対応を保ち、隣接フレームや同時撃破を独立標本と見なさない。動画順序対応は未対応数も数える。比較対象のベースラインと情報条件、録画の終了後に過去値を持ち越す影響も監査してほしい。

g25_position は3騎の概略位置と手作業の座標を対照する54条件の探索メモ。3体揃わない時の損失3は便宜的な罰点。位置MAEには含めない。g25_probe は48条件の診断と既知の監査案、g25_study は49条件の要因比較。全組合せの統計的な分散分解ではない。g25_seed は探索の候補番号を読み直す。数値を追うときは [search.json](g25_results/search.json) の groups で重複を調べる。

## 録画が使える監査環境

[時計とデータの再構築](g25_data/README.md)を参照。inventory.json の録画、操作ログ、計画のハッシュを確認し、検証・最終の対を再構築する場合は次を追加する。holdout の再生成を新たな未知試験として再利用しない。

~~~powershell
python -B -X utf8 g25_data.py holdout
python -B -X utf8 g25_contact.py
python -B -X utf8 g25_posthud.py
~~~

局所判定の再読は録画フレーム番号を優先。D02 f1552 初回印字、f5720〜5761 石、f6030〜6232 檻、f7060〜7073 機体、f7755〜7851 銅貨、f8754〜8755 耐久。water8 f2039〜2045 はゲージの橙数字の重なりに注意。E05 f5268と5293の残枠を分け、続きE05b f454〜463は飛翔物とバーを別々に追う。未識別の個体を予測IDでラベル付けしない。

## 次回の識別実験案　今回は未実施

同一端末、等速、30fps以上、入力時刻・HUD・停止と選択を同時保存。変更因子以外は同一にし、順序を交互にする。繰返しは挙動の切り分け用の最小案で、成功確率の推定には不足する。

|目的|変更と比較|測定|試行|
|---|---|---|---:|
|山のHPと攻撃数|上段の山を維持しマゼラン発動のみ前後|抜山の停止・空振り・実ヒット・消失|2条件×2|
|銅貨と返金|同じ機体で射出前撤退、飛翔中撤退、残留|攻撃対象、発射、着弾、撤退DP|3×2|
|魚の競合|中央(3,1)に財を置く／置かない|空字枠と各魚の重なり、解除直後の再潜行、侵入HP|2×2|
|檻の上限|同じ範囲で異なるマスの神経爆発を連続／離して発生|先の拘束が解除されるフレームと被弾数|2×3|
|石の減速|連結1組と4秒間隔の連続設置|32.5秒以降の飛行HPバー位置と速度|2×3|
|センター因果|D02入力列で撤退だけ切替|餉事到達、追加魚、イネスHP、先頭騎馬、後続の2本の弾|2×3|
|通常入力の成立|マントラの最速点灯時発動と0.3秒待機|配置成立、自然SP、イネス攻撃とDP収入、ドローン費用|2×3|

計38試行。別途、未使用の編成・配置群を事前登録し、敗北まで同じ条件で観測する対を最低10組確保する案。開発用の上表と独立にし、操作不成立・途中中断は打切りとして残す。10組の8勝でも80%の精密な推定にはならない。現段階で実行指示は出していない。

## YouTube用の構成例

1. [16対9の最終比較](g25_results/holdout.svg)で、旧版からの改善と中央値への敗北を並べる。
2. [石の連結](g25_data/D02-chain.jpg)と[ゲージの遮蔽](g25_data/water8-gauge.png)で、入力ログや画面認識にも誤差があることを示す。
3. [D02のオフライン診断ビュー](g25_results/D02.html)で100.3秒の山生成、147.0秒の初撃、150.8秒の破壊を追う。141.32秒以降は「操作不成立後の予測」と表示する。元映像の同じ時刻と断定しない。
4. 175秒で止めた案が0.5秒後に敗北する回帰例と、上位60案が檻1個で全滅する表で締める。旧版は1.7秒後。録画と診断画面にそれぞれ「実測」「予測」を常時表示する。
