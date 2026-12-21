# arknights-agent-lab

アークナイツ（Arknights / 明日方舟）における **AI エージェントの操作知見蓄積・攻略設計・フレーム単位の挙動検証** を研究するための実験ラボリポジトリ。

**[危機契約「澄墨」920 点の攻略記録](experiments/2026-12-11_cc-bokusen-shokaku/README.md)** — 低潜 13 人編成での 507 戦の一覧、900 点・920 点の実行プランと操作時刻表。

## 基本コンセプト

アークナイツのリアルタイム操作における LLM の推論遅延を、ゲーム内仕様の **「キャラ選択スロー＋一時停止連打による擬似フレーム送り」** でターン制化し、さらに **コストバー（1 コスト＝30 ゲームティック）を絶対時計** として扱うことで、操作知見の蓄積・1F 単位のタイミング調整・自律攻略の試行・キャラ仕様の逆引き検証までをエージェントと共に行う。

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
│   ├── profiles/                  # 環境ごとの較正プロファイル（template.json, mumu-cn.json）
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

## クイックスタート

```powershell
pip install -r scripts/requirements.txt
python -m unittest discover -s scripts -p "test_*.py" -v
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
