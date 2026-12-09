# tools（実験で使った使い捨てのスクリプト）

スクラッチで書いたものをそのまま残した。`scripts/` に入れる前の下書き。
ピッカー・队列の書き込み・⇌ は `scripts/base_queue.py` に正式に入れた（こちらは記録として残す）。

- `ak.py` — タップ・ドラッグ・撮影（`shot OUT [scale] | tap X Y | drag X1 Y1 X2 Y2 [ms] | seq "a; b"`）。`tmp/promo/actions.log` に時刻を残す（動画の秒合わせに使う）
- `ocr_boxes.ps1` / `ocrb.py` — Windows.Media.Ocr の単語の箱つき OCR
- `scan_roster.py` → `extract_cards.py` → `read_cards.py` / `elite.py` / `lvl2.py` — 編成画面から手持ちを読む
- `picker.py` — 队列のピッカーで名前を探して選ぶ（`pick_filtered` が兵種フィルタ版）
- `room_apply.py` / `run_all.py` — 编辑队列で部屋ごとに队列1・2 を入れる（plan.json を読む）
- `apply_q1.py` — 全部屋で队列1 の ⇌ を押す（队列轮换が飛ばした部屋の手当て）
- `badge_scan.py` — ピッカーの部屋バッジから今の配置を読む

`picker.py` は同じフォルダの `gd/character_table.json`（ArknightsGameData zh_CN、32MB）を読む。コミットしていないので、使うときは置き直す。
座標・手順は `knowledge/ui-and-controls.md` の 5b を正とする。
