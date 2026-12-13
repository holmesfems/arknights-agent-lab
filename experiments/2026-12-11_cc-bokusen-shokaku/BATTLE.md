# 墨染めの書閣 870　オフライン戦闘予測

> **Goal 2.5 更新**　[予測監査](GOAL25.md) ｜ [結果形式と検証コマンド](G25_VERIFY.md)。以下はGoal 2時点の設計資料。現行の評価は valid、diagnostic、outcome を併読する。TIMEOUTは未決着。診断に得点を付けない。

[検証結果](BATTLE_RESULTS.md) ｜ [独立検証](BATTLE_REVIEW.md) ｜ [育成値とスキル](OPS.md) ｜ [ステージ](STAGE.md) ｜ [記録の抽出](HISTORY.md) ｜ [研究メモと出典](BATTLE_NOTES.md)

対象は日本版 05-01 の二つの契約構成。**自動比較に採用できるのは同じ前提・終了秒で `valid == true` の試行だけ**。有効とはモデル上で入力した全操作が成立した意味で、クリアの保証はない。実機操作やネットワークを必要としない。Python 3.14 標準ライブラリでこのディレクトリから実行する。

## まず2案を比較する

~~~powershell
python -X utf8 battle.py battle_results/reduced.json battle_results/reduced_right.json --until 175
python -X utf8 battle.py E05 --until 117.8 --at 60.3 93.8 99.7
python -X utf8 battle.py water8 A B C D --diagnostic --until 175
python -X utf8 battle.py water8 --diagnostic --full --out trace.json --viewer replay.html
python -X utf8 battle.py E05 --until 117.8 --hz 30 --repeat 3
python -X utf8 battle_history.py --details
python -X utf8 battle_study.py --out reproduction --html
python -X utf8 -m unittest discover
~~~

`water8 seven23 D02 E05 A04 A B C D` は [JSON入力](battle_plans) の短縮名。比較対象を空白区切りで並べる。既定は165秒、10Hz、seed 0。5/10/15/30/60Hz、0〜3600秒を許す。--at は複数時刻、--full は全ログと内訳、--out は UTF-8 JSON、--viewer は単独案を0.1秒標本の自己完結HTMLにする。--repeat の時間にはファイル出力を含めない。既存ファイルへの出力は上書きする。--edit はトップレベルの JSON を更新する。index を伴う場合は0始まりの events の1件を更新する。以下は PowerShell 7.3 以降の例。

~~~powershell
python -X utf8 battle.py water8 --diagnostic --edit '{"index":45,"facing":"right"}' --edit '{"seed":2}'
~~~

- 通常評価は最初の不正操作か耐久0で止まる。全入力を実行できなかった場合も valid=false、metrics=null、簡易出力に score なし、CLI は終了コード2。status は invalid / ongoing / defeat / clear。途中時刻だけ見たい場合も frames は取得可能。計画をその秒までに切り詰めた評価と、残りの操作がある未完の評価を区別する。clear は固定57体全滅かつ場の敵が空の暫定判定。後半の検証は行っていない。
- --diagnostic は常に valid=false。DPが足りない場合は不足分を負債として進め、SP不足は不足量を残高から検査できる形で発動。他の不成立操作はスキップ。侵入後も時計を進める。数値は diagnosis、API/--full では diagnostic=true の metrics。診断完走ならCLIは0を返す。終了コードだけで順位を付けない。
- `lab.py` は従来の幾何・観測台帳。compare/rank で台帳エラーなら数値を返さない。観測再生での compare は診断扱い。台帳が正しくても生存や攻撃は検証しない。戦闘評価の入口は battle.py。

## Python API と入力

~~~python
from battle import simulate, brief, load
from battle_view import write

p = load("D02")
p["events"] = [a for a in p["events"] if a["t"] <= 117.8]
for reset in (True, False):
    q = dict(p, events=[a for a in p["events"]
                        if reset or a.get("value") != "ResetCenter"])
    r = simulate(q, until=117.8, samples=[70.3, 93.8, 99.7], hz=10)
    print(brief(r))
    print(r["errors"], list(r["frames"][2]["units"]))
~~~

`simulate(plan, until=165, diagnostic=False, samples=(), hz=10)` は毎回初期状態から開始し、入力を変更しない。座標は左上「財」が [0,0]、右と下が正。戦闘秒は選択スローや停止を除く。乱数は試行ローカルでマントラの麻痺非消費に使用。時計は固定刻みと操作・出現・終了秒の和集合。移動と回復、出現、入力順の操作、ステージ効果、罠、着弾、ブロック、味方攻撃予約、敵攻撃の順。samples は時計を分割しない。中間標本は直前状態で as_of が計算時刻。終了標本を自動追加する。

最小例は `{"events":[{"op":"deploy","t":0,"name":"イネス","pos":[3,0],"facing":"down"},{"op":"skill","t":6,"name":"イネス","slot":2}]}`。時刻は非負、昇順、同時刻は配列順。cost は任意の検算値で、安く書いても通らない。観測アンカー、死亡の指定、収入、撃破時刻、任意のSP加算は受け付けない。

|項目|仕様|
|---|---|
|contract|five は初期12・同時5、seven は初期10・同時9・編成7。いずれも耐久1。five の初期DP・割引は控えテキサス・ズィマーを含む実験編成想定。|
|loadout|名前からスキル番号への辞書。控えも含む。省略した配置者は手動発動から推定。発動指示もなければ通常攻撃のみの0。|
|modules / seed / phase|装備差分、整数乱数種、自然DPゲージ初期位相0〜799。自然回復は正負で4秒と8秒。|
|stage / model|[ステージ仮説](battle_stage.json) と [戦闘仮説](battle.json) の部分上書き。違う前提を同じ探索で順位付けしない。|
|deploy|name, pos, facing（up/down/left/right）。スキル番号は loadout 側。|
|skill / retreat|name と、skill の場合は1始まり slot。再配置費は回数で1/1.5/2倍。|
|device|pos, value。Center / ResetCenter / Stone / RemoveStone / Drone / ReleaseCage / Knife / Highland / Fortune / Clone / Copy。水影の2操作には facing も必要。Clone はミュルジス射程内、Copy はマゼラン想定。|
|operators|追加名から基本値への辞書。既存名は置換不可。素材確認後に battle_ops.json へ恒久追加もできる。|

追加ユニットの簡易例は `test_battle.dummy` を参照。必須の hp, atk, defense, block, interval, cd, cost, tile, type に res、右向き grid（◎原点、■射程）、air、targets、hits、splash 半径、delay、taunt 等を設定できる。HPと攻撃力は契約前、費用は契約込みの初回基本額。type は physical / arts / true / heal / none。slot, initial, need, duration, recovery（natural / attack / defense）, skill（発動中に上書きする値）で基本スキルを定義する。任意の素質の解釈は行わない。外部設定を信頼できる入力に限定し、探索では編成・仮説・追加データ・乱数種を固定して操作列を変える。

## 戻り値

- frames に時刻、撃破数 kills、耐久 life、DP、空き枠 slots、再配置残秒、石の数、配置、味方HP・SP・発動状態、敵HP・位置・潜行・ブロック・神経損傷・麻痺、字枠と山を記録。敵キーは文字列、イベント中のIDは整数。ID 0〜56 は固定出現順。57以降は生成順で試行間の同一性がない。
- log は時刻 t と event。spawn / deploy / retreat / forced / skill / end / income / block / hit / burst / cancel / death / kill / leak 等。hit の source と target では数値が敵、名前が味方・環境。stage_events は op と t。印字、文字回収、浮上、追加経路の不成立も追える。
- metrics の defense は初侵入秒、侵入なしなら観測打切り秒。cause と leaks は侵入者、位置、残HP。deaths は味方・召喚物の死亡、alive は終了時の在場者。撤退とは区別する。min_dp と min_slots は操作時の下限。
- operators の effective / overkill / received は有効与ダメージ・超過分・被ダメージ。attacks / casts / skill_damage は攻撃行動数・発動数・発動中に入った有効ダメージ。credit は敵ID別の有効与ダメージ内訳。未発生のキーは0。印字や召喚物は独立名義。固定敵の撃破だけを57の分子に数える。brief はこの情報を判定と初侵入中心に短縮する。

## 適用範囲

|水準|内容|
|---|---|
|実装|JPスナップショット、出現、地形、指定待機、移動、敵味方のHP、攻撃、最低保証、物理・術・確定・元素、範囲・複数・連撃、簡易回復、ブロック、配置順と挑発、撤退・死亡、自然・攻撃・被撃SP、コスト、遅延着弾、印字と魚の競合。|
|近似|攻撃前後の順序、判定半径、再経路探索、攻撃・防御補正の積み方、素質と装備、神経爆発と檻、麻痺超過の跳躍、スズラン回復、山生成、センターの返金範囲、石の自動方向、飛行敵の重複減速、餉事の到達、操戈強化、旺財の複数攻撃。|
|限定・未対応|水影の全分身と完全なコピー、ドローンの被弾と全在庫、石の全優先規則、召喚者不在時の全残留効果、麻痺跳躍の死亡時清算、凛御S3の手札全体と風雪の眼、使用記録外の自動・永続・弾薬スキル、現物の全潜在、入力遅延や札操作、全57体の後半精度。|

装備データに全スキルの射程やSPがあっても、個別効果の検証範囲は記録にあるスキルに限る。未対応の操作条件や実機のUIによる不成立までは valid で検知できない。
