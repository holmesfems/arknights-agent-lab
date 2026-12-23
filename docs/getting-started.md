# AI と攻略を始める

まず同梱の画像とチャートで動作確認し、次に自分の参考動画から冒頭 3 手を作ります。ゲームへの接続は [3. 実機の準備](#3-実機の準備) 以降です。録画を分析するだけなら 2 までで完了です。

## 1. クローン後の動作確認

Windows の PowerShell、Git、64 bit 版 Python を使います。動作確認環境は Python 3.14 です。[README のセットアップ](../README.md#初めて使う方へ) で依存パッケージを入れてから、すべてリポジトリ直下で実行してください。新しい PowerShell を開いたら次の変数を設定し直します。

```powershell
$py = ".\.venv\Scripts\python.exe"
$profilePath = "tmp/mumu-jp.local.json"
$cc = "experiments/2026-12-11_cc-bokusen-shokaku"
& $py scripts/doctor.py
& $py scripts/timeline.py check scripts/testdata/sample.chart.json
& $py "$cc/test_chart_sim.py"
```

| 確認 | 成功の目安 |
| --- | --- |
| 初回診断 | サンプル 5 ステップ、同梱画像で DP 30、撃破 0/65 |
| チャート検証 | `"ok": true` と `"format": "chart/1"` |
| 戦闘モデル | 2 テストが `OK`。澄墨の[序盤例](../experiments/2026-12-11_cc-bokusen-shokaku/opening.chart.json)で、DP 条件によるウァンの配置と見送りを比較 |

これはこのステージ用のモデルでの確認です。任意のステージの敵、能力、乱数を自動的に再現できるわけではありません。

### AI に最初に渡す依頼文

フォルダを開いてファイルを読める AI に次を渡します。未定の項目は空欄でも構いません。

```text
AGENTS.md と docs/getting-started.md を読み、実機に接続せずに進めてください。
目標は［ステージ・契約・編成人数］。参考動画は［ファイルのパス］。
手持ちと参考編成の違いは［潜在・スキル・モジュール・サポート］。
まず初回診断とオフラインのテストを実行してください。
参考動画の冒頭3手を表にし、各操作の目的と確認が必要な点を教えてください。
tmp/my.chart.json に chart/1 形式で書き、検証結果を見せてください。
```

## 2. 参考動画から操作を抜き出す

自分で用意した動画を `tmp/reference.mp4` に置きます。別の場所でもパスを明示すれば使えます。画像や動画をほかの人に渡す必要はありません。

```powershell
New-Item -ItemType Directory -Force tmp | Out-Null
# 動画を置いてから。--at は 0 始まりの録画フレーム番号
& $py scripts/doctor.py --video tmp/reference.mp4
& $py scripts/fk_video.py frame tmp/reference.mp4 --at 0 --out tmp/ref-0.png
```

初めは同じ敵が映る短い区間を選びます。停止や倍速、選択スロー、動画編集の有無を確認し、動画の秒数とゲーム内時刻は別の列に記録します。参考動画で操作が映らない場合は補完した箇所に「推定」と書いてください。

| 録画位置 | ゲーム内の条件 | 行動 | プレイヤーに確認すること |
| --- | --- | --- | --- |
| 手札をつかむ直前 | DP が規定値以上 | 指定マスに配置 | 向き、コスト差、何を誘導する配置か |
| 発動直前 | 準備完了と敵の位置 | スキル発動 | 即発動か、特定の敵が入るまで待つか |
| 撤退直前 | 最後の攻撃が出た後 | 撤退 | 次の配置のための DP と枠が足りるか |

[サンプル](../scripts/testdata/sample.chart.json)では、`when` は条件成立まで待ち、`if` はその時点で条件が外れると見送ります。実際の名前・向き・マスは自分の攻略に合わせます。[書式と条件分岐](../scripts/README.md#タイムラインの再生timelinepy)を参照してください。

```powershell
& $py scripts/timeline.py check tmp/my.chart.json
```

`check` は書式の確認です。敵の動きや目的に合っているかは、プレイヤーが録画と照合します。自分の試行録画があれば [戦闘比較室](compare-runs.md) で同じ配置・敵の出現を同期点にできます。比較したい出来事そのものを同期点にすると、その時間差が見えなくなります。

```powershell
& $py scripts/compare_runs.py "tmp/attempt.mp4" "tmp/reference.mp4"
```

## 3. 実機の準備

ここからは Windows の MuMu、日本版、ゲーム画面 **1600×900** を想定します。各ゲームの利用規約やアカウントへの影響を確認し、まず自分で操作して画面を保存してください。設定、動画、画像、実行ログは Git 対象外の `tmp/` に置きます。AI への共有範囲や、画像に写り込む識別番号にも注意してください。

### 接続前に設定する

```powershell
& $py scripts/doctor.py --init-jp
$profilePath = "tmp/mumu-jp.local.json"
```

[設定例](../knowledge/profiles/mumu-jp.json)のコピーができます。再実行しても既存の設定は変更しません。次の項目をテキストエディタで合わせて UTF-8（BOM なし）で保存します。

| 設定 | 確認する内容 |
| --- | --- |
| `mumu_root` | MuMu のインストール先。JSON では `"C:/Program Files/Netease/MuMu"` のように書ける |
| `mumu_index` / `mumu_display_id` | 対象のインスタンス・画面番号。複数起動時は特に注意 |
| `mumu_flip_y` / `mumu_channel_order` | 上下が逆なら反転設定、赤青が逆なら RGBA / BGRA を確認 |
| `chart_clock.frame_exact` | 初期値は false。1F 精度は端末・契約ごとに検証する |

```powershell
& $py scripts/doctor.py --profile $profilePath
```

この段階は DLL と認識素材の存在確認までです。接続成功や画面の一致は別に確認します。

### 入力せずに画面を確認する

次の `--capture` はそれぞれ MuMu に接続して 1 枚保存します。**1 行ずつ、手動で該当する画面を開いてから実行**します。既存の PNG は上書きしません。別途用意した同じ解像度の PNG も使えます。

```powershell
# 1. 出撃直前の編成画面
& $py scripts/doctor.py --profile $profilePath --capture tmp/squad.png
# 2. 戦闘を一時停止し、誰も選択していない画面
& $py scripts/doctor.py --profile $profilePath --capture tmp/normal.png
# 3. 配置する札を選択して、盤面が傾いた画面
& $py scripts/doctor.py --profile $profilePath --capture tmp/tilted.png
```

画像の向きと対象を目視し、通常画面の一時停止・DP・撃破数が認識結果と合うことを確認します。編成画面や選択中は戦闘中の数字を読めない場合があります。

### 手札を照合する

日本版では中国語 OCR を使わず、出撃直前の画面を見て `tmp/names.json` を作ります。**上段左から 0〜5、右のサポートが 6、下段左から 7〜12**。選択した全員分の名前を記入し、空き枠だけを省略します。後ろの番号は詰めません。一例です。

```json
{"0":"マゼラン","1":"イネス","6":"マントラ","7":"バグパイプ"}
```

```powershell
& $py scripts/squad_roster.py read --image tmp/squad.png --names tmp/names.json --out tmp/roster
& $py scripts/squad_roster.py cards --image tmp/normal.png --roster tmp/roster/roster.json
```

`art_*.png` と名前・実際の手札順を見比べます。名前を入力しても戦闘中の画像照合が成功するとは限りません。`sure: false`、未検出、候補が複数の場合は先に原因を調べてください。召喚物や装置など編成にない札は、この方法では自動登録されません。

### 配置マスを照合する

まず[登録済みのマップ](../knowledge/stages/boards/README.md)を確認します。`stage` が一致する場合は、次のコマンドで実機に接続せず座標を確認できます。チャートにステージ名がない場合は `--stage 緊急授業` のように指定します。

```powershell
& $py scripts/timeline.py plan experiments/2026-12-22_is5-sarkaz-d10/lesson.chart.json
```

登録済みなら以下のコピーと記入を省き、`board_preview.py` と `play` でも `--board tmp/board.json` を省略できます。ゲーム上のマップ名と座標の基準は自分で照合してください。

[盤面のひな形](../knowledge/stages/board.template.json)をコピーして編集します。初期値のマスは例です。左上を `[0,0]` とし、`[列,行]` で同じ高さの離れた 4 マス以上を四隅に近い位置から選びます。各視点の `px` に、対応する足元の画素 `[x,y]` を `tiles` と同じ順番で記入します。高台の補正例は `"exact": {"4,3":[750,378]}`。契約による自然回復倍率も `recovery` に設定します。

```powershell
if (!(Test-Path tmp/board.json)) { Copy-Item knowledge/stages/board.template.json tmp/board.json }
# tmp/board.json の normal と tilted を両方記入してから実行
& $py scripts/board_preview.py --board tmp/board.json --chart tmp/my.chart.json --normal tmp/normal.png --tilted tmp/tilted.png --out tmp/preview
```

`tmp/preview/normal.png` と `tilted.png` の十字が、選択・配置したいマスに乗っているか確認します。修正後は出力先を変えて再検証します。

## 4. 最初の実機試行

自分で札の選択を解除し、戦闘開始時点で一時停止してから以下を実行します。**実機の画面を読みますが、タップやドラッグは行いません。**

```powershell
& $py scripts/timeline.py --profile $profilePath play tmp/my.chart.json --board tmp/board.json --roster tmp/roster/roster.json --dry-run
```

- `problems` が空であることに加えて、`hand`、`not_in_hand`、`tiles` を照合します。後から登場する札や実際のスキル発動は検証できていません。敵の出現を使うチャートには別途 `--marks` が必要です。
- **ここから実際にゲームを操作します。** 使うチャートを冒頭の数手だけに絞り、自分で画面を見ながら 1 回だけ試す場合に限り、上のコマンドの `--dry-run` を外します。ずれたら入力を中止し、最初に違いが生じた時刻と直前の状態を記録してください。
- 失敗したときは、配置位置・向き、コスト差、スキルや撤退の順に確認します。契約を下げて検証する場合、敵の速度や DP 回復が変わった試行は別条件として扱います。改善案を 1 つずつ試し、終盤で人に渡すポイントも決めておきます。

## 過去の 870 / 920 を参考にする場合

| ファイル | 用途 |
| --- | --- |
| [マゼラン 870 の実機ログ](../experiments/2026-12-11_cc-bokusen-shokaku/r7/wideb/LIVE.md) / [A126](../experiments/2026-12-11_cc-bokusen-shokaku/r7/wideb/live126.json) | 攻略途中の検証記録。実機クリア未達 |
| [920 の記録と勝利プラン](../experiments/2026-12-11_cc-bokusen-shokaku/README.md) | 低潜編成の試行と条件分岐。最後の交代は手動 |
| [920 用の手札画像の準備](../experiments/2026-12-11_cc-bokusen-shokaku/HAND_TEMPLATES.md) | 実験専用の名前と照合画像。新形式の roster とは別 |

これらの実行プランは当時の座標や手札順を含む専用形式です。`timeline.py` の入力にはできません。実験用の `play.py` や `film.py` はゲームに入力し得ます。参考動画や再入場・結果判定の画像も同梱していないため、そのまま連続実行することは想定していません。

## 困ったとき

| 症状 | 確認箇所 |
| --- | --- |
| Python が見つからない、ストアが開く | 64 bit 版 Python のパスを確認。`py -3 -m venv .venv` でも作成可能 |
| モジュールが見つからない | `& $py -m pip install -r scripts/requirements.txt` で診断と同じ環境に入れる |
| DLL がない / 接続失敗 | インストール先、MuMu の起動状態、インスタンス番号を確認 |
| 手札が読めない / 位置がずれる | 画面枠のない PNG、解像度、空き枠、絵柄、通常・選択中の区別を確認 |
| 1F 指定で判定不能 | 入力遅延、ゲーム内時計、回復倍率を再検証。表示の分解能を超えた精度は保証できない |
