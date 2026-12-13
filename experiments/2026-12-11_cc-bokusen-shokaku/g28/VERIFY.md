# 検証台帳

> 2026-12-13 夜　次は[Goal 3 実機探索](../GOAL3.md)。実機は未開始。既定は[R5](FISH_R5.md)・30Hz。[石の周期](kd16/README.md)と魚の再潜伏52Fを反映。比較は --r4、Goal 2.8時点は --r1。以下は当時の記録。

実験ディレクトリで Python 3.14、各行を新しいプロセスで実行。端末接続不要。通常の入口は replay.py。比較を固定したRの実装は shoal.py と battle 系、detectors.py。R1は浮上後の遅延呼出を無視し、明示された旧swim_ruleを旧探索へ渡す薄い互換層。R1も38件の通常成立・終了種別と診断初侵入の全項目が保存Rと同じ。Rの全点集計・感度・13人・摂動試験にはR1を混ぜていない。

~~~powershell
python -B -X utf8 g28/replay.py g28/plans/center.json --until 210
python -B -X utf8 g28/replay.py g275/D02_right.json water8 --diagnostic --until 180 --at 117.3 119.6 122.05
python -B -X utf8 g28/regress.py
python -B -X utf8 g28/test_revision.py
python -B -X utf8 g28/eval/audit.py
python -B -X utf8 g28/r50/test_squad.py
python -B -X utf8 g28/plans/inspect_plans.py R
python -B -X utf8 g28/loop.py
foreach ($v in "Q","R","S") { python -B -X utf8 g28/competition.py $v }
python -B -X utf8 g28/simultaneous.py
python -B -X utf8 g28/ready.py
python -B -X utf8 g28/flight.py
python -B -X utf8 g28/verify.py --replay
~~~

回帰15、改訂9、評価7、13人6、7人5の計42件合格。別に局所26条件、競合試験、ハッシュとリンク検証。regressの単層・即初撃・影1.25秒は明示的な対照。test_revisionで現既定と切替を検査。数値の生成方法は[38件](eval/REPORT.md)・[7人](plans/REPORT.md)・[13人](r50/REPORT.md)。派生ファイルが更新されるため比較再現時は別コピーを使う。

## 旧テストは失敗も保存

~~~powershell
python -B -X utf8 g275/check.py --full
python -B -X utf8 g28/check.py --full
python -B -X utf8 g28/check.py --full --r1
python -B -X utf8 claude_review_g275_out/accept_g3.py Q
python -B -X utf8 g28/accept.py R
python -B -X utf8 g28/accept.py R1
python -B -X utf8 g28/accept.py R1 --center
~~~

|検査|Q|R|R1|
|---|---:|---:|---:|
|共通（旧Claudeを含む）|[137/146](before.log)|[135/146](after.log)|[136/146](R1.log)|
|うち旧Claude|5/8|6/8|6/8|
|新Claude・旧案|[0/6](current-Q.log)|[2/6](current-R.log)|[2/6](current-R1.log)|

共通は合格の総数のみで仕様を採否決定しない。判定や許容値は保持。以下は失敗集合の和。

|検査名（test_省略）|差と扱い|
|---|---|
|beacon、late_coin_targets、beats_leave_one_out_median_on_every_trial|Q失敗→R回復。影の枠、155秒トラゴーディア生存、water8を含む旧比較。銀灰の残枠精度低下に注意|
|cage_capacity、main_and_extra_fish|全版失敗。旧6枠固定に対し7体捕捉、追加魚だけ残っても勝利。人間の確認に合わせて旧期待を採用せず、主魚・残命・捕捉の別検査を保持|
|stack_sensitivity|全版失敗。43秒のウァン撃破は旧期待3に対して5。初期兵由来の操戈も数える。飛行だけの速度を別途検査|
|timeout_then_defeat、score_is_censored_at_until|全版失敗。旧上位案のRは122.33秒コピー不可。175秒打切りに到達せず旧側のNone参照が例外。計画不成立は実害あり。欠測処理で勝敗には変換しない|
|valid_plan_stays_valid_under_plausible_hypotheses|全版失敗。paired_slow=0.2でQは50.26秒石、Rは122.33秒コピー不可。仮説依存が残る|
|opposing_hypotheses|Rで新規失敗。統合した経路が明示された旧方式を無視。R1で呼出経路を修正し回復|
|steal_and_staggered_absorption|R/R1新規。初期(9,2)兵により効果数3→4。盤面初期条件の変更。空盤試験では明示的にEmptyを指定する|
|arrival_and_paralysis、attack_after_contact_and_path_release、retreat_does_not_redirect_a_coin|R/R1新規。出現直後の攻撃待ちで壁・麻痺・銭が遅れる。first_interval=0のみ戻すとContact全7件合格。13人開幕は即初撃で悪化。全敵への適用は未確認の回帰リスクとして残す|

[accept.py](accept.py)は監査の固定読込先を実装と採点行だけ差し替える。旧版ではAT4が浮上後も呼び続け[Rで例外](after-AT.log)。掲示板#201でClaudeが原本を更新後、SHA256 8652bacb15bbc78eadd2d9620cb0ef9e410ef679b364e2d7f39475212f3168a4 でQ/R/R1を再実行。R1は[訂正前も2/6](R1-AT.log)。

- AT1失敗。water8成立、seven23は138.36秒DP不足、D02は操作完了前の侵入でerrorsが空でも無効。
- AT2合格は水影の早死に回避のみ。挟潮3体麻痺まで保証しない。AT3は4件SP不足で失敗。別入力による時刻調整は採点外。
- AT4合格。無出口を有限化。AT5・6は旧案で失敗。固定遅延89.04秒に山が置けず、無摂動も10/20Hzで無効。[中央に変更した別試験](current-center.log)はAT5・6も合格して4/6。元の点数と合算しない。
