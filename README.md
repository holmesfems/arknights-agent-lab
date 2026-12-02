# arknights-agent-lab

アークナイツ（Arknights）における **AI エージェントの操作知見蓄積・攻略設計・フレーム単位の挙動検証** を研究するためのリポジトリ。

## 基本コンセプト

アークナイツのリアルタイム操作における LLM の推論遅延を、ゲーム内仕様の **「キャラ選択スロー＋一時停止連打による擬似フレーム送り」** でターン制化することで突破し、操作知見の蓄積・攻略の調整・新規攻略の試行・キャラ仕様の逆引き検証までをエージェントと共に行う。

## 4つの研究テーマ

| # | テーマ | 概要 |
|---|---|---|
| **1** | **自動指揮の終盤タイミング調整** | 既存の自動指揮を流しつつ、終盤のスキル発動・停止タイミングだけをスロー＋ポーズ送りで 1F 単位に調整する（[`arknights-fk`](../arknights-fk) の発展） |
| **2** | **デイリー定型作業の補助** | 既存の自動指揮・基地・購買部などの定型作業を、軽量手順＋例外時のみ AI 判断のハイブリッドで回す |
| **3** | **ゼロからの自律攻略ベンチマーク** | 人の介入なしで 0 からステージ攻略を試行し、長期記憶・空間認識・反省ループ（Reflexion）のベンチマークとして活用する |
| **4** | **新キャラの自律実験・仕様逆引き** | AI がスキル・素質テキストから検証仮説を立て、自律的にステージを選んで実験し、録画・フレーム送りから細かい仕様を逆引きレポート化する |

詳細は [docs/vision-and-themes.md](docs/vision-and-themes.md) を参照。

## 引き継いだ先行知見

隣接リポジトリ [`arknights-fk`](../arknights-fk) にて、Google Play Games 版クライアントに対する Computer Use 操作・コストバー時計（1コスト = 30ティック）・CF-8 での 1FK 達成までが実証済み。
要点は [docs/prior-knowledge.md](docs/prior-knowledge.md) にまとめている。

## ディレクトリ構成

```text
arknights-agent-lab/
├── README.md
├── docs/
│   ├── vision-and-themes.md       # 4つのテーマと設計方針
│   └── prior-knowledge.md         # arknights-fk から引き継いだ実証済み知見
├── knowledge/                     # 操作知見・ギミック定石・キャラ仕様・環境プロファイル
│   ├── README.md
│   ├── ui-and-controls.md         # クライアント比較・ポーズ/スロー仕様・安全チェック
│   ├── profiles/template.json     # 解像度・コストバー・UIボタン較正プロファイル雛形
│   ├── mechanics/timing-and-clock.md
│   ├── operators/_template.md
│   └── stages/                    # ステージ知見（_template.md, cf-8.md）
├── experiments/                   # 実験ログ・検証レポート・反省履歴
│   ├── README.md
│   ├── _template/report.md
│   └── 2026-12-01_cf8-horn-1fk/report.md
└── scripts/                       # ウィンドウ制御・コストバー計測・原子ステップ・動画解析
    ├── README.md
    ├── requirements.txt
    ├── ak_window.py               # ウィンドウ検出・オーバーレイ検証・キャプチャ・SendInput
    ├── cost_bar.py                # コストバー計測・自動較正（--sample / --calib）
    ├── step_ctrl.py               # 疑似ターン制原子ステップ（step / pause-action / click-observe）
    ├── fk_video.py                # OBS録画のコストバー時計解析・コンタクトシート生成
    └── test_core.py               # オフライン単体テスト
```

## 運用上の安全ルール（厳守）

- **純正源石は使用しない**（理性剤・演習券のみ可）
- 明示的な指示がない限り、手動介入した周回の結果画面で **「自動指揮を更新しますか？」は ✕** を選ぶ
- 外部ツールによる自動操作を伴う検証は、ゲーム利用規約およびアカウント保護に十分配慮する
