# 再実行と検証手順

> 画像・録画などのファイル名は手元の `tmp/sui-20261226-r01/` を基準に記載。これらのファイルは同梱していません。

[研究記録](README.md) · [初回比較と事後対照](comparison.md) · [実機との誤差と未実装仕様](limitations.md)

PowerShellでリポジトリ直下から実行する。以下は全てファイルを対象にした処理。実機操作、探索の続行、過去の試行の実行は含まない。`--fetch` を明示した場合だけ固定版の公開データを取得する。比較とモデル再生はネットワーク、実機、ローカル録画なしで可能。

## すぐに確かめる

```powershell
$py = '.\.venv\Scripts\python.exe'
$d = 'experiments/2026-12-26_is6-sui'
$t = 'tmp/sui-20261226-r01'
$p = 'tmp/mumu-jp.local.json'
$work = 'tmp/sui-check-' + [guid]::NewGuid().ToString('N')

& $py "$d/seal.py"
& $py scripts/timeline.py check "$d/first/best.chart.json"
& $py scripts/timeline.py check "$d/first/greedy.chart.json"
& $py "$d/replay.py"
& $py "$d/audit.py"
& $py -m unittest discover -s $d -p 'test_*.py'
```

初回案 `827ac6a3762ed9a0`、30ファイル一致、チャート2手と9手。`replay.py` は初回案をディスクから再読し、全8人・技・時刻・順序・5条件の結果・採点・1秒刻みの状態と主要事象の一致を要求する。標準では `cleared`、4319F、漏れ0、味方死亡0、未解決0、予定17体と追加5体。チャートの全操作が完了する756Fと戦闘の終端は別。`timeline.py check` は書式検査のみ。

## 同じ入力から探索を繰り返す

上の変数を引き継ぐ。出力先は毎回新規にする。初回の固定ファイルは上書きしない。

```powershell
& $py "$d/pilot.py"
& $py "$d/study.py" "$work/study"
& $py "$d/replay.py" --study "$work/study" --out "$work/first"
& $py scripts/timeline.py check "$work/first/best.chart.json"
& $py "$d/replay.py" --out "$work/first"
& $py "$d/audit.py" --study "$work/study"
```

- [予備計測](pilot.py)は100案。初回実測3.49秒。[本比較](study.py)はseed 7、23、47、89、131を各128案、5条件、貪欲法単発を含め6405回。初回173.43秒。再実行150.35秒。所要時間は環境依存。
- [初回の固定情報](first/manifest.json)は2026-12-26 02:42:33 UTCに初期一時停止中、最初の配置前に保存した。入力・比較・再生・診断用の初回予測・共通コードのSHA-256を収録し、テキストの改行はLFに統一。別枠にローカルの17ファイル。事後調整と報告はこの固定範囲の外に置いた。
- [再現検査](audit.py)は所要時間を除外して集計、最良案、親子関係を照合する。全11本の手順別JSONLと `settings.json`、`input.json`、`coverage.json` はハッシュまで比較する。全1281件が一致した。再実行は追加の成功回数に数えない。元の所要時間を含む旧出力の完全照合だけは、下記の `seal.py --study` を使う。
- [チャート変換](replay.py)の生成先には `best.chart.json`、`greedy.chart.json`、`winner.json`、`replay.json`、`prediction.json`、`divergence.json`、`jitter.json`、`guarded.json`、`sensitivity.json` ができる。初回を固定する処理はここでは呼ばない。

### 観測後の仮説と対照だけを再計算

```powershell
& $py "$d/diagnose.py" --out "$work/diagnosis.json"
& $py "$d/ablation.py" --out "$work/ablation.json"
& $py "$d/reflection.py"
& $py "$d/impacts.py"
& $py "$d/controls.py" "$work/study" "$work/controls" --compare "$d/after/controls.json"
```

上の探索で `$work` が作成済みの状態で使う。`diagnose.py` と `ablation.py` は引数なしでも要点を表示する。入力は保存済みの [検出時刻](after/measurement.json) と [観測値](after/landmarks.json)。`controls.py` は失敗箇所を伏せる対照を追加し、全方式から重複を除いた1837案を事後仮説で再採点する。出力は初回の採用判定に入らない。対照も別の出力先で繰り返し、実行秒を除いた集計・各ログのハッシュが一致した。

## データ出典の検証

[日本版の公開データ](https://github.com/ArknightsAssets/ArknightsGamedata/tree/40b8daff438a09f3b560b807a8b1c69f16545fda/jp/gamedata)をリビジョン `40b8daff438a09f3b560b807a8b1c69f16545fda` に固定した。ゲーム内ビルド番号との厳密な一致は未確認。[sources.json](sources.json)に対象10ファイルのパスとGit blob ID、通常・緊急の対、DLC1との比較、銭効果を保存した。

| 入力 | 抽出する項目 |
|---|---|
| `excel/roguelike_topic_table.json` | テーマ・通常・緊急・難度・分隊・秘宝・銭 |
| `levels/obt/roguelike/ro5/` の1-1と1-3、各DLC1 | 地形、進入・防衛点、分岐と抽選、出現間隔、待ち、乱数配置可能な装置、上書き |
| `levels/enemydata/enemy_database.json`、`excel/enemy_handbook_table.json` | 敵ごとのレベル、能力、識別番号 |
| `excel/character_table.json`、`range_table.json`、`skill_table.json` | 攻撃間隔・射程・素質・技・配置物 |
| [観測入力](observed.json) | 画面で確認した編成、実効能力、初期DP、耐久、銭、選択した抽選仮説 |
| [抽出器](extract.py) → [固定入力](case.json) | 8人、14本の異なる予定経路、全3ウェーブ、抽選後の17体、装置。チャート座標の行は上から下 |

```powershell
# このPCの保存済み生データから確認
& $py "$d/extract.py" "$t/raw"

# 生データのない環境でのみ、同版の公開JSONを取り直して確認
& $py "$d/extract.py" "$work/raw" --fetch
```

`--fetch` は足りないJSONのみ取得する。保存済みの正規化データと版情報が異なれば検査が失敗する。画像や端末設定を送る機能はない。

## このPCだけでできる証跡の照合

画面、フレーム、端末設定、座標、操作ログ、大きなデータはGit対象外の `tmp/` に分離した。以下は保存済みのファイルだけを使う。`$p` は日本版の画面判定用設定の読み取り専用。プロファイルを書き換えたり起動中の端末を読んだりしない。

```powershell
& $py "$d/seal.py" --study "$t/comparison01"
& $py "$d/audit.py" --study "$t/repeat01" --local $t --profile $p
& $py "$d/measure.py" "$t/b01" "$work/measure" --profile $p
& $py "$d/reflection.py" --recordings "$t/b01" --timeline "$work/measure/timeline.csv" --calibration "$t/hits/reflect.local.json"
$page = 'review-' + [guid]::NewGuid().ToString('N') + '.html'
& $py "$d/review.py" "$t/b01" "$work/measure/timeline.csv" --out "$t/b01/$page"
```

[反撃の計算](reflection.py)は引数なしでも保存した11件を再集計できる。`--recordings` を使う場合は5本の原録画のハッシュ確認、ゲージの再抽出、保存済みの値との照合まで行う。時刻と色の検出は計算、数値や演出の意味と勝利画面の文字は画像を直接確認した。

| 保存場所 | 含むもの |
|---|---|
| [実行フォルダー](../../tmp/sui-20261226-r01/) | `000.png` 以降の観測、`steps.jsonl`、`board.json`、`roster/`、`raw/`。`observe.py`、`enter.py`、`control.py` は当時の実機入力を含むため追試では起動しない |
| 初回の比較（`comparison01/`） / 再現（`repeat01/`） | 11本の提案ログ、候補の射程評価、入力、seed、計測と最良手順。初回集計と再現検査の対象 |
| 事後対照（`controls02/`） | 失敗箇所なしの5本のログと全方式の事後再採点。`controls-repeat/` で再現検査 |
| 戦闘の原記録（`b01/`） | `00-start` と `070`～`085` の各 `battle.mp4`、`battle.frames.csv`、`battle.meta.json`、`index.jsonl`。`073` と `078` が配置成立 |
| 測定時系列（`measurement01/timeline.csv`） | 録画番号、区間内実時間、推定ゲーム内F、DP時計、経過時計、敵数表示、配置枠など。ゲージの切り出し位置は `hits/reflect.local.json` |
| 比較ページ（`b01/timeline.html`） | 動画、進捗の実測と予測3通り、1コマ送り、戦闘のしおり20件と反撃候補11件。隣の `run.mp4` を参照する |
| 区間ごとの再生（`b01/recording-review.html`） | 共通の録画比較機能で生成。[しおり](after/bookmarks.json)の区間名・映像番号に対応 |
| 勝利（`086.png`） / 引き継ぎ地点（`087.png`） | 画面そのもの。画像のハッシュ、札、操作、停止画面、録画検査は [after/audit.json](after/audit.json) |

このPCに再生用ファイルは生成済み。別の保存先で原録画から作る場合に限り、`scripts/recording_review.py` に戦闘フォルダーと `--notes "$d/after/bookmarks.json"` を渡して区間ごとの再生用コピーを作る。次に `review.py` の上記コマンドに `--assemble` を追加するとH.264コピーを再エンコードせず無音で連結する。出力の `run.mp4` がすでにある場合はこのオプションを付けない。動画やHTMLの公開・外部共有は行っていない。

## 初期テストと実装の境界

作業開始時のGit HEADは `f7124e710d52c3fc39d0ddf0e474a3f6eca24333`。既存の変更なし。実験本体はこのディレクトリに分離した。Windowsのローカル仮想環境はCPython 3.14.8。録画照合にはPillow 13.0.0、NumPy 2.5.5、opencv-python 5.1.0.95、再生用の変換にはimageio-ffmpeg 0.8.2を使った。

```powershell
& $py scripts/doctor.py
& $py scripts/timeline.py check scripts/testdata/sample.chart.json
& $py experiments/2026-12-11_cc-bokusen-shokaku/test_chart_sim.py
& $py -m unittest discover -s scripts -p 'test_*.py'
```

| 検証 | 実行結果 |
|---|---|
| 初回のオフライン3項目 | doctor実行、サンプル5手妥当、既存の分岐2件成功。端末入力なし |
| 共通テスト | 260件成功、54.32秒 |
| [敵だけ](test_flow.py) | 7件成功。通常の抽選、実際の地形、出現、待機、柵、追加出現、敗北、未出現ありの打ち切りを確認 |
| [戦闘](test_combat.py) | 7件成功。DP、配置の不成立、物理・術、ブロック解除、回復、自動技・手動技、撤退、再配置、終端 |
| [探索と実測](test_research.py) | 15件成功。種・予算、候補、チャート往復、ガード、補正の分離、実測位置と時刻、しおりの範囲など |
| [事後対照](test_controls.py)・[反撃の検出と爆風の比較](test_reflection.py) | 4件ずつ成功。実験分は計37件成功 |
| 保存録画と画面 | 17区間、5603コマ。初期8枚の最小スコア0.919、最小候補差0.461。位置・方向・選択札と成立フレームが一致 |
| 再生画面 | ローカルのChromeで幅1340と412を確認。2種のしおり、グラフからの移動、比較の切り替え、コマ送り、動画再生を確認 |

敵だけを流すと、柵と彫像を有効にした無配置ではID8の経路25が32秒に防衛点[7,0]へ到達。112秒で12点を失い敗北。追加出現4、未処理9。別途、全経路を最後まで確認するテストだけは耐久100、柵・彫像なしで17漏れ・154秒・残83。この仮条件は研究の勝利数に含めない。

- [chart.py](../../scripts/chart.py) が形式、観測・条件、次の手を担当。[chart_ops.py](../../scripts/chart_ops.py) は待機と実行・記録を担当。[chart_sim.py](../../scripts/chart_sim.py) の `SimOps` はチャートの手をモデル側のイベントに変換し、各手の前後をサンプルで渡すアダプター。今回の戦闘規則は [field.py](field.py) と [combat.py](combat.py) に置いた。
- [旧実験のbattle.py](../2026-12-11_cc-bokusen-shokaku/battle.py) は澄墨用の契約、盤面、指定経路、敵、装置、石や檻などを直接扱う。手札・抽選・防衛柵・彫像・銭をこの入力に合わせて置換する汎用モデルではなく、処理の境界だけを参考にした。IS5のマップ、座標、敵、攻略手順の使用なし。
- 共通の [時計](../../scripts/battle_clock.py)、[画面検出](../../scripts/state_detect.py)、[手札](../../scripts/squad_roster.py)、[座標変換](../../scripts/chart_board.py)、[確認用描画](../../scripts/board_preview.py)、[実機用の判定](../../scripts/chart_device.py)、[録画](../../scripts/battle_recording.py)を利用。この戦闘の無配置画面と配置選択時の画面から通常・傾斜の2種の投影を合わせた。札の参照はこのランの画面から作り、編成画面と各札のパネルで照合した。
- 初回の一時停止中だけ、明示した日本版プロファイルと校正で `timeline.py plan` および `play --dry-run` を確認。後者は実機を読む。手札の不一致、認識エラーは空。実行時は戦闘の再開・停止、札、マス、向きの各段階で直前画像と照合し、各段階の後を観測した。録画照合のためにこの実機確認を繰り返す必要はない。
