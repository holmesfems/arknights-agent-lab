# scripts/ — 操作・計測・録画解析ツール群

アークナイツを「一時停止＋可変タイムステップの疑似ターン制環境」として扱うための共通 CLI / Python モジュール群。

## 構成

| ファイル | 役割 |
|---|---|
| `ak_window.py` | Win32 バックエンド（Google Play Games 等）：ウィンドウ検出・DPI Aware・最小化復元・オーバーレイ窓チェック・画面キャプチャ・`SendInput` クリック |
| `ak_mumu.py` | MuMu `nemu_ipc` バックエンド（`external_renderer_ipc.dll`）：共有メモリ経由の超高速フレームバッファ取得・低遅延タッチ入力（オーバーレイ窓・キーガイド非干渉） |
| `ak_backend.py` | `win32` / `mumu` バックエンドを統一インターフェースで抽象化 |
| `cost_bar.py` | 戦闘中コストバーのリアルタイム計測・`--sample` による `px_per_tick` 自動較正・`--calib` 可視化・プロファイル保存 |
| `step_ctrl.py` | 原子ステップ＆バッチ操作（`step` / `pause-action` / `click-observe` / `drag-observe` / `batch` / `preview-ui`）。複数操作＋前後コストバー差分・スクショを 1 コマンドで JSON 出力 |
| `ak_recorder.py` | OBS 不要の自前バックグラウンド録画（`nemu_ipc` / Win32 対応、2スレッド書き出し・`--duration` / `--stop-file` 制御・同時コストバー記録） |
| `daily_farm.py` | デイリー周回の代行（MuMu CN 1600×900）。前回のステージへ移り、理性を OCR で読んで「代理指挥+」の回数を合わせ、理性が尽きるまで出撃する。`--dry-run` / `--max-runs` / `detect` |
| `daily_base.py` | 基建のデイリーメンテ（MuMu CN 1600×900）。待办事项の受け取り・队列轮换・干员休整、赤金の残量でドローンの行き先を決めて全投入、線索をフレンドへ送って受け取り、基建から出る。`read-gold` / `--skip-*` |
| `daily_recruit.py` | 公開求人のデイリー（MuMu 1600×900、大陸版・`--region jp` で日本版）。終わった枠を聘用し、空いた枠はタグを読んで astesiabot で★4以上の確定を探し、無ければ联络次数でタグを更新、9 時間で募集する。`read-tags` / `--no-refresh` |
| `daily_shop.py` | 信用交易所のデイリー（MuMu CN 1600×900）。信用を受け取り、左上から順に売り切れ以外を買って、信用が足りなくなったら止まる。`--claim-only` |
| `daily_all.py` | デイリーを全部まとめて（MuMu CN）。剿灭 → 理智の周回（イベント）→ 基建 → 公開求人 → 信用交易所 → 任務。`--skip` |
| `annihilation.py` | 剿灭作战（当期委托のみ・全权委托のみ）を 1800 / 代理卡 / 理智が尽きるまで |
| `event_farm.py` | 登録したイベントの周回ステージのうち、ドロップの在庫が一番少ないステージを開く（`daily_farm.py` が周回） |
| `daily_missions.py` | 任務の報酬の受け取り（MuMu CN 1600×900）。日常任务・周常任务のタブで收集全部 → ✓ |
| `win_ocr.ps1` | Windows 標準の OCR（Windows.Media.Ocr）で画像をまとめて読む。`-Lang`（例 `zh-Hans-CN`）で言語を指定できる。`daily_*.py` が使う（追加インストール不要） |
| `templates/mumu-cn-1600x900/` | 画面判定用の UI の切り抜き（ボタンの文字など）と位置（`templates.json`） |
| `templates/mumu-jp-1600x900/` | 日本版の公開求人の切り抜き（画面の文字・タグ）。位置は大陸版と同じ |
| `recruit_api.py` | `astesiabot.com/recruitment/` へ公開求人タグ（日中英対応）を POST して確定組み合わせを照会 |
| `fk_video.py` | 録画 `.mp4`（`ak_recorder.py` / OBS）からコストバー時計で全フレームをゲームティック化し、1 ティック（または N ティック）ごとのコンタクトシートを生成 |
| `test_core.py` | 実機なしでコストバー検出・ティック換算・動画解析・フレームバッファ変換を検証する単体テスト |

## セットアップ

```powershell
pip install -r scripts/requirements.txt
```

## 初回較正ワークフロー（Google Play Games 版）

1. **ウィンドウ認識の確認**
   ```powershell
   python scripts/ak_window.py --process crosvm.exe info
   ```
2. **プロファイル雛形をコピーしてボタン位置を視覚確認**（戦闘中の一時停止画面で実行）
   ```powershell
   Copy-Item knowledge/profiles/template.json knowledge/profiles/default.json
   python scripts/step_ctrl.py preview-ui --profile knowledge/profiles/default.json --out tmp/ui_preview.png
   ```
   `tmp/ui_preview.png` を見て、`pause_btn` / `speed_btn` / `manual_btn` / `cost_bar_box_rel` がズレていれば `default.json` の比率座標を調整する。
3. **コストバーの `px_per_tick` を自動較正**（戦闘が流れている状態で 3〜5 秒サンプリング）
   ```powershell
   python scripts/cost_bar.py --profile knowledge/profiles/default.json --sample 4 --save-profile knowledge/profiles/default.json
   ```
   必要なら `--calib tmp/cost_bar_calib.png` で検出ラインが正しくバーに乗っているか確認する。
4. **原子ステップのテスト**（まず `--dry-run` でオーバーレイ被りがないか確認）
   ```powershell
   python scripts/step_ctrl.py step --profile knowledge/profiles/default.json --dry-run
   python scripts/step_ctrl.py step --profile knowledge/profiles/default.json --wait-ms 30 --save-dir tmp/step_test
   ```

## デイリー周回の代行（`daily_farm.py`, MuMu CN）

ホーム・終端・ステージ画面のどれかから始められる。結果は JSON で出る（終了コード 0 = 完了、2 = 要確認、1 = エラー）。

```powershell
# 画面の判定とスコア（何も押さない）。--ocr で理性・コストも読む
python scripts/daily_farm.py detect --ocr
# 回数を合わせるところまで（开始行动は押さない）
python scripts/daily_farm.py --dry-run
# 本番。理性を使い切ったらホームへ戻る
python scripts/daily_farm.py
python scripts/daily_farm.py --max-runs 5
```

流れ：ホーム → 終端 → 前往上一次作战 → 代理指挥がオンか確かめる → 回数のホイールを 1 段下げてコストの差から 1 回分の理性を求める → 回数 = min(10, 理性 ÷ 1 回分) に合わせる → 开始行动 → 出撃 → 結果 → くり返し → ホーム。

- **开始行动を押す条件**：画面がステージ画面のまま（ホイールなどが開いていない）、読んだコストが「回数 × 1 回分」と一致し、かつ理性以下。どれかが読めない・合わないときは押さずに止まる
- 理性・コストは切り抜き方を変えて何通りか OCR し、多数決で決める（Windows OCR は切り抜きによって読み落とす値が変わるため）。回数の数字（×1 など 1 文字）は OCR が読み落とすので読まず、コストから求める
- 知らない画面（理性の回復画面、ポップアップなど）では何も押さずに止まり、スクショを `tmp/daily_farm/<日時>/` に残す
- 戦闘の終わり際に出る「失误风险」の黄色い帯が 45 秒以上消えないときも止まる
- 座標・切り抜きは 1600×900 の大陸版クライアント（2026-12-07 時点）で確かめたもの

## 基建のデイリーメンテ（`daily_base.py`, MuMu CN）

ホーム画面から始める（基建の中からだと赤金を読めないので、ドローンは飛ばす）。結果は JSON（終了コード 0 = 完了、2 = 要確認、1 = エラー）。

```powershell
python scripts/daily_base.py
# 倉庫の赤金だけ読む（ホーム画面から）
python scripts/daily_base.py read-gold
# 部分だけ：ドローン・線索・队列轮换/干员休整を外す、最後に基建に残る
python scripts/daily_base.py --skip-drones --skip-clues --skip-shift --stay
```

流れ：倉庫で赤金を読む → 基建 → 🔔 待办事项 → 可收获・订单交付・干员信赖・材料产出を受け取る（材料产出のダイアログは ✓）→ 队列轮换 → 干员休整 → 帯を閉じる（全施設が見える縮小表示になる）→ ドローン → 待办事项をもう一度受け取る → 会客室の線索 → 首页 → 離脱の確認 ✓。

- **ドローン**（ユーザーの方針）：赤金 ≥ 500 → 貿易所。注文ごとの「无人机协助 → 最多 → 确定」を、ドローンが尽きるか注文が 10/10 になるまでくり返す（1 注文およそ 70 機）。赤金 < 500 → 製造所の一覧から赤金を作っている所を探し、▶▶ → 最多 → 确定。赤金が読めないときはドローンを使わない。ドローンで仕上がった注文・製品は、そのあと待办事项の帯から受け取る（`bar_collected_after_drones`）
- **線索**：快捷传递重复线索（重複分。手持ちの空きを作る）→ 接收线索の全部收取 → 每日の線索を领取 → 快捷置入（オレンジのとき）→ 7/7 で「解锁线索」が白くなっていれば押して線索交流を始める（`clue_exchange`: started / running / not_ready）→ 在庫が 6 以下になるまで手持ちの先頭をフレンドへ送る。手で送るのをボードを埋めた後にするのは、ボードに要る線索を送ってしまわないため
- 専精訓練は扱わない（素材を使うので、別の実験で個別に呼ぶ）。帯に残っていると notes に出る
- 通信中の表示（「正在提交反馈至神经……」）でタップが消えることがある。押した画面がまだ出ているときだけ押し直し、別の画面なら止まる
- 基建の数字の 0 は斜線つき（Ø）で、日本語 OCR は「の」と読むので 0 に直して読む
- 大陸版はときどきタイトル画面へ戻される（再ログイン）。その場合は知らない画面として止まるので、开始唤醒 を押してからやり直す

## 公開求人のデイリー（`daily_recruit.py`, MuMu CN / JP）

ホーム画面か公開求人の一覧から始める。結果は JSON（終了コード 0 = 完了、2 = 要確認、1 = エラー）。

```powershell
python scripts/daily_recruit.py
# 联络次数（タグの更新）を使わない
python scripts/daily_recruit.py --no-refresh
# 募集の設定画面で、タグの読み取りと確定の組み合わせだけ見る
python scripts/daily_recruit.py read-tags
# 日本版（同じ MuMu で日本版を開いているとき）
python scripts/daily_recruit.py --region jp
```

流れ：公开招募 → 終わった枠を聘用候选人 → SKIP → 結果をタップで送る → 空いた枠ごとに設定画面を開いてタグを読む → 確定の組み合わせを選ぶ → 時間を 09:00:00 に → 确认。

- **タグの読み取り**：`templates/mumu-cn-1600x900/recruit_tags/` のタグ画像と照合（一致 0.96 以上、他は 0.8 以下）。合わないタグは Windows OCR（中国語 `zh-Hans-CN`）で読み、タグの語彙のいちばん近いものに直す（読みの変種のうち 2 つ以上が一致したときだけ）
- **選び方**：astesiabot（`recruit_api.py`）の答えから、★4 以上が確定する組み合わせのうち最低★がいちばん高いもの（同じならタグの少ない方）。★1 のロボットの組み合わせは選ばない。無ければ联络次数が残っている間だけタグを更新し（最大 3 回）、最後はタグなしで 9 時間
- **高级资深干员**（★6 の可能性）が出た枠と、読めないタグがある枠は**何もせずユーザーに残す**（読めないタグが高级资深干员かもしれないので、更新で消さない）
- **日本版**（`--region jp`）：画面の並びとタップの位置は大陸版と同じ。違うのはタグの語彙（前衛タイプ…上級エリート…ロボット）、OCR の言語（`ja-JP`）、画面の文字の切り抜き（`templates/mumu-jp-1600x900/`）。★6 の可能性は**上級エリート**で、出た枠はユーザーに残す。astesiabot は日本版の職業タグを「タイプ」抜きで返す（先鋒タイプ → 先鋒）ので、画面のタグに戻してから選ぶ。タグ画像は 2026-12-08 に見た 13 種だけで、ほかは OCR で読む。近距離と遠距離は画像の一致が 0.93 まで近いので、1 位と 2 位の差が 0.03 未満なら画像では決めず OCR に回す
- `daily_all.py` からは大陸版だけ呼ぶ（日本版は単独で `--region jp`）
- 立即招募（加急许可を使う）と停止招募は押さない。时间は設定後に画面で 09:00:00 を、選んだタグは青くなったことを確かめてから确认する

## 信用交易所のデイリー（`daily_shop.py`, MuMu CN）

ホーム画面か采购中心から始める。

```powershell
python scripts/daily_shop.py
# 信用の受け取りだけ
python scripts/daily_shop.py --claim-only
```

流れ：采购中心 → 信用交易所のタブ → 收取信用（出ていれば）→ 上の段の左から、下の段の左から順に 10 マス → 売り切れは飛ばす → 購入画面に信用の F コインの値段が出ていることを確かめて购买物品 → 获得物资の ✓。

- 信用が足りないと「信用不足，无法购买」で購入画面が残る。そこで画面を閉じて終わる（ユーザーの方針：足りなくなったら止めて良い）
- 采购中心のトップ（有料パック）と他のタブには触らない。値段が信用でないマスが出たら止まる

## 任務の報酬（`daily_missions.py`, MuMu CN）

ホーム画面か任務の画面から始める。日課の最後に呼ぶ（他の日課で達成した任務の分も受け取れる）。

```powershell
python scripts/daily_missions.py
```

流れ：任务 → 日常任务のタブ → 收集全部（出ていれば）→ 获得物资の ✓ → 周常任务のタブ → 同じ → 戻る。收集全部の帯が出ていないタブは受け取るものがない。主线任务・特勤任务には触らない。

## デイリーを全部まとめて（`daily_all.py`, MuMu CN）

ホーム画面から始める。ユーザーの決めた順に、各ステップをホーム画面から始めてホーム画面で終える。

```powershell
python scripts/daily_all.py
# 一部を外す
python scripts/daily_all.py --skip annihilation,farm
```

1. **剿灭**（`annihilation.py`）：终端の TO-DO の合成玉 → **当期委托だけ**、**全权委托だけ**（常态事务代理卡 1 枚 + 理智 25、戦闘なし）。週の 1800・代理卡・理智のどれかが尽きるまで。全权委托が出ない（代理卡切れ、新しい当期委托をまだ手で片付けていない）ときは人間に回す
2. **理智の周回**：登録したイベント（`templates/mumu-cn-1600x900/events/<code>/event.json`）が開催中なら `event_farm.py` でステージを選び、`daily_farm.py` が代理指挥 ×N で理智が尽きるまで回す。登録イベントがないときは飛ばして報告（資源収集のステージは未対応）
3. 基建 → 4. 公開求人 → 5. 信用交易所 → 6. 任務の報酬

- ステップが知らない画面で終わったら、そこで全体を止める（何も押さない）。人間の判断だけが要るステップ（代理卡切れなど）はホーム画面に戻っていれば次へ進む
- 剿灭を回すと终端の「前往上一次作战」が剿灭の地図になる。そのため周回ステージはこれに頼らず、イベントの入口から開く

## イベントの周回ステージ（`event_farm.py`, MuMu CN）

イベントごとに入口・画面の作りが違うので、**イベントごとに一度手で入って登録**し、終了日時までスクリプトを使う（ユーザーの方針）。ホームの右上のバナーが周回イベントでないとき・バナーが 2 つのときは登録しない（人間の判断）。

```powershell
# 在庫を読んでステージを選ぶだけ（出撃はしない）
python scripts/event_farm.py
```

登録するもの（`templates/mumu-cn-1600x900/events/<code>/`）：

- `event.json`：名前、`battle_end`（作战结束时间、+08:00）、入口の手順（ホームのバナー → 拠点 → ステージの地図）、周回ステージとドロップ
- `hub.png`：拠点の画面の目印（作战结束时间の文字）。バナーが別のイベントだと一致せず止まる
- `label_<stage>.png`（地図のステージ名の札）・`title_<stage>.png`（選んだときの右上のステージ名）

周回ステージは、後半 3 ステージ（最後が報酬なしのボス戦ならその 1 つ前から 3 つ）。毎回、各ステージの報酬 → 概率掉落の素材のカードの「库存」を読み、一番少ないステージを回す。終了 1 時間前からは使わない。

## 安全設計

- クリック実行前に `WindowFromPoint` でクリック先座標が対象ウィンドウに属しているか検証し、別アプリの透明オーバーレイ窓などが上に乗っている場合はクリックを中止する（`--force` 指定時を除く）。
- 権限昇格ハックやメモリ改変・アンチチート回避は一切行わない。通常権限の Win32 標準 API（`SendInput` / `ImageGrab`）のみを使用する。
