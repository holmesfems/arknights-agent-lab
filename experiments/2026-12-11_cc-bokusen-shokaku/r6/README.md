# Goal 4 オフライン再生環境

[結果と採否](REPORT.md) ・ [次回の実機候補](NEXT.md) ・ [引き継ぎ](HANDOFF.md)

実験ディレクトリ experiments/2026-12-11_cc-bokusen-shokaku からPython 3.14、UTF-8で実行する。既存g28のソース・データを利用し、実機やエミュレータは呼び出さない。R5の既定コマンドも前段の g28/r6 も変更していない。

```powershell
python -B -X utf8 r6/engine.py r6/plans/branch0.json --until 210
python -B -X utf8 r6/engine.py r6/inputs/G3A10.json --until 140 --options '{"variant":"r5"}'
python -B -X utf8 r6/test_goal.py
python -B -X utf8 r6/search.py r6/inputs/G3A10.json linked 28 29 --gate 120
python -B -X utf8 r6/search.py r6/inputs/G3A10.json pair 28 29 --grid --width 3 --until 120
```

[engine.py](engine.py) の Model(plan, **options).run(end, samples, 30) は既定 field、切替 r5 / outgoing / full。shape は base / tile / radius、delay は素質候補を再評価するまでのF、link は通常連結F、writer は挟潮の発射後待ちF、reverse は同時処理順の感度試験。攻撃開始・HP等の調査は trace=True。R5で受け取れる plan.model、plan.stage も使用可。全操作を指定した順に実行する。早期終了時の未実行操作も残す。

[search.py](search.py) は台本、結果名、0始まりの操作番号を指定。複数番号なら同フレーム数ずらし、--grid で直積探索。幅は既定±15F、Fは1/30ゲーム秒、録画のコマとは独立。--gate は生存確認秒、--until は終了秒。gate は指定操作が通り、確認時にトラゴーディア生存、侵入なし。actions は全操作受理、no_leak は終了秒まで無侵入か勝利、win は通常再生のVICTORYかつ57撃破。upper は実際に上侵入した分岐。途中停止は無侵入成功に数えない。wall / cages は終了時、gate_wall / gate_cage は確認時の山といずれかの檻。all は離れた区間を含み、center は0を含む区間、nearest は最寄りの区間。時系列逆転は ORDER として除く。

同一シミュレーション内の分岐は snapshot(plan,cut,end) を一度作り、base.fork(modified_plan).run(end) を繰り返す。cut 未満の全操作、編成、設定、終了時刻、更新周波数は共通。cut 時刻に架空の更新を足さない。分岐前に終局した場合は新しい開始点が必要。前半のログ行は読み取り専用として共有する。保存先はメモリ上。実行中の録画や端末を保存・復元する機能はない。

## 再集計

手元の録画と実行ログはリポジトリ直下の tmp/cc/film 以下。ログがない環境でも inputs と logs の保存分から診断できる。再変換は該当する出力を更新するため、原本のハッシュが同じ場合に再現となる。

```powershell
python -B -X utf8 r6_probe.py
python -B -X utf8 r6/convert.py --through 14
python -B -X utf8 r6/diagnose.py
python -B -X utf8 r6/foot.py
python -B -X utf8 r6/stones.py G3A02 G3A03 G3A04 G3A05 G3A06 G3A07 G3A08 G3A09 G3A10 G3A11 G3A12
python -B -X utf8 r6/compare.py
python -B -X utf8 r6/panel.py
python -B -X utf8 r6/sensitivity.py G3A03 G3A04 G3A05 G3A06 G3A07 G3A10 G3A11 G3A12 G3A13
python -B -X utf8 r6/branch.py
python -B -X utf8 r6/upper.py
python -B -X utf8 r6/bridge.py
python -B -X utf8 r6/script.py
python -B -X utf8 r6/robust.py
python -B -X utf8 r6/extend.py
python -B -X utf8 r6/reorder.py
```

[convert.py](convert.py) は実行原本の手順にログを順次対応付ける。未知の操作以降は unmapped として入力から除外する。座標は既知ジェスチャの辞書と lab_pos が根拠。分割が再同期するまで先行ログの末尾から経過秒を加算。原本に残る未実行の末尾は unexecuted。ログのステータス logged は端末側確認が通ったという意味で、全操作の画像確認を保証しない。映像の死亡・誤配置注釈だけは試行別の観測データ。モデルや探索条件に録画IDを渡さない。

[diagnose.py](diagnose.py) は引数にG3A番号を並べて対象を絞れる。まず brief のみ読む。evidence の points は分割名、操作名、戦闘秒、予測DP、予測撃破、予測残枠、予測石在庫、保有字、未配置オペレーター、相違項目の順。差分は [予測,実測]。札枚数は7名のセンター展開中に控え＋刀＋配置中のウァン・マゼランの各トークン札として概算。映像にないSP値・石残数・手札は採点対象から外す。SPはログで確認できた発動可否だけを操作直前に照合。frame は wall_s に近い記録コマで、発生コマはその前後を確認する。戦闘秒と映像秒の単純な換算は禁止。
