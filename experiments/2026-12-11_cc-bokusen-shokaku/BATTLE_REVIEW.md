# 独立検証の手順

日本版「墨染めの書閣」870。作業ディレクトリはこのファイルのある場所。Python 3.14、PowerShell。オフラインで完結する。新規の出力先 reproduction を用意できる場所で実行する。既存の同名出力は上書きされる。実機操作、録画、アプリ起動、入力ファイルの再抽出は不要。

~~~powershell
python -X utf8 -m unittest discover
python -X utf8 battle.py E05 --until 117.8 --at 99.7 117.8
python -X utf8 battle.py water8
$LASTEXITCODE
python -X utf8 battle.py battle_results/reduced.json battle_results/reduced_right.json --until 175
python -X utf8 battle_history.py E05 A04 --details
python -X utf8 battle_study.py --out reproduction --html
python -X utf8 battle.py water8 --diagnostic --full --at 155.05 155.557 155.899 --out reproduction/trace.json
~~~

1. テスト110件。E05は全入力成立、99.7秒イネス不在、117.8秒15撃破。water8単体は終了コード2、113.75秒のDP不足、スコアなし。クロージャの装備で支出下限は−5まで下がる。負の残高だけでは違反を判定できない。
2. reduced 2本は全操作成立後に敗北。防衛秒は173.6と167.0。入力を複製し、先頭の配置を範囲外に変えた場合は除外されること。スキルを配置直後へ移す場合は時刻順も維持してSP判定を確認する。診断で値が得られても valid は偽。[テスト例](test_battle.py)参照。
3. 留保2本で誤差を確認。再計算の集計は n=346、mae=[0.4191,1.6532,0.104]、exact=[222,98,319]。順に撃破、DP、残枠。実行時間は環境依存。次のコードを同じ場所でPythonから実行すると、保存した全9ファイルを比較できる。

~~~python
from pathlib import Path
import json
from statistics import mean
files = sorted(Path("battle_results").glob("*.*"))
assert len(files) == 9
for f in files:
    copy = Path("reproduction") / f.name
    assert f.read_bytes() == copy.read_bytes(), f.name
records = json.loads(Path("reproduction/validation.json").read_text(encoding="utf8"))
rows = [row for record in records.values() for row in record["timeline"]]
assert len(rows) == 346
print([round(mean(abs(a[i]-b[i]) for _,a,b in rows),4) for i in range(3)])
~~~

別環境で差が出たら改行、Python版、最初に異なる時刻とイベントを記録する。保存物との一致は再現性の検査。精度は [観測ファイル](battle_plans/observed.json) と [録画の照合方法](HISTORY.md) で別に評価する。

## 反証を優先する確認項目

- [エンジン](battle.py) と stage / ops のモジュールに記録名別の戦闘処理、観測値の取り込み、ID別の撃破指定がないか確認。実測の読み込みは照合側。入力時刻と編成を固定して、[API例](BATTLE.md) で指揮センター2手を除き、99.7秒の残枠とイネスの在否を比較する。死亡後の操作が不成立ならその先の評価を分ける。
- trace.json の water8 で frames、log、stage_events を突合。ID30、34、19と追加魚を別々に追う。155.899秒の上出口と予測初侵入の時差を確認。生成IDは別の試行で同一個体を保証しない。HP、ブロック、潜行状態を併記する。
- ablation.json と sensitivity.json で碁石・檻・時間刻みへの依存を確認。手元の資料に合う条件だけを選ばない。E05のトラゴーディアとA04終盤は外れ例として残す。今後この2本で調整する場合、新たな未使用記録を先に指定する。
- 追加レビューでは、計算条件の固定、入力差分、最初の矛盾、観測根拠、代替説明を記載する。実機勝率やクリア可能性の評価は対象外。
