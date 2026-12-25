# scripts/ — 操作・計測・録画解析ツール群

アークナイツを「一時停止＋可変タイムステップの疑似ターン制環境」として扱うための共通 CLI / Python モジュール群。

目的から探す場合は [機能索引](../docs/tools.md) で、保存ファイルだけで試せる方法と実機への影響を確認してください。

## 構成

| ファイル | 役割 |
|---|---|
| `ak_window.py` | Win32 バックエンド（Google Play Games 等）：ウィンドウ検出・DPI Aware・最小化復元・オーバーレイ窓チェック・画面キャプチャ・`SendInput` クリック |
| `ak_mumu.py` | MuMu `nemu_ipc` バックエンド（`external_renderer_ipc.dll`）：共有メモリ経由の超高速フレームバッファ取得・低遅延タッチ入力（オーバーレイ窓・キーガイド非干渉） |
| `ak_backend.py` | `win32` / `mumu` バックエンドを統一インターフェースで抽象化 |
| `cost_bar.py` | 戦闘中コストバーのリアルタイム計測・`--sample` による `px_per_tick` 自動較正・`--calib` 可視化・プロファイル保存 |
| `step_ctrl.py` | 原子ステップ＆バッチ操作（`step` / `pause-action` / `click-observe` / `drag-observe` / `wait-until` / `batch` / `preview-ui`）。複数操作＋前後コストバー差分・画面の数字（`state`）・必要なときだけのスクショを 1 コマンドで JSON 出力 |
| `state_detect.py` | 戦闘画面を数字の JSON にする（場面・倍速・コスト・撃破数・耐久・残り配置数・待機欄の札）。テンプレート照合だけで 1 枚 5 ms 前後 |
| `scene_match.py` | 停止中の画面の一部を 1F ごとのテンプレートと比べて、戦闘の何 F 目かを決める（チャートの `after_match`）。テンプレート作りも（下の「場面の一致」） |
| `squad_roster.py` | 出撃欄の札が誰か（MuMu CN 1600×900）。編成画面で名前を OCR で読んで絵を切り抜き（`read` → `roster.json`）、戦闘中は札をその十数枚とだけテンプレート照合する（`cards`、`state_detect.py --roster`）。札 12 枚で 0.3 秒前後 |
| `timeline.py` | 攻略チャート（`chart/1`）または旧形式のタイムラインを再生し、計画からずれたら止まって状態を返す |
| `chart.py` | 攻略チャートの書式と、戦況から次の行動を決める純粋な関数（端末・時計・待機なし） |
| `chart_ops.py` / `chart_device.py` / `chart_sim.py` | チャートの操作層：要求精度に応じた進め方と記録 / 実機（座標変換・手札・時計・入力確認） / シミュレータ |
| `battle_clock.py` | チャート用の戦闘の時計。動いていた時間を数え、決まった時刻に出る敵とコストバーで直す。録画から敵の目印を作る（`learn`）・録画で試す（`replay`） |
| `ak_recorder.py` | OBS 不要の自前バックグラウンド録画（`nemu_ipc` / Win32 対応、2スレッド書き出し・`--duration` / `--stop-file` 制御・同時コストバー記録） |
| `daily_farm.py` | デイリー周回の代行（MuMu CN 1600×900）。前回のステージへ移り、理性を OCR で読んで「代理指挥+」の回数を合わせ、理性が尽きるまで出撃する。`--dry-run` / `--max-runs` / `detect` |
| `daily_base.py` | 基建のデイリーメンテ（MuMu CN 1600×900）。待办事项の受け取り・队列轮换・干员休整、赤金の残量でドローンの行き先を決めて全投入、線索をフレンドへ送って受け取り、基建から出る。`read-gold` / `--skip-*` |
| `base_queue.py` | 基建の队列（进驻总览 → 编辑队列, MuMu CN 1600×900）。計画（plan.json）から各部屋の队列1・2 を書き込む。ピッカーでは兵種で絞って名前を OCR で探し、選ぶたびに左のパネルの名前で確かめる。`pick` / `set-queue` / `apply` / `activate-q1` / `check` |
| `data/cn_operator_class.json` | 大陸版のオペレーター名 → 兵種（ArknightsGameData zh_CN の character_table から。ピッカーの兵種フィルタと名前の照合に使う） |
| `daily_recruit.py` | 公開求人のデイリー（MuMu 1600×900、大陸版・`--region jp` で日本版）。採用後、★4以上確定を優先して9時間募集。日本版で指定ロボットを狙う場合は3時間50分。`read-tags` / `--no-refresh` |
| `daily_shop.py` | 信用交易所のデイリー（MuMu CN 1600×900）。信用を受け取り、左上から順に売り切れ以外を買って、信用が足りなくなったら止まる。`--claim-only` |
| `daily_all.py` | デイリーを全部まとめて（MuMu CN）。剿灭 → 理智の周回（イベント）→ 基建 → 公開求人 → 信用交易所 → 任務。`--skip` |
| `annihilation.py` | 剿灭作战（当期委托のみ・全权委托のみ）を 1800 / 代理卡 / 理智が尽きるまで |
| `event_farm.py` | 登録したイベントの周回ステージのうち、ドロップの在庫が一番少ないステージを開く（`daily_farm.py` が周回） |
| `daily_missions.py` | 任務の報酬の受け取り（MuMu CN 1600×900）。日常任务・周常任务のタブで收集全部 → ✓ |
| `win_ocr.ps1` | Windows 標準の OCR（Windows.Media.Ocr）で画像をまとめて読む。`-Lang`（例 `zh-Hans-CN`）で言語を指定できる。`-Lines` で行ごとの y 位置つき（何枚かを積んだ 1 枚を読むとき）。`daily_*.py` が使う（追加インストール不要） |
| `templates/mumu-cn-1600x900/` | 画面判定用の UI の切り抜き（ボタンの文字など）と位置（`templates.json`） |
| `templates/mumu-jp-1600x900/` | 日本版の公開求人の切り抜き（画面の文字・タグ）。位置は大陸版と同じ |
| `recruit_api.py` | `astesiabot.com/recruitment/` へ公開求人タグ（日中英対応）を POST して確定組み合わせを照会 |
| `fk_video.py` | 録画 `.mp4`（`ak_recorder.py` / OBS）からコストバー時計で全フレームをゲームティック化し、1 ティック（または N ティック）ごとのコンタクトシートを生成 |
| `test_squad_roster.py` | `squad_roster.py` の単体テスト（編成画面 2 種と戦闘の出撃欄 2 種の実スクショ、`testdata/squad_roster/`） |
| `test_core.py` | 実機なしでコストバー検出・ティック換算・動画解析・フレームバッファ変換・画面の数字・wait-until・タイムラインを検証する単体テスト（代表スクショは `testdata/state/`） |
| `templates/mumu-cn-1600x900/hud/` | `state_detect.py` の照合用：一時停止ボタン（▶ / ‖）・倍速（1X / 2X / >>>）・札のコストアイコン・HUD の数字（`digits/`） |

## 初回診断と日本版の準備

[導入ガイド](../docs/getting-started.md) の順に進める。以下のコマンド例の `python` は依存を入れた仮想環境の Python を指す。

- `doctor.py` は同梱チャート・画像で診断。`--video` は動画の先頭を確認。`--init-jp` は `tmp/mumu-jp.local.json` を作成する。`--profile` は設定と DLL の存在を検査し、`--capture 保存先.png` を付けたときだけ実機の画面を取得する。
- `board_preview.py` は保存済みの通常時と札選択時の画像に、`chart/1` の配置マスを重ねる。実機への入力は行わない。

## トークンを減らす道具

考え方と運用ルールは [knowledge/agent-operation.md](../knowledge/agent-operation.md)。

### 画面の数字（`state_detect.py`）

```powershell
# 保存したスクショを読む
python scripts/state_detect.py tmp/battle/m10.png
# いまの画面を読む（何も押さない）
python scripts/state_detect.py --profile knowledge/profiles/mumu-cn.json live
```

```json
{"scene": "battle_paused", "speed": "1x", "cost": 30, "enemies": [0, 65], "life": 3, "deploy_left": 8,
 "cards": [{"x": 85, "ready": true}, {"x": 219, "ready": true}]}
```

- `scene`：`battle_running`（‖）／ `battle_paused`（▶）／ `other`（戦闘の HUD が無い：結果画面・メニュー）／ `black`（ロード中）
- `speed`：`1x` ／ `2x` ／ `slow`（札を選んでいるスロー）
- `cost`：コストの数字。`enemies`：[撃破数, 総数]。`life`：耐久。`deploy_left`：剩余可放置角色
- `cards`：待機欄の札（左から）。`x` は札の右上のコストアイコンの位置（1600×900 の px。札の左端から 85 px）、`ready` は今置けるか（コストの数字が白＝置ける、灰色＝コスト不足か再配置中）。札を選んでいる間（`slow`）は全体が暗くなるので `ready` は `null`、選んだ札は持ち上がるので一覧から抜ける。札のコストの値は読まない（編成で決まっているので）
- 読めなかった値は `null`（推測しない）。座標はプロファイルの `hud`（基準 1600×900、違う大きさの画面は縮小・拡大してから読む）
- 2026-12 の MuMu CN の戦闘スクショ 223 枚で、Windows OCR が読めた値（コスト 114 枚・撃破数 142 枚）とすべて一致
- **まだ無いもの**：スキルが溜まったアイコン（配置中のオペレーター）。今は `wait-until` の `region_changed` で代わりに見る

### 札が誰か（`squad_roster.py`）

戦闘の前に編成画面（编队、または开始行动のあとの出撃前の画面）で一度だけ名簿を作り、戦闘中はその名簿と照合する。

日本版では出撃直前の画像と `--names tmp/names.json` を使って中国語 OCR を省ける。例は `{"0":"マゼラン","6":"マントラ","7":"イネス"}`。上段左から 0〜5、サポート枠 6、下段左から 7〜12。空き枠は省略し、後続の番号は詰めない。

```powershell
python scripts/squad_roster.py read --image tmp/squad.png --names tmp/names.json --out tmp/roster
python scripts/squad_roster.py cards --image tmp/normal.png --roster tmp/roster/roster.json
```

中国語 OCR を利用する場合は次の例を参照。

```powershell
# 編成画面を開いた状態で（保存したスクショなら --image）
python scripts/squad_roster.py read --out tmp/roster
# 戦闘中: 札に名前を付ける
python scripts/state_detect.py --profile knowledge/profiles/mumu-cn.json --roster tmp/roster/roster.json live
```

```json
{"x": 85, "ready": true, "name": "忍冬", "score": 0.63, "margin": 0.139, "sure": true}
```

- 名前：枠の下の名前を Windows OCR（`zh-Hans-CN`）で数通りに読み、`data/cn_operator_class.json` の名前のうち、読みと一続きで重なる文字が一番多いものにする（先頭の字が欠けた「能天使」より「新约能天使」）。空の助战枠は名前が付かないので名簿に入らない
- 照合：札の兵種・コストのアイコンより下の帯を、名簿の絵の中から倍率を変えて探す（`TM_CCOEFF_NORMED`）。明るさを打ち消すので、コスト不足・再配置中で暗い札も明るい札と同じに当たる
- `score` は一番合った名簿の絵との相関、`margin` は 2 番目の名前との差。`sure` は `score>=0.6` かつ `margin>=0.05`。`sure` が `false` の札は名前を当てにしない
- 2026-12-10 の 17-2 演習（12 人）で、出撃前の画面・编队のどちらの名簿でも、暗い札・明るい札とも 12/12（最小の差 0.08）
- 同じオペレーターが 2 枚（召喚物など）や、編成にいない札（助战・増援）は未確認

### 条件で自動ポーズ（`step_ctrl.py wait-until`）

一時停止中の戦闘から始め、再開 → 条件がそろったら一時停止 → 状態の JSON を返す。条件は複数書けて、どれか 1 つで止まる（OR）。

```powershell
python scripts/step_ctrl.py --profile knowledge/profiles/mumu-cn.json wait-until --until "cost>=12"
python scripts/step_ctrl.py --profile knowledge/profiles/mumu-cn.json wait-until --until "ticks>=90" --until "killed>=5"
# 範囲に敵が入ったら止める＋待っている間の変化を 1 枚に
python scripts/step_ctrl.py --profile knowledge/profiles/mumu-cn.json wait-until `
  --crop lane=0.05,0.2,0.4,0.5 --until region_changed=lane --until "ticks>=600" `
  --sheet lane --sheet-every 15 --save-dir tmp/w1
```

| 条件 | 意味 |
|---|---|
| `cost>=N` | コストの数字 |
| `ticks>=T` | 再開してからのティック（コストバー時計。1 コスト = 30 ティック） |
| `killed>=N` | 撃破数（`enemies>=N` も同じ） |
| `life<N` / `deploy_left<=N` / `ready_cards>=N` | 耐久・残り配置数・置ける札の数 |
| `region_changed=<切り抜き名>[:しきい値]` | 切り抜きの画素が開始時から変わった（平均の差、既定 12） |
| `scene!=battle_running` など | 場面 |

```json
{"stopped_by": "cost>=12", "ticks_elapsed": 61.3, "ticks_at_stop": 60.1, "overshoot_ticks": 1.2,
 "polls": 412, "at_stop": {"cost": 12, "killed": 3}, "after": {"state": {...}, "files": {...}}}
```

- 必ず止まる保険：`--timeout-ms`（既定 30 秒）、戦闘の HUD が消えた（クリア・失敗・ダイアログ）。HUD が消えたときは一時停止ボタンを押さない
- `overshoot_ticks` は条件を見てから一時停止が効くまでに進んだ分（2X では数ティック）。ぴったり止めたいところは 1X にしておく
- コストが 99 で止まっているとバーが読めず、`ticks` は進まない（`bar_gaps` に数が出る）
- `batch` の op にも使える：`{"op": "wait_until", "until": ["cost>=12"], "timeout_ms": 20000}`。自分の条件以外（時間切れなど）で止まったら、そこで batch を打ち切る（`continue_on_timeout: true` で続ける）

### 観測の軽量化（`step_ctrl.py` 全体）

- 返り値には毎回 `state`（上の数字）が入る。画像は `--save-dir` を付けたときだけ、要るぶんだけ保存する
- **全画面**：既定（auto）は、場面が変わったとき・戦闘以外の画面のときだけ。`--full` で必ず、`--no-full` で保存しない
- **切り抜き**：`--crop name=x0,y0,x1,y1`。戦闘中で `--crop` が無いときはプロファイルの `default_crops`（MuMu CN は盤面 `field`）
- **前の画像は保存しない**：`step` / `pause-action` などは操作の後だけ保存する（前回の「後」と同じなので）。両方要るときは `--save-before`
- **変化がなければ画像なし**：操作の前後で画素がほとんど変わらない（平均の差 < `--diff-threshold`、既定 0.8）ときは `"changed": false` だけ返す。`--always-save` で無効
- **縮小**：大きい画像は `--scale`（プロファイルの `obs_scale`、既定 0.5）で縮めて保存する。返り値の `files` に保存したパスと大きさ

### タイムラインの再生（`timeline.py`）

書式は 2 つあり、`check` / `play` が `format` を見て自動で見分ける。**新しく書くものは攻略チャート**にする。

#### 攻略チャート（`"format": "chart/1"`）

操作の間も録画するには `play` に `--record-video tmp/film/run1` を付ける。各試行に新しいフォルダーを使う。終了後に `python scripts/recording_review.py tmp/film run1` で、選択・入力・確認の目印から再生できる。[録画と見返し方](../docs/compare-runs.md#一つの戦闘を操作から見返す)を参照。

「どの戦況で、誰を、どのマスに、どう動かすか」だけを書く。画面座標・待機ミリ秒・端末の設定は書けない（`check` がはじく）。同じファイルを実機とシミュレータで使う。

```json
{
  "format": "chart/1",
  "stage": "DS-2",
  "squad": {"サイラッハ": {"skill": 3}, "イネス": {"skill": 2}},
  "steps": [
    {"id": "ines", "op": "deploy", "name": "イネス", "pos": [3, 0], "facing": "down"},
    {"id": "sail", "at": 24, "if": ["dp>=15"], "op": "deploy", "name": "サイラッハ", "pos": [4, 3], "facing": "right"},
    {"id": "ines_s2", "when": ["ready(イネス)"], "op": "skill", "name": "イネス"},
    {"id": "ines_out", "at": 249.2, "precision": "1F", "op": "retreat", "name": "イネス"}
  ]
}
```

- **上から順に**進む。きっかけは `at`（戦闘開始からの秒）か `after`（`["id", 秒]`：その操作から何秒後）か `after_enemy`（`["目印の名前", "42F"]`：その敵が出てから何秒・何フレーム後）か `after_match`（画面の絵が決めた場面になったとき。下の「場面の一致」）と、`when`（全部成り立つまで待つ条件）
- `if` はきっかけが来たときに 1 回だけ見る条件。外れたら**見送り**（`skipped`）。`else` で行き先を変えられる
- `by` は待つ期限（戦闘の秒）。過ぎたら `on_late`。操作の失敗は `on_fail`。どちらも書かなければ止まる。行き先は `"next"` / `"stop"` / `{"goto": "id"}`（後ろへだけ）
- 条件：`time` `dp` `killed` `life` `deploy_left` の比較、`ready(名前)` `field(名前)` `done(id)` `skipped(id)` `failed(id)`（頭に `!` で否定）。**読めなかった値は「不明」**で、成り立ったことにも外れたことにもせず待つ
- `op`：`deploy`（召喚物・設置物も。向きが無いものは `facing` を省く）、`skill`、`retreat`、`wait`（待つだけ）。`pos` は `[列, 行]`、左上が `[0, 0]`
- `precision` は `at` / `after` / `after_enemy` / `after_match` に対する許容誤差（`"1F"` = 前後 1 ゲームフレーム、1 秒 = 30F）。どう止めるかは操作層が選ぶ

```powershell
python scripts/timeline.py check chart.json
python scripts/timeline.py --profile knowledge/profiles/mumu-cn.json play chart.json --board board.json --roster tmp/roster/roster.json --dry-run
python scripts/timeline.py --profile knowledge/profiles/mumu-cn.json play chart.json --board board.json --roster tmp/roster/roster.json
```

`check` は書式だけを検査する。`plan` はさらにマップを選び、全分岐の各マスを通常時・札選択時の画素に変換する。どちらも端末に接続しない。実行は同じチャートを `play` に渡す。`--dry-run` は実機の画面を読む。

```powershell
python scripts/timeline.py plan experiments/2026-12-22_is5-sarkaz-d10/lesson.chart.json
```

`plan`、`board_preview.py`、`play` は [chart_board.py](chart_board.py) で[マップごとの設定](../knowledge/stages/boards/README.md)を共有する。`--board` を省くと `stage` の完全一致で選ぶ。操作だけのチャートなら `--stage 緊急授業` のように指定できる。未登録・同名の重複・ステージ名の矛盾・変換できないマスがあれば、実機に接続する前に止まる。

- `--board` でそのステージのマスと画素の対応ファイルを直接指定できる。何も選んでいない視点（`normal`）と札を選んだ傾いた視点（`tilted`）で、それぞれ 4 マス以上の足元の画素を書くと残りは射影で求める。高台などずれるマスは `exact` で直に指定する。`tiles` と `px` を両方省けば `exact` にあるマスだけ使える。チャートの名前と `roster.json` の名前が違うときは `names` に対応を書く

  ```json
  {"ref_size": [1600, 900],
   "views": {"normal": {"tiles": [[0,0],[9,0],[9,5],[0,5]], "px": [[322,166],[1350,166],[1450,719],[206,719]]},
             "tilted": {"tiles": [[0,0],[9,0],[9,5],[0,5]], "px": [[340,150],[1400,170],[1480,700],[230,690]], "exact": {"4,3": [750, 378]}}},
   "names": {"サイラッハ": "琴柳"}, "tokens": ["碁石"]}
  ```

  （数字は書き方の見本。ステージごとに測る）
- `--roster`：`squad_roster.py read` の `roster.json`。札は絵で見分けるので、並び順が変わってもよい
- `--time`：途中から始めるときの戦闘の秒（±0.5 秒でよい。コストバーか目印で合わせる）。`--marks`：敵の出現の目印（下の「時計」）。`--cruise fast`：精度の指定が無い待ちも 2 倍速で進める

**止め方の切り替え**（`chart_ops.py`）。許容誤差に収まるいちばん速い方法で止め、遠いうちは速い方法で近づく。

| 方法 | 進み方 | 停止の遅れ ± ばらつき（既定） | 使う精度の目安 |
|---|---|---|---|
| `fast` | 2 倍速 → 一時停止 | 11F ± 6F | 30F・10F |
| `normal` | 等速 → 一時停止 | 5F ± 4F | 指定なし（条件が成り立ったら止める）、時計が粗いときの 10F |
| `slow` | 選択中のスロー → 一時停止 | 2F ± 1.5F | 3F |
| `frame` | 選択中に再開して約 0.8F 後（0.13 秒後）に停止、時計を読む、をくり返す | 0.8F ± 0.2F | 1F |

遅れは [ui-and-controls.md](../knowledge/ui-and-controls.md) の実測、**ばらつきは仮の値**（`frame` だけは実機で測った。1 歩 0.5〜0.9F の 120 歩で、2F 以上進んだことは無い。1F 未満なので F を飛ばさない）。端末で測ったらプロファイルの `"chart_timing": {"normal": {"lead": 4, "jitter": 2}}` で直す。

**結果**：`steps` に 1 操作ずつ、目標（`target`）・実行時刻の推定（`time`）・誤差（`error_frames`）・時計の不確かさ（`error_uncertainty_frames`）・使った方法（`methods`）が出る。

| `result` | 意味 |
|---|---|
| `ok` | 画面の変化まで確かめた |
| `skipped` / `late` | 戦術上の見送り / 期限までにきっかけが来なかった |
| `failed` | 操作が効かなかった、または確かめられなかった |
| `precision_missed` | 精度逸脱。押す前に分かったときは押さない（`performed: false`） |
| `indeterminate` | 判定不能（時計が読めない・粗すぎる）。同じく押す前なら押さない |

下の 3 つは成功として数えず、`on_fail` が無ければそこで止まる。遅れてもやりたい操作は、`on_fail: "next"` にして次に `"if": ["!done(id)"]` の `precision` なしの操作を置く。

- **バーの較正**：1F = 5.194 px、最初の 4.8 px は隠れている（CC 920 の録画 6 本から。MuMu 1600×900）。画面の配置が違う端末は、プロファイルの `chart_clock`（`bar`・`px_per_tick`・`px0`）を直す。較正していない端末では `"frame_exact": false` を足す。通常の速さの戦闘でも、実機（BD-1 の演習）で同じ幅だった
- 配置済みユニットの選択は一瞬の再開が要るので、スキルと撤退は選んでから時計を読み直して押す。連続した配置は一時停止したまま行う
- 途中で倒れたユニットは実機では検知しない（選べずに `failed` になる）

**場面の一致**（`after_match`、`scene_match.py`）。1F ちょうどで操作したいときに使う。敵の歩きやモーションは 1F ごとに変わるので、停止中の画面を 1F ごとのテンプレートと比べれば、時計に頼らず何 F 目かが分かる。

```json
{"id": "in", "after_match": ["dog", 0], "around": 12.2, "op": "deploy", "name": "銀灰", "pos": [5, 1], "facing": "right"}
```

- `around`（戦闘の秒、必須）の少し手前まで普通に進み、操作するユニットか札を選んで、コマ送りしながら 1 歩ごとに絵を比べる。一致したら**その停止のまま**操作するので、止める遅れが入らない
- `["dog", "2F"]` は場面の 2F 後。テンプレートのある範囲だけ書ける。`precision` を省くと「ちょうどその F」、`"1F"` なら 1F 遅れまで許す
- 見つからない・途中で見失った・似た絵と区別できないときは `indeterminate`、目標を過ぎたら `precision_missed`。どちらも操作しない

テンプレートは、チャートに上の操作を書いてから、同じ場面を 2 回の戦闘で記録して作る（理性を使わない演習でよい）。

```powershell
python scripts/timeline.py --profile P.json play chart.json --board board.json --roster roster.json --record-scene tmp/dog1
python scripts/timeline.py --profile P.json play chart.json --board board.json --roster roster.json --record-scene tmp/dog2
python scripts/scene_match.py build --name dog --run tmp/dog1 --check tmp/dog2 --out scenes.json
python scripts/timeline.py --profile P.json play chart.json --board board.json --roster roster.json --scenes scenes.json
```

- 区域は自動で選ぶ（`--box` で指定もできる）。1F ごとの違いがはっきりしない、または 2 回目の記録と合わないときは作らずに止まる
- `build` は 1F ずつ並べた `dog_sheet.png` も書く。0F にしたいコマが違えば、そこに書かれた番号を `--zero` に渡して作り直す
- 場面が 2 つ以上あるときは、できた分を `--scenes` に渡して `--record-scene` を付けると、次のまだ無い場面を記録する
- **使えない場面**：敵が立ち止まっている間、戦闘ごとに動きが変わる敵、初登場の説明の小窓が重なる所。視点は選ぶ相手で変わるので、札どうし・同じユニットどうしでだけ使い回せる
- **チャートに書くのは押す F**。スキルは基本 1F で発動するが、スキルごとに固有モーションの前隙があり、効果が出るのはその後になる（例：凛御シルバーアッシュのキャスリングは、押した F の 6F 後に所持コスト +9。実機で 2 回）
- 実機で確かめたのは BD-1 の演習の配置 14 回・撤退 3 回・スキル 3 回（全部、狙った F。コストバーの時計とも一致）。**味方の攻撃エフェクトや敵が重なる場面、ほかのステージは、まだ確かめていない**
- シミュレータでは絵の代わりに `SimOps(..., matches={"dog": 秒})` で場面の時刻を渡す

**時計**（`battle_clock.py`）。3 つを組み合わせる。

1. **自前カウント**（主）：画面から停止 0・等速 1・2 倍速 2・選択中 0.2 を読み、動いていた実時間を足す。コスト回復の速さに左右されない。停止・再開のたびに少しずつずれる
2. **敵の出現**（補正、`--marks`）：決まった時刻に決まったマスへ出る敵を見つけたら合わせる。どの目印か決められないときは使わない。見えるはずの敵が 2 回続けて出なければ、時計を信用せず判定不能にする
3. **コストバー**（コマ単位の時刻）：回復速度を計算に入れて、戦闘の最初から数え続ける。速度は次の 3 つの掛け算で、最初の 2 つはステージのボードファイルに書く
   - `"recovery"`：ステージ・契約の倍率（−75% なら `0.25`。既定 1）
   - `"unit_recovery"`：配置中だけ速さを変えるユニット（既定は `{"ウルピスフォリア": 1.1}`。Y モジュール Lv3 なら `1.15` に直す）。契約と重なったときに掛け算でよいかは未確認
   - コストがマイナスの間は半分（クロージャ。録画で確認）。画面のコストの符号から自動で切り替える

   書いた速度と動きが合わないと、4 秒以内に 6F ずれた時点でその戦闘ではバーを使わない。速度が分からなければ `"chart_clock": {"use_bar": false}` で最初から切る

どこまで狙えるか（模擬戦。タップの遅れと停止位置を無作為に変えて条件ごとに 110 回）：

| 戦闘 | `1F` | `2F` | `3F` | `6F` |
|---|---|---|---|---|
| 通常の速さ（ウルピスフォリア込み） | ほぼ可 | 可 | 可 | 可 |
| 回復 −75% | 不可 | 約 9 割 | ほぼ可 | 可 |
| 通常の速さ、コストがマイナスになることがある | 不可 | 8〜9 割 | ほぼ可 | 可 |
| 回復 −75%、コストがマイナスになることがある | 不可 | 不可 | 不可 | 約 9 割 |

「不可」は判定不能で止まり、操作しない。バーが使えない間の不確かさは 3F 以上で、停止するたびに増える。`after` は、操作した瞬間からの時間を直接数えるので、戦闘全体の時計のずれは混ざらない。

**敵が出てから数える**（`after_enemy`）：出現を見た瞬間から数えるので、戦闘全体の時計のずれは混ざらない。

```json
{"id": "stone", "after_enemy": ["gate@14.3", "42F"], "precision": "6F", "op": "deploy", "name": "碁石", "pos": [1, 1]}
```

- 名前は目印ファイルの `name`（`learn` は `枠の名前@秒` を付ける。分かりやすい名前に変えてよい）
- 出る瞬間は、何も選ばずに戦闘が動いていること。一時停止中・選択中に出たなどで見逃したら `indeterminate` になり、操作しない。待っている間は操作層が選択を外して等速で進める
- 出る時刻がおよそ決まっている敵だけ。倒す速さで大きく前後する敵はまだ扱えない
- 結果の `target` と `error_frames` は出現からの値になり、`since` に目印の名前が出る
- コストバーが使えない戦闘では、待つ間の停止が少なければ 10F 前後まで。`1F` は判定不能になる
- シミュレータでは `SimOps(..., appear={"gate@14.3": 14.0})` のように、シミュレータの中での出現の秒を渡す

目印は、同じステージの録画 2 本以上（`ak_recorder.py` の mp4 と `.frames.csv`）から作る。全部の録画で同じ時刻に出た敵だけが残るので、「前の敵を倒すと出る敵」は外れる。`--box` は敵が出るマスの枠（1600×900 の画素、何も選んでいない視点）。味方を置かないマスを選ぶ。

```powershell
python scripts/battle_clock.py --profile knowledge/profiles/mumu-cn.json learn --video a/battle.mp4 --video b/battle.mp4 --box gate:785,530,935,660 --out marks.json
```

危機契約 920 点の録画での誤差（3 本で目印を作り、別の 3 本・各 5 分前後・停止 150 回前後で測定。答え合わせはこの契約だけにある赤いゲージ、[clock_check.py](../experiments/2026-12-11_cc-bokusen-shokaku/clock_check.py)）：自前カウントだけで最大 0.21〜0.40 秒、目印ありで最大 0.23〜0.32 秒。バーも使うと最大 0.13〜0.54 秒で、録画どうしの差は中央値 1.3F・95% が 4.6F 以内（−75% でコストが何度もマイナスになる、いちばん不利な戦闘）。**実機の再生ではまだ測っていない**。

シミュレータの出現時刻は実際とずれていて（70 秒の敵が 70.7 秒、241 秒の敵が 243.7 秒）、目印の時刻には使えない。

**シミュレータ**：`chart_sim.SimOps` が同じ行動をイベント列に変える。例は [test_chart_sim.py](../experiments/2026-12-11_cc-bokusen-shokaku/test_chart_sim.py) と [opening.chart.json](../experiments/2026-12-11_cc-bokusen-shokaku/opening.chart.json)。

**旧形式からの移し方**：旧形式もそのまま再生できるので、急いで直さなくてよい。画素からマスは決められないので自動変換は無い。

| 旧 | 新 |
|---|---|
| `"tick": 900` | `"at": 30`（再生開始からのティック ÷ 30 + 開始時の戦闘の秒） |
| `"at": "cost>=20"` | `"when": ["dp>=20"]` |
| `"expect": ["killed>=10"]` | `"if": ["killed>=10"], "else": "stop"` |
| `card`、`tile`、`dir` | `name`、`pos`、`facing`（画素は `--board` へ） |
| `unit`、`skill` / `retreat` の座標 | `name`（ボタンの位置はプロファイルの `buttons`：`skill_btn` / `retreat_btn` / `close_panel`） |
| `timeout_ms`、`click`、`pause_click`、`speed` | 無し（操作層の仕事） |

#### 旧形式（画素座標）

LLM はいつ・誰を・どこに・どの向き・スキルを JSON に書くだけ。実行はスクリプトがコストバー時計で行い、計画からずれた（条件が来ない、`expect` が合わない、札が置けない、戦闘が終わった）ところで止まって状態を返す。

```json
{
  "stage": "DS-2",
  "ref_size": [1600, 900],
  "events": [
    {"tick": 0, "op": "deploy", "name": "Lemuen", "card": 3, "tile": [820, 430], "dir": "right"},
    {"at": "cost>=20", "op": "skill", "name": "Lemuen", "unit": [820, 400], "skill": [1010, 520]},
    {"tick": 900, "op": "retreat", "unit": [820, 400], "retreat": [700, 330], "expect": ["killed>=10"]}
  ]
}
```

```powershell
python scripts/timeline.py check plan.json
python scripts/timeline.py --profile knowledge/profiles/mumu-cn.json play plan.json --dry-run
python scripts/timeline.py --profile knowledge/profiles/mumu-cn.json play plan.json
```

- きっかけは `tick`（再生を始めてからのティック）か `at`（wait-until の条件）のどちらか 1 つ。`expect` はきっかけの後に成り立っているべき条件
- `op`：`deploy`（札 → マスへドラッグ → 向きへスワイプ。一時停止中にできる）、`skill` / `retreat`（再開→ユニットをタップ→一時停止 → ボタン。スキルは再開したときに発動）、`click`、`pause_click`、`speed`
- `card` は待機欄の左からの番号か `{"x": px}`。`tile` は**札を選んだ後の傾いた視点**での座標（[ui-and-controls.md](../knowledge/ui-and-controls.md)）
- 終了コード 0 = 最後まで、2 = ずれて停止（`deviation` に理由）。うまくいったタイムラインは `knowledge/stages/<stage>.timeline.json` に残す
- `--dry-run` はクリックせず、ファイルと札の数だけ確かめる（待ちと `expect` は飛ばす）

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
- **开始行动のタップの再試行**：ゲームがタップを取りこぼすことがある（2026-12-09、編成画面のまま止まった）。ステージ画面・編成画面の开始行动とも、10 秒たっても同じ画面のままなら押し直す（最大 3 回）。別の画面（理智の回復ダイアログなど）になったら押し直さずに止まる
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
- **交代と休養**：通知欄のボタンの位置が安定してから押し、表示の変化を確認してから `shift_done` に記録する。ドローン使用後も未処理のボタンを確認する。交代の二度押しはしない。干员疲劳の表示が残るときは画面を保存して `needs_attention` で報告する（`--skip-shift` 時を除く）
- 専精訓練は扱わない（素材を使うので、別の実験で個別に呼ぶ）。帯に残っていると notes に出る
- 通信中の表示（「正在提交反馈至神经……」）でタップが消えることがある。押した画面がまだ出ているときだけ押し直し、別の画面なら止まる
- 基建の数字の 0 は斜線つき（Ø）で、日本語 OCR は「の」と読むので 0 に直して読む
- 大陸版はときどきタイトル画面へ戻される（再ログイン）。その場合は知らない画面として止まるので、开始唤醒 を押してからやり直す

## 基建の队列（`base_queue.py`, MuMu CN）

基地シフトの計画（各部屋 × 2 班）を、进驻总览の编辑队列にそのまま書き込む。結果は JSON（終了コード 0 = 完了、2 = 要確認、1 = エラー）。

```powershell
# 编辑队列を開いた状態で（どの部屋からでもよい）
python scripts/base_queue.py apply experiments/2026-12-09_base-shift-optimize/notes/plan.json
python scripts/base_queue.py apply plan.json --only trade,office
# 全部屋で队列1 の ⇌ を押す（队列轮换が飛ばした部屋の手当て）
python scripts/base_queue.py activate-q1
# 各部屋の队列の数と、队列1 が進駐中か（部屋切り替えのタップあり。队列の変更なし）
python scripts/base_queue.py check
# ピッカーを開いた状態で名前を選ぶ（--confirm で确认まで）／今の部屋の队列2 だけ
python scripts/base_queue.py pick 德克萨斯 拉普兰德 冻河
python scripts/base_queue.py set-queue 2 古米 贝洛内 慕斯
```

plan.json は `{"shifts": [{部屋id: [名前…]}, {…}], "room_numbers": {部屋id: 房间N}}`。`room_numbers` を省くと 153 の並び（ctrl 1・meet 2・rec1 3・gold 4・rec2–4 5–7・trade 8・pow1–3 9–11・office 12）。

ピッカーでの探し方：清空选择 → 欲しい名前を兵種ごとに分け、职业で兵種を絞る（1 兵種 2〜3 画面）→ カードの名前を 4 通りに読み（積んだ 1 枚・1 枚ずつ・広め・前に「名称：」を描いたもの）、その兵種の中だけで照合 → タップしたら左のパネルの名前で確かめ、違えばもう一度タップして外す → 休息中・工作中は並びの最後なので最後のページも見る。読めなかったカードは、最後のページ、それでも足りなければ全ページで、タップしてパネルの名前で確かめる → 兵種を ALL に戻す。

- 全員が見つかったときだけ 确认 を押す。足りなければピッカーを開いたまま止まり（終了コード 2）、`--save-dir`（既定 `tmp/base_queue/<時刻>/`）にスクショを残す
- 队列は消さない（队列3 がある部屋は `check` で分かる）
- 1 部屋（3 人 × 2 队列）でおよそ 1.5〜2.5 分。読めないカードのタップ確認が多いと延びる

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

流れ：公开招募 → 終わった枠を聘用候选人 → SKIP → 結果をタップで送る → 空いた枠ごとに設定画面を開いてタグを読む → タグと時間を設定・照合 → 确认。

- **タグの読み取り**：`templates/mumu-cn-1600x900/recruit_tags/` のタグ画像と照合（一致 0.96 以上、他は 0.8 以下）。合わないタグは Windows OCR（中国語 `zh-Hans-CN`）で読み、タグの語彙のいちばん近いものに直す（読みの変種のうち 2 つ以上が一致したときだけ）
- **選び方**：9時間で★5確定、★4以上確定の順に優先し、同じならタグの少ない方を選ぶ。日本版は次に指定ロボットを狙う。該当なしなら残り回数の範囲でタグを更新し（最大3回）、最後はタグなしで9時間
- **日本版の★1ロボット**：`daily_recruit.py` の `PU_OPERATORS = [GALLUS2]`（`GALLUS2 = "GALLUS²"`）はリストの先頭から優先。`[]` で無効。対象が候補に入るなら更新せず、★1限定、★1候補が少ない、タグが少ない順で選ぶ。「遠距離」単独も対象。時計全体（`01 : 00 : 00`）をOCRで3倍率読み、2つ以上一致した時刻を見て▲▼を1回ずつ押して03:50に合わせる（2回目の▲が取りこぼされることがある。単独の「01」はOCRが読めない）。倍率で読みが食い違う・03:50にできないときは確定前に停止する。結果の `pickup` は狙った名前で、入手保証はない
- **高级资深干员**（★6 の可能性）が出た枠と、読めないタグがある枠は**何もせずユーザーに残す**（読めないタグが高级资深干员かもしれないので、更新で消さない）
- **日本版**（`--region jp`）：画面の並びとタップの位置は大陸版と同じ。違うのはタグの語彙（前衛タイプ…上級エリート…ロボット）、OCR の言語（`ja-JP`）、画面の文字の切り抜き（`templates/mumu-jp-1600x900/`）。★6 の可能性は**上級エリート**で、出た枠はユーザーに残す。astesiabot は日本版の職業タグを「タイプ」抜きで返す（先鋒タイプ → 先鋒）ので、画面のタグに戻してから選ぶ。タグ画像は 2026-12-08 に見た 13 種と 2026-12-20 の減速（OCR は 4 通り中 1 回しか読めなかった）の 14 種だけで、ほかは OCR で読む。近距離と遠距離は画像の一致が 0.93 まで近いので、1 位と 2 位の差が 0.03 未満なら画像では決めず OCR に回す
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

- `event.json`：名前、`battle_end`（作战结束时间、+08:00）、入口の手順（ホームのバナー → 拠点 → ステージの地図）、周回ステージとドロップ。地図が横に長く周回ステージが初めの画面に無いときは、手順に `"drag": [x0, y0, x1, y1]`（と `settle` 秒）を書くと、ステージの札が見えるまでドラッグする（最大 `drag_max` 回、既定 3）
- `hub.png`：拠点の画面の目印（作战结束时间の文字）。バナーが別のイベントだと一致せず止まる
- `label_<stage>.png`（地図のステージ名の札）・`title_<stage>.png`（選んだときの右上のステージ名）

周回ステージは、後半 3 ステージ（最後が報酬なしのボス戦ならその 1 つ前から 3 つ）。毎回、各ステージの報酬 → 常规掉落の素材のカードの「库存」を読み、一番少ないステージを回す。終了 1 時間前からは使わない。

- 掉落の一覧は「常规掉落」の見出しで見分ける（素材の上の札は「大概率」「概率掉落」などドロップ率で変わるので使わない）。この見出しは素材のカードを開いても隠れないので、カードを閉じたら「库存」が消えるのを待ってから一覧を閉じる
- 登録済み：星星不愿入睡（DS-6〜8、〜2026-12-16）、未许之地·复刻（UR-6〜8、〜2026-12-26。地図は右へ 1 回ドラッグ）

## 安全設計

- クリック実行前に `WindowFromPoint` でクリック先座標が対象ウィンドウに属しているか検証し、別アプリの透明オーバーレイ窓などが上に乗っている場合はクリックを中止する（`--force` 指定時を除く）。
- 権限昇格ハックやメモリ改変・アンチチート回避は一切行わない。通常権限の Win32 標準 API（`SendInput` / `ImageGrab`）のみを使用する。
