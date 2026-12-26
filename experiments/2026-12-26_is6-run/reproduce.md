# 第2段階を手元で検証する

> 画像・録画などのファイル名は手元の `tmp/sui-20261226-r01/` を基準に記載。これらのファイルは同梱していません。

[完走記録](README.md)　·　[比較表と未実装仕様](comparison.md)　·　[全戦の入力と結果](run.json)　·　[実機判断](decisions.jsonl)

以下はリポジトリ直下から実行する PowerShell 例。ゲームへの入力や画面取得は行わない。確認環境は Windows、Python 3.14.8、Pillow 13.0.0、NumPy 2.5.5、OpenCV 5.1.0。初回の環境作成は [導入ガイド](../../docs/getting-started.md) を参照。

## 入力と出典

- 日本版の公開データ [ArknightsAssets/ArknightsGamedata の固定版](https://github.com/ArknightsAssets/ArknightsGamedata/tree/40b8daff438a09f3b560b807a8b1c69f16545fda/jp/gamedata) を使用。[sources.json](sources.json) に取得元、リビジョン、相対パスと46ファイルのSHA-256がある。対象は日本版のテーマ、マップ、敵・味方・スキル・射程・定数のデータ。ファイル本体は `tmp/sui-20261226-r01/raw/`。攻略手順、攻略動画、別の成功例を探索入力にしていない。
- [stages.py](stages.py) でテーマ `rogue_5` の `stages` と各 `levelId / levelReplaceIds` を対応付ける。種別は通常とボスで `NORMAL`、緊急で `FOUR_STAR`。ボスは `isBoss` で判別。難度の等級とは独立。最終戦は `ro5_b_4` の差し替え地形 `alt=1` を採用。エンドは同テーマの `endings` とゲームの履歴表示を照合した。
- [第1段階の初期入力](../2026-12-26_is6-sui/case.json) に [追加隊員](additions.json) と各入力の `patch / squad / life / shield / scenarios` などを重ねる。招集・昇進・秘宝の前後は判断記録にある。各戦の入力とチャートは [run.json](run.json) の `battles[].input / plan` から開ける。秘宝、印、特殊効果の有無は各計算時点での推定を含む。実測の確定項目と仮定は [比較表](comparison.md) を参照。
- 実機は日本版 MuMu インスタンス0、ディスプレイ0、横1600×900。ユーザーのローカルプロファイルで照合。機器情報、画素座標、画像、動画、作業用ログは Git 対象外の `tmp/` に分離。映像とスクリーンショットは各停止点で得た当該ランのもの。[evidence.json](evidence.json) は重要証跡91ファイルの指紋。公開データから実機証跡の再取得はできない。
- ゲーム内は30F/秒。第2段階の戦闘モデルは5Hzで、1刻みはゲーム内6F相当。操作時刻は停止・倍速・コスト・出現等からの概算。0.1秒刻みの記載があっても1F精度は保証しない。実測35手の同時刻は証跡順を維持。録画のフレーム番号は0始まりで、各区間にある時刻表と合わせて読む。

## 基本確認

```powershell
$py = ".\.venv\Scripts\python.exe"
$d = "experiments/2026-12-26_is6-sui"
$s = "experiments/2026-12-26_is6-run"
$t = "tmp/sui-20261226-r01"
& $py -X utf8 scripts/doctor.py
& $py -X utf8 scripts/timeline.py check scripts/testdata/sample.chart.json
& $py -X utf8 experiments/2026-12-11_cc-bokusen-shokaku/test_chart_sim.py
& $py -X utf8 "$d/seal.py"
& $py -X utf8 -m unittest discover -s $d -p "test_*.py"
```

別の環境で公開データが未取得の場合だけ、次の1行で不足分を取得できる。既存ファイルは置換せず、ハッシュが違えば停止する。

```powershell
& $py -X utf8 "$s/audit_run.py" --fetch
```

次の確認はオフライン。出力先のない照合コマンドは保存済みの値と比較する。

```powershell
& $py -X utf8 "$s/test_run.py" -q
& $py -X utf8 "$s/audit_run.py" --charts
& $py -X utf8 "$s/trace_chart.py"
& $py -X utf8 "$s/postflight.py"
& $py -X utf8 "$s/priority.py"
& $py -X utf8 "$s/intercept.py"
& $py -X utf8 scripts/timeline.py check "$s/b09check/initial.chart.json"
& $py -X utf8 scripts/timeline.py check "$s/b09actual.chart.json"
```

[trace_chart.py](trace_chart.py) が [観測した操作とDP](trace.json) から実測チャートを復元する。[postflight.py](postflight.py) は初動の3配置、常駐と再配置、38/53以降の観測操作の順に再評価する。[priority.py](priority.py) は召喚物の標的選択を対にした追加検査。後から分かった効果を含む追試は初回案から切り離した。未知の抽選、隠れた敵、時刻ずれを残したまま実戦全体を同一再現できたとは判定しない。

## 探索を再実行する

既存の研究出力を守るため、再計算には毎回新しい出力先を作る。9件の探索と検査をまとめる例。最初の2行で作る変数は以下の個別実行にも使える。

```powershell
$stamp = [guid]::NewGuid().ToString("N")
$work = "$t/recheck-$stamp"
& $py -X utf8 "$s/audit_run.py" --repeat "$work/full" --jobs 3
& $py -X utf8 "$s/audit_run.py" --compare "$work/full"
```

| 入力 | 入口 | 内容 | seed |
|---|---|---|---|
| [b09](b09.json)、[b09a](b09a.json) | [fortify.py](fortify.py) | 初期名簿120案、アスカロン加入後384案 | 262609、962609 |
| [b09check](b09check.json) | [challenge.py](challenge.py) | 保存済み上位候補を含む18案×16条件。候補リストの再生成も別途照合 | 条件固定 |
| [b09late](b09late.json) | [late.py](late.py) | 序盤の修正後に216案 | 989954 |
| [b08reuse](b08reuse.json)、[b08cap](b08cap.json) | [redeploy.py](redeploy.py) | 常駐と再配置156案ずつ。DP上限の前提を変えて比較 | ともに2680 |
| [b09rot](b09rot.json)、[b09third](b09third.json) | [redeploy.py](redeploy.py) | 初回配置後60案、2回目の後86案。常駐の比較対象は各1案 | 909977、911009 |
| [b09finish](b09finish.json) | [finish.py](finish.py) | 空白区間から143案を評価。設定上限176 | 91017 |

個別に候補を変えて試す場合も `--out` を指定する。下の例は経路候補、撤退比較、実測手順の復元。入力を変える場合は作業用ディレクトリにコピーし、編集したファイルを第1引数に渡す。

```powershell
& $py -X utf8 "$s/plan.py" "$s/n17.json" --out "$work/route"
& $py -X utf8 "$s/redeploy.py" "$s/b09rot.json" --out "$work/texas"
& $py -X utf8 "$s/trace_chart.py" --out "$work/observed.chart.json"
```

[再配置探索](redeploy.py) の `steps` は共通の開始手順、`common` は両案に共通の後続操作。`retreatTimes / deploymentTimes / perTime` を変えると、同じ盤面で撤退・再配置時刻と候補数を変えられる。マスと向きは経路と標的から生成する。`comparison.json` は採用案、`scan.csv` は不成立を含む候補一覧。[reuse.py](reuse.py) は再配置時間、段階的なDP消費、返還、各配置での最初の撃破を管理する。開始時に未配置、既に死亡、再配置時間不足、DP不足、配置不能などを有効な手に数えない。

## モデルを読む順

1. [routes.py](routes.py) と [第1段階の地形処理](../2026-12-26_is6-sui/field.py) で合法マス、移動、待機、ワープ、抽選、ウェーブを作る。[plan.py](plan.py) で複数条件の候補を比較する。
2. [predict.py](predict.py) で配置、ブロック、攻撃、回復、SP、撤退、突破、終端を進める。[variants.py](variants.py)、[climate.py](climate.py)、[carts.py](carts.py)、[support.py](support.py)、[ritual.py](ritual.py) が特殊な敵、凍結、カート、味方のスキル、易と梁を補う。
3. 計算を止めた時点で未出現・生存・操作不成立を確認する。解決前の時間切れ、敗北、撤退不能を勝利に含めない。[比較記録](comparison.md) には戦闘中の再同期やモデルの不一致を含めた。

## このPCにある実機記録の検査

```powershell
& $py -X utf8 "$s/audit_run.py" --local
& $py -X utf8 "$s/postflight.py" --video
& $py -X utf8 "$s/intercept.py" --video
& $py -X utf8 "$s/review_run.py"
```

ローカル閲覧ページ（`review.html`） は [review_run.py](review_run.py) と [テンプレート](review.template.html) から生成した。個別の録画と閲覧用の再符号化は [review_media.py](review_media.py) に分離した。元ファイルと閲覧用映像が残っている環境を想定。通常の照合で動画の再生成は不要。

## 実行結果

- 初期診断、サンプル5手、既存の分岐2件、第1段階37件、第2段階20件が通過。第1段階の固定30ファイルと [最終戦出撃前に固定した8ファイル](b09check/seal.json) を照合した。
- 46件の公開入力、98件の判断、9戦の対応、終了時の精算を確認。第2段階のチャート68本、計1043手が `timeline.py check` を通過。書式の合格はゲームの勝敗判定から独立している。
- 9件の再計算で54ファイルが一致。別に2ファイルで易の突破後の残HP表示だけが変わった。[b09の静的案](b09/static/report.json) の2枝は129281と138992、[b09aの静的案](b09a/static/report.json) の1枝は129281。元の結果では退場後の `boss.remaining` が0になっていた。修正版は同じ結果内の `leaks` に残る突破時HPを返す。[検査コード](audit_run.py) はこの差以外の変更を拒否する。各枝の損失30を含む敗北、順位、採用手順は不変。
- 重要証跡91ファイルを検証。作戦終了とエンドの静止画を元の録画の19番目・207番目のフレーム（0始まり）と照合し、戦闘終了時の敵数と耐久も確認した。過去の別ランとは未照合。
- [最後の出現群](intercept.py) の `--video` は [位置の読み取り根拠](approach.json) に記録した3区間の録画・時刻表・読み取り値を検査し、6点の推定ゲーム秒を復元する。マス位置はAIの目視推定。1体ずつの自動識別は行っていない。
