# 第三者監査の手順

Windows、Python 3.14.8で実施。実験ルート experiments/2026-12-11_cc-bokusen-shokaku から各行を別プロセスで起動。G275_MODEL未設定を前提とする。依存モジュールを同名で読み込むため版を同時importしない。記録を保持したまま追試するには作業用コピーを使う。端末接続、ゲーム操作、ネットワークは不要。再集計は同名の出力を上書きする。録画は静止画を再抽出するときだけ必要。

## 固定物

- [変更前の保存物](baseline.zip) SHA256 40C90850910848537ACCCAC19ADFECA08407AE81F5658940D2EAB8ADE0985B31。g25_next、g25_run50、g25_data、g25_results、g25系スクリプト、battle系、seven_stage.py、旧HANDOFFを含む。親のテスト・データ・環境は併用する。単体の配布環境ではない。[旧コマンド](../g25_next/VERIFY.md)と旧lock.jsonを基準にする。既定seed 0、旧感度0〜31、旧探索20261213、Run 50の16と2000〜2255。
- [開封前エンジン](freeze.txt) と [評価固定台帳](eval/seal.json) SHA256 1F0F5A45686951B3FD6F132ED7C8A57CFF2D81C94E70F77E936738DD229F5630。予約・開封をやり直さず、既存fixtureで追試する。C+以降は全て開封後。実測を使う箇所は入力復元、採点、ビューアの照合、開発時の仮説選択。
- 旧モデルA、開封前C、Qはそれぞれ g25_next/battle.py、g275/battle.py、g275/shoal.py。BはC起動時に環境変数G275_MODELをBに指定。C+はinscription.py、Pはprts_model.py。FはQのstage.fortune_exit=true。D02の引数は右檻訂正ファイルを明示する。裸のD02は旧入力を読む。

~~~powershell
python -B -X utf8 g25_next/score.py verify
python -B -X utf8 g275/eval/panel.py verify
python -B -X utf8 g275/eval/audit.py
python -B -X utf8 g275/regress.py
python -B -X utf8 g275/loop.py
python -B -X utf8 g275/r50/test_run50.py
python -B -X utf8 g275/shoal.py g275/D02_right.json --until 180
python -B -X utf8 g275/shoal.py g275/search/bridge_wide.json --until 210
python -B -X utf8 g275/shoal.py water8 --until 180 --diagnostic --at 119.6 122.05 155
node g275/viewer_test.js
~~~

通常のD02は141.32秒にDP不足、無効入力で終了コード2となり得る。wideはseed 0で全操作成立、155.8秒#30侵入で敗北。診断はエラー後の仮想経過を含む。valid、complete、outcome、errorsを分離し、診断の勝敗を成功件数に使わない。

## 回帰の監査

~~~powershell
python -B -X utf8 g25_next/check.py --full
python -B -X utf8 -m unittest g25_data_test
python -B -X utf8 g25_run50/test_engine.py
python -B -X utf8 g25_run50/test_contact.py
python -B -X utf8 g275/check.py --full
python -B -X utf8 g275/audit_tests.py plus
python -B -X utf8 g275/audit_tests.py P
python -B -X utf8 g275/audit_tests.py Q
~~~

|予測器|共通146件|うちClaude 8件|記録|
|---|---:|---:|---|
|A|146|8|[原基準](test0.log)・別枠データ5と専用9を含め160成功|
|C|138|5|[7失敗1エラー](test4.log)|
|C+|138|6|[7失敗1エラー](tests-plus.log)|
|P|137|5|[8失敗1エラー](tests-P.log)|
|Q|137|5|[8失敗1エラー](tests-Q.log)|

親のg25_accept経由で旧expectedFailureの反転だけ解除し原関数を使用。Battleを差し替えるため、素のbattle_stageを直接使う単体テストは基底Stageを検査する。追加は[機構15件](regress.py)（QとC+の棄却対照）、[魚26条件](loop.py)、[専用9件](r50/test_run50.py)、[評価5件](eval/audit.py)を通過。新検査成功で旧失敗を相殺しない。

- Qで旧期待と衝突するのは影の一時枠4対5、檻7対6、追加魚残存勝利、兵込みのウァン撃破5対3。前二者は仮説を含む。個別のルールに戻した際も操作列を再評価すること。
- 終盤の旺財テストでトラゴーディアが既に死亡、旧上位案の時間切れ・敗北テストが両方INVALID。これは実用回帰。
- Claudeではwater8の撃破誤差0.767が中央値0.644を超え、空中係数0.2で50.26秒に石を使えない。打切り時刻テストは無効案のmetricsがNoneで参照エラー。検査対象に到達できないことと、打切り式自体の誤りを区別する。旧テストの期待値は変更していない。

## 集計と追跡

[事前設計](eval/design.md)、[A/B/C追試](eval/REPORT.md)、[C+](eval/PLUS.md)、[P](eval/P.md)、[13人の手順](r50/REPORT.md)、[探索手順](search/REPORT.md)の順。Qの追試は以下。時間計測は並列負荷で変わる。

~~~powershell
python -B -X utf8 g275/eval/shoal_eval.py Q
python -B -X utf8 g275/eval/shoal_eval.py F
python -B -X utf8 g275/eval/shoal_eval.py report
python -B -X utf8 g275/eval/final.py
python -B -X utf8 g275/trace.py
python -B -X utf8 g275/windows.py
python -B -X utf8 g275/ledger.py
python -B -X utf8 g275/trend.py
python -B -X utf8 g275/viewer.py
~~~

[Qの数表](eval/FINAL.md)と各Q_群.jsonのrowsを照合。先に実測IDを隠し、時刻を丸める前に点数・撃破絶対誤差の和・通常成立を再集計。初侵入は各probeの先頭条件とイベント列から独立に再計算する。traceのframesは座標・HP・拘束、logはspawn、hit、nerve、burst、capture、unblock、kill、leak、stage_eventsはwrite、steal、dive、swim、surface、choicesは各候補とコスト。追加敵のIDは異なる実行間で共有しない。

映像側の監査は先に実機だけで上段の露出魚、右檻内の魚数、挟潮の麻痺と攻撃、水影消失の区間をラベル化。その後[時点表](WINDOWS.md)と比較する。原録画とOpenCVがあればframes.pyとsync.pyをviewer.pyより先に実行。Geminiの推定時計を使用し、静止やスキップを補間で確定しない。表示テストはNode上の模擬DOM 128状態。実ブラウザの外観検査は未実施。
