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

## 安全設計

- クリック実行前に `WindowFromPoint` でクリック先座標が対象ウィンドウに属しているか検証し、別アプリの透明オーバーレイ窓などが上に乗っている場合はクリックを中止する（`--force` 指定時を除く）。
- 権限昇格ハックやメモリ改変・アンチチート回避は一切行わない。通常権限の Win32 標準 API（`SendInput` / `ImageGrab`）のみを使用する。
