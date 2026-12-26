# マップごとの座標変換

チャートに書くのは「いつ、誰を、どこに、どの向きで」。同じマップなら編成が変わっても、配置や選択の画素はこのフォルダのファイルを使い回せます。

## 緊急授業で試す

リポジトリ直下から実行します。次の2行は端末に接続しません。

```powershell
$chart = "experiments/2026-12-22_is5-sarkaz-d10/lesson.chart.json"
python scripts/timeline.py plan $chart
```

[このチャート](../../../experiments/2026-12-22_is5-sarkaz-d10/lesson.chart.json)はウィシャデルを左向きに配置し、準備ができたらスキルを使います。`stage` が「緊急授業」なので [is5-lesson.board.json](is5-lesson.board.json) が選ばれます。

| 操作 | チャート | 使う視点 | 1600×900 での位置 |
| --- | --- | --- | --- |
| 配置 | `deploy`、`pos: [9,4]`、`facing: "left"` | 札を選んだ `tilted` | (1184, 450) にドラッグして左へ |
| スキル | `skill`、同じ名前 | 通常の `normal` | (1116, 476) で本人を選択 |

`plan` は全分岐で使うマスを重複なく表示します。実行時は元のチャートを `play` に渡します。札の位置は手札から読み、`pos` を省いたスキル・撤退は、その名前で配置に成功した位置を使います。強制移動や退場は自動追跡しません。移動後は盤面を見直してください。

ステージ名さえ省いて手順だけにする場合は、次のように書いて `plan`・`play`・`board_preview.py` に `--stage 緊急授業` を付けます。

```json
{
  "format": "chart/1",
  "steps": [
    {"id": "in", "op": "deploy", "name": "ウィシャデル", "pos": [9, 4], "facing": "left", "when": ["dp>=23"]},
    {"id": "s3", "op": "skill", "name": "ウィシャデル", "when": ["ready(ウィシャデル)"]}
  ]
}
```

## マップを追加する

1. このフォルダに `*.board.json` を1枚作り、`stage` にチャートと同じ名前、`note` に座標の基準を書きます。ファイル名は自由です。`[列, 行]` は右・下が正です。
2. 同じマスの足元を、通常時と札選択時にそれぞれ測ります。`ref_size` は測った画像の幅と高さです。次の例は1マスだけ登録した状態です。

```json
{
  "stage": "マップ名",
  "note": "防衛点を [11,3] とする",
  "ref_size": [1600, 900],
  "views": {
    "normal": {"exact": {"9,4": [1116, 476]}},
    "tilted": {"exact": {"9,4": [1184, 450]}}
  }
}
```

3. `plan` で変換し、次のコマンドで保存画像上の十字を確認します。出力先は毎回新しい場所を選びます。

```powershell
python scripts/board_preview.py --chart $chart --normal tmp/normal.png --tilted tmp/tilted.png --out tmp/preview
```

- `exact` のみなら未登録のマスで止まります。同じ高さの4マス以上を測れたら、[ひな形](../board.template.json)の `tiles` と `px` で他のマスも射影できます。高台の補正など `exact` があるマスはそちらを優先します。
- `stage` は完全一致で検索します。未登録や重複、名前の矛盾があれば停止します。手元の別設定には `--board tmp/board.json` を使えます。従来のステージ名なしのファイルも明示指定できます。
- **ゲーム画面からのステージ判別は行いません。** 画面と編成を照合してから[実機の確認手順](../../../docs/getting-started.md#4-最初の実機試行)へ進んでください。`play --dry-run` は端末を読みます。登録済みなら `--board` を省略できます。

## サルカズの炉辺奇談

[12月22日](../../../experiments/2026-12-22_is5-sarkaz-d10/report.md)・[23日](../../../experiments/2026-12-23_is5-sarkaz-d10/report.md)・[24日](../../../experiments/2026-12-24_is5-sarkaz-d10/report.md)・[25日](../../../experiments/2026-12-25_is5-sarkaz-d10/report.md)の日本版の記録から、操作ログと保存画面で位置を確認しました。各マップの局所座標を引き継いでいます。実際にタップしていない位置には画面で読んだマス中心も含みます。

| マップ | 登録マス数 | チャート名（末尾の `.chart.json` を省略） |
| --- | ---: | --- |
| [緊急授業](is5-lesson.board.json) | 9 | lesson、castling、castling-first、lesson-exusiai、lesson-crane |
| [存亡の戦い](is5-survival.board.json) | 4 | survival、survival-medic、survival-no-medic、survival-logos、survival-perfumer |
| [武勲を語らず](is5-merit.board.json) | 7 | merit、merit-fang、merit-three、merit-promoted、merit-lappland、merit-return |
| [安全点検](is5-inspection.board.json) | 4 | inspection、inspection-emergency |
| [氷河期](is5-ice.board.json) | 3 | ice |
| [見守りの河水](is5-river.board.json) | 8 | river、river-shu、river-lappland |
| [巫術とアーツの同盟](is5-alliance.board.json) | 2 | alliance |
| [神出鬼没](is5-apparition.board.json) | 7 | apparition |

`lesson-crane` と `merit-return` は途中の状況を目視してから使う部分チャートです。初手には使いません。「安全点検」の緊急作戦には敗退例も含みます。「見守りの河水」の簡易補給所は編成外の札です。座標を確認できても、手札の認識、スキル設定、DP 条件、勝敗は別に検証が必要です。
