# 目的別の機能索引

初回は [導入ガイド](getting-started.md) と [運用ルール](../README.md#研究スタンスと運用上の安全ルール厳守) を確認する。以下のリンクは実装か手順書に直接つながる。引数の詳細は [共通 CLI の説明](../scripts/README.md) でファイル名を検索する。

## 保存した動画・画像を調べる

| やりたいこと | 最初に使うもの | 結果と判断のポイント |
|---|---|---|
| 動画が読めるか確認する | [doctor.py](../scripts/doctor.py) `--video tmp/reference.mp4` | 環境と動画の読み込みを確認 |
| 参考動画の冒頭 3 手を抜き出す、FK を調べる | [fk_video.py](../scripts/fk_video.py) の `frame` → `timeline` → `sheet` | 録画フレーム指定の切り出し → コストバーの推移 → tick ごとの一覧画像。[停止・倍速の扱い](../knowledge/mechanics/video-replay.md) |
| 参考動画と自分の試行のずれを探す | [戦闘比較室](compare-runs.md) / [compare_runs.py](../scripts/compare_runs.py) | 比べる操作の手前で同期し、その後で最初に違う場面を探す |
| 操作マーカー付きの戦闘をまとめて見返す | [録画と再生の手順](compare-runs.md#一つの戦闘を操作から見返す) / [recording_review.py](../scripts/recording_review.py) | 保存済みの録画からローカル HTML を生成。選択・入力・確認の直前に移動できる。新しく収録する `play --record-video` は実機を操作する |
| スクショから DP・撃破数・耐久・残り配置数を読む | [state_detect.py](../scripts/state_detect.py) に画像パスを渡す | 戦況を JSON 化。`live` は実機を読む |
| 編成から手札の名前を割り出す | [squad_roster.py](../scripts/squad_roster.py) の `read` → `cards`。両方に `--image` を指定 | 編成画像と名前 → roster.json → 戦闘画像で照合。[日本版の枠番号](getting-started.md) と `sure` を確認 |
| 敵の出現や演出から時刻を推定する | [battle_clock.py](../scripts/battle_clock.py) の `learn` / `replay`、[scene_match.py](../scripts/scene_match.py) | 敵の目印で時計を補正。特定の場面は画像の一部を照合。[時刻と精度](../knowledge/mechanics/timing-and-clock.md) |

画像処理を直すときは、日本語パスを含む画像の読み書きは [cv_files.py](../scripts/cv_files.py)、画像からの文字抽出は [win_ocr.ps1](../scripts/win_ocr.ps1) の入力形式と認識言語を確認する。

## チャートと配置を端末なしで検証する

| 確認したいこと | 入口 | 検証できる範囲 |
|---|---|---|
| 条件・行動の書き方 | [chart/1 の例](../scripts/testdata/sample.chart.json) / [chart.py](../scripts/chart.py) | `when` は成立まで待機、`if` は不成立なら見送り。[timeline.py](../scripts/timeline.py) の `check` で書式を検証 |
| ステージ名から配置先を引く | [登録盤面](../knowledge/stages/boards/README.md) / [chart_board.py](../scripts/chart_board.py) | `timeline.py plan` でマスから画素への変換を確認 |
| マスがずれる、未登録の盤面を追加する | [盤面のひな形](../knowledge/stages/board.template.json) / [board_preview.py](../scripts/board_preview.py) | 通常時の選択と札を持った時の配置を別々の画像に重ねて確認 |
| DP 不足で行動が変わるか試す | [chart_ops.py](../scripts/chart_ops.py) → [chart_sim.py](../scripts/chart_sim.py) / [澄墨の分岐テスト](../experiments/2026-12-11_cc-bokusen-shokaku/test_chart_sim.py) | 対応するモデルでの行動を確認。実機の成否は別途記録 |

リポジトリ直下で試せる例。導入ガイドと同じ Python を使う。

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py scripts/timeline.py check scripts/testdata/sample.chart.json
& $py scripts/timeline.py plan experiments/2026-12-22_is5-sarkaz-d10/lesson.chart.json
```

## 実機の観測と入力を分ける

対象の版・インスタンス・ローカルプロファイルと、依頼された範囲を先に確認する。[画面と操作の知見](../knowledge/ui-and-controls.md) と [実機の準備](getting-started.md) を参照。

| 目的 | 入口 | 実機への影響 |
|---|---|---|
| 接続先やキャプチャの不具合を調べる | [ak_backend.py](../scripts/ak_backend.py) → [MuMu](../scripts/ak_mumu.py) / [Win32](../scripts/ak_window.py) | 取得と入力の両方を扱う。呼び出し元を確認 |
| 録画、コストバーの計測 | [ak_recorder.py](../scripts/ak_recorder.py) / [cost_bar.py](../scripts/cost_bar.py) | 実機画面を取得。保存先と終了条件を指定 |
| 開始時の手札と配置先を確認する | [timeline.py](../scripts/timeline.py) の `play --dry-run` | 実機を読む。後から出る札やスキルの成否は未確認 |
| 少し進める、条件で止める、配置する | [step_ctrl.py](../scripts/step_ctrl.py) の `step` / `wait-until` / `batch` | ポーズも入力に含む。誤認識時は止める |
| チャートを実行する | `timeline.py play` → [chart_device.py](../scripts/chart_device.py) | 実際に入力する。短い区間で停止条件と引き継ぎ地点を決める |

## 周回・基地・求人・日課

基本は MuMu 大陸版 1600×900。操作や消費を伴うため、機能調査ではソースと [各コマンドの説明](../scripts/README.md) を読む。**日課の dry-run でも入力が起こり得る。**

| 目的 | 入口 | 選び分け・注意点 |
|---|---|---|
| 通常周回・イベント周回・殲滅 | [daily_farm.py](../scripts/daily_farm.py) / [event_farm.py](../scripts/event_farm.py) / [annihilation.py](../scripts/annihilation.py) | 通常周回の `detect` は観測、`--dry-run` は回数設定まで操作。イベントは在庫で行き先を選択。殲滅は全権委任 |
| 基地の受け取り・交代・ドローン・手がかり | [daily_base.py](../scripts/daily_base.py) | 資源消費やフレンドへの送付を含む。対象処理を確認 |
| 基地シフト・队列の編集 | [base_queue.py](../scripts/base_queue.py) / [最適化の記録](../experiments/2026-12-09_base-shift-optimize/report.md) | `check` も部屋を切り替えるタップを行う。`apply` は隊列を書き込む |
| 公開求人のタグ計算・募集 | [recruit_api.py](../scripts/recruit_api.py) / [daily_recruit.py](../scripts/daily_recruit.py) | タグ計算は外部 API を利用。実機の `read-tags` と募集を区別。[日本版](../experiments/2026-12-08_jp-recruit/report.md) は `--region jp` |
| 信用受け取り・購買・任務報酬 | [daily_shop.py](../scripts/daily_shop.py) / [daily_missions.py](../scripts/daily_missions.py) | 信用の受け取りだけなら `--claim-only`。通常のショップ処理は購入を含む |
| 複数の日課をまとめる | [daily_all.py](../scripts/daily_all.py) | 殲滅から任務まで複数の操作を含む。個別依頼は上の該当機能へ |

## 実験の根拠と引き継ぎを探す

- **危機契約・澄墨** — [900 / 920 の実機記録](../experiments/2026-12-11_cc-bokusen-shokaku/README.md)、[マゼラン 870 の試行](../experiments/2026-12-11_cc-bokusen-shokaku/r7/wideb/LIVE.md)。旧プランは実験専用形式。過去の再開指示は記録として読み、入力し得る play.py や film.py を調査目的で起動しない。
- **統合戦略・サルカズ D10** — [攻略知見](../knowledge/stages/is5-sarkaz.md)、[初期の探索と緊急授業](../experiments/2026-12-22_is5-sarkaz-d10/report.md)、[初手の手札と配置枠](../experiments/2026-12-23_is5-sarkaz-d10/report.md)。
  - [12/24 の 5 周](../experiments/2026-12-24_is5-sarkaz-d10/report.md) と [12/25 の R16・R17](../experiments/2026-12-25_is5-sarkaz-d10/report.md) で、フレモント第1形態の撃破時点を比較。影への着弾とウィシャデル S3 の残弾を同時に見る。
- **統合戦略・歳の界園志異 grade 0** — [初戦「まともな商売」の探索](../experiments/2026-12-26_is6-sui/README.md) から [鎮撫之儀までの完走記録](../experiments/2026-12-26_is6-run/README.md) までが同じ 1 周。初戦を含む全 9 戦で戦闘中の耐久損失は 0。
  - [全戦の予測と実測](../experiments/2026-12-26_is6-run/comparison.md) で、初戦の 2 手を維持できた例と、最終戦で最初の 3 配置の後に立て直した例を比較。[再検証の手順](../experiments/2026-12-26_is6-run/reproduce.md) から出撃前 28 手と実測 35 手を照合できる。
- **フレーム検証・観測量の削減** — [CF-8 ホルン](../knowledge/stages/cf-8.md)、[画像と数値の使い分け](../experiments/2026-12-08_token-reduction/report.md)、[エージェントの操作知見](../knowledge/agent-operation.md)。
- **新しい実験** — [レポートひな形](../experiments/_template/report.md) に試行条件と差を残し、再利用できる知見は [knowledge](../knowledge/README.md) へ移す。共通機能を追加したら、この索引の該当行に目的・入口・実機への影響を追記する。
