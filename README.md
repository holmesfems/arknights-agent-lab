# arknights-agent-lab

アークナイツ（Arknights / 明日方舟）における **AI エージェントの操作知見蓄積・攻略設計・フレーム単位の挙動検証** を研究するための実験ラボリポジトリ。

**[危機契約「澄墨」920 点の攻略記録](experiments/2026-12-11_cc-bokusen-shokaku/README.md)** — 低潜 13 人編成での 507 戦の一覧、900 点・920 点の実行プランと操作時刻表。

## 初めて使う方へ

**[目的別の機能索引](docs/tools.md)** から、録画解析・戦闘比較・手札認識・実機操作・日課・過去の実験を探せます。Codex では [`$arknights-lab`](.agents/skills/arknights-lab/SKILL.md) で「手元の録画 2 本から配置がずれた最初の場面を探して」のように依頼できます。

**[AI と攻略を始める手順](docs/getting-started.md)** に、初回診断、参考動画の書き起こし、日本版 MuMu の設定、編成・マス位置の照合、最初の 1 戦までをまとめました。動画、ゲーム本体、AI クライアントは各自で用意します。最初の動作確認はこのリポジトリの素材だけでできます。

Windows の PowerShell で、Git と 64 bit 版 Python 3.10 以降を用意して実行します。すでにクローンした方はリポジトリ直下で 3 行目から始めてください。

```powershell
git clone https://github.com/holmesfems/arknights-agent-lab.git
cd arknights-agent-lab
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r scripts/requirements.txt
.\.venv\Scripts\python.exe scripts/doctor.py
```

「サンプル 5 ステップ」「一時停止中 / DP 30 / 撃破 0/65」が出れば、端末に接続せずに動作確認できています。次はこのフォルダを開いた AI に次の文を渡してください。

> AGENTS.md と docs/getting-started.md を読んで、まず同梱チャートの検証とオフラインシミュレーションを実行してください。次に私の参考動画、目標、編成の違いを確認して、冒頭 3 手のチャートを作ってください。実機にはまだ接続しないでください。

| やりたいこと | 最初に開くもの |
| --- | --- |
| 新しい攻略を書く | [チャートの見本](scripts/testdata/sample.chart.json) と [書式・条件分岐](scripts/README.md#タイムラインの再生timelinepy) |
| 2 本の動画を手動で同期して比べる | [戦闘比較室](docs/compare-runs.md) |
| 当時のチャートを調べる | [マゼラン軸 870 の実機記録](experiments/2026-12-11_cc-bokusen-shokaku/r7/wideb/LIVE.md) と [920 の攻略記録](experiments/2026-12-11_cc-bokusen-shokaku/README.md) |

統合戦略の検証例では、[サルカズ難易度10で影への着弾と残弾を比べる方法](experiments/2026-12-25_is5-sarkaz-d10/report.md) と、[歳の界園志異で「鎮撫之儀」に到達した全9戦の予測と実測](experiments/2026-12-26_is6-run/comparison.md) を読めます。録画とスクリーンショットは同梱していません。

## 基本コンセプト

参考動画から操作の意図を読み取り、チャートを作り、録画やシミュレーションと照合しながら改善します。実機ではキャラ選択中のスローと一時停止を使ってタイミングを調整します。コストバーからの時刻推定には契約や味方による回復速度の変化を考慮します。1F の指定は目標であり、実機での成立精度は別途検証が必要です。

## 4つの研究テーマ

| # | テーマ | 概要 |
|---|---|---|
| **1** | **自動指揮の終盤タイミング調整** | 既存の自動指揮を流しつつ、終盤のスキル発動・停止タイミングだけをスロー＋ポーズ送りで 1F 単位に調整する（[`arknights-fk`](https://github.com/holmesfems/arknights-fk) の発展） |
| **2** | **デイリー定型作業の補助** | 既存の自動指揮・公開求人・基地・購買部などの定型作業を、軽量バッチ手順＋例外時のみ AI 判断のハイブリッドで回す |
| **3** | **ゼロからの自律攻略ベンチマーク** | 人の介入なしで 0 からステージ攻略を試行し、長期記憶・空間認識・反省ループ（Reflexion）のベンチマークとして活用する |
| **4** | **新キャラの自律実験・仕様逆引き** | AI がスキル・素質テキストから検証仮説を立て、自律的にステージを選んで実験し、録画・フレーム送りから細かい仕様を逆引きレポート化する |

詳細は [docs/vision-and-themes.md](docs/vision-and-themes.md) を参照。

## 引き継いだ先行知見

先行リポジトリ [`holmesfems/arknights-fk`](https://github.com/holmesfems/arknights-fk) にて、Google Play Games 版クライアントに対する Computer Use 操作・コストバー時計（1 コスト = 30 ティック）・CF-8 での 1FK 達成までが実証済み。
要点は [docs/prior-knowledge.md](docs/prior-knowledge.md) にまとめている。

## ディレクトリ構成

```text
arknights-agent-lab/
├── README.md
├── LICENSE
├── docs/
│   ├── vision-and-themes.md       # 4つのテーマと設計方針
│   └── prior-knowledge.md         # arknights-fk から引き継いだ実証済み知見
├── knowledge/                     # 操作知見・ギミック定石・キャラ仕様・環境プロファイル
│   ├── README.md
│   ├── ui-and-controls.md         # クライアント比較（MuMu nemu_ipc / GPG / 公式PC版）・操作仕様
│   ├── profiles/                  # 環境ごとの較正プロファイル（template.json, mumu-jp.json, mumu-cn.json）
│   ├── mechanics/timing-and-clock.md
│   ├── operators/_template.md
│   └── stages/                    # ステージ知見（_template.md, cf-8.md）
├── experiments/                   # 実験ログ・検証レポート・反省履歴
│   ├── README.md
│   ├── _template/report.md
│   └── 2026-12-01_cf8-horn-1fk/report.md
└── scripts/                       # 画面取得・操作・自前60fps録画・コストバー計測・動画解析
    ├── README.md
    ├── requirements.txt
    ├── ak_window.py               # Win32 バックエンド（ウィンドウ検出・オーバーレイ検証・SendInput）
    ├── ak_mumu.py                 # MuMu nemu_ipc バックエンド（共有メモリ高速キャプチャ・タップ・ドラッグ）
    ├── ak_backend.py              # Win32 / MuMu バックエンドの統一インターフェース
    ├── ak_recorder.py             # OBS 不要の自前 60fps バックグラウンド録画
    ├── cost_bar.py                # コストバー計測・自動較正（--sample / --calib）
    ├── step_ctrl.py               # 疑似ターン制の原子ステップ＆バッチ実行（step / pause-action / batch 等）
    ├── daily_farm.py              # デイリー周回の代行（代理指挥+ の回数を理性から決めて出撃、理性ガード付き）
    ├── daily_base.py              # 基建のデイリーメンテ（待办事项の受け取り・ドローン・線索・退出）
    ├── daily_recruit.py           # 公開求人のデイリー（聘用・タグを読んで確定の組み合わせ・9 時間で募集）
    ├── daily_shop.py              # 信用交易所のデイリー（信用の受け取り・左上から買って足りなくなったら止まる）
    ├── daily_all.py               # デイリーを全部まとめて（剿灭 → 周回 → 基建 → 求人 → 信用交易所 → 任務）
    ├── annihilation.py            # 剿灭作战（当期委托・全权委托のみ）
    ├── event_farm.py              # 登録イベントの周回ステージ選び（ドロップ在庫が最少のステージ）
    ├── daily_missions.py          # 任務の報酬の受け取り（日常・周常の收集全部）
    ├── win_ocr.ps1                # Windows 標準 OCR のバッチ読み取り（daily_*.py が使用、-Lang で言語指定）
    ├── templates/                 # 画面判定用の UI 切り抜き（mumu-cn-1600x900/）
    ├── recruit_api.py             # 公開求人タグ照会ヘルパー（astesiabot.com/recruitment/）
    ├── fk_video.py                # 録画のコストバー時計解析・1F コンタクトシート生成
    ├── test_core.py               # オフライン単体テスト
    ├── test_daily_farm.py         # daily_farm.py のオフラインテスト（疑似ゲームで流れと理性ガードを検証）
    ├── test_daily_base.py         # daily_base.py のオフラインテスト（疑似基建で流れと知らない画面での停止を検証）
    ├── test_daily_recruit.py      # daily_recruit.py のオフラインテスト（タグの選び方・更新・★6 の枠を残す）
    ├── test_daily_all.py          # daily_all.py / event_farm.py のオフラインテスト
    ├── test_annihilation.py       # annihilation.py のオフラインテスト
    ├── test_daily_missions.py     # daily_missions.py のオフラインテスト
    └── test_daily_shop.py         # daily_shop.py のオフラインテスト（売り切れ・信用不足で止まる・信用以外の値段で止まる）
```

## オフラインテスト

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s scripts -p "test_*.py" -v
.\.venv\Scripts\python.exe experiments/2026-12-11_cc-bokusen-shokaku/test_chart_sim.py
```

各スクリプトの較正手順・使い方は [scripts/README.md](scripts/README.md) を参照。

## 研究スタンスと運用上の安全ルール（厳守）

- 本リポジトリは **AI エージェントの操作・検証手法の研究および教育目的** で構築しています。
- **画面観測と標準的な入力インターフェースのみを使用** し、ゲームクライアントのメモリ改変・通信改ざん・権限昇格ハック・アンチチート回避は一切行いません。
- **純正源石は使用しない**（理性剤・演習券のみ可）。
- 明示的な指示がない限り、手動介入した周回の結果画面で **「自動指揮を更新しますか？」は ✕** を選ぶ。
- 外部ツールによる操作検証は、各ゲームの利用規約およびアカウント保護に十分配慮し、自己責任のもとで行ってください。

## License

[MIT](LICENSE)
