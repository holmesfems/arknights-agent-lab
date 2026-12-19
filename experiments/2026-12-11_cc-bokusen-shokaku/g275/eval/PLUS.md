# 開封後の追加評価 C+

新資料に基づく追加モデル [inscription.py](../inscription.py) を全群の開封後に試した。新予約8本も既知。事前固定したCの数値は変更しない。採点は [同じ手順](design.md)。
各群の比較では通常の全操作成立と、有差ペアの診断正解を併記。通常共通点はCとC+がどちらも通常で予測できた点。

|群|モデル|成立|計算秒|診断点|撃破|DP|枠|ペア|通常共通点|撃破|DP|枠|
|---|---|---|---|---|---|---|---|---|---|---|---|---|
|development|C|1/5|0.264|346|0.185|0.991|0.986|2/6|258|0.085|0.992|0.996|
|development|C+|1/5|0.223|346|0.159|0.991|0.986|3/6|258|0.081|0.992|0.996|
|validation|C|8/11|0.252|499|0.084|1.048|0.988|17/27|460|0.059|1.063|0.987|
|validation|C+|8/11|0.264|499|0.082|1.048|0.988|17/27|460|0.061|1.063|0.987|
|holdout|C|1/4|0.266|231|0.087|1.208|0.996|—|187|0.043|1.299|1.000|
|holdout|C+|1/4|0.275|231|0.087|1.208|0.996|—|187|0.043|1.299|1.000|
|secondary|C|8/10|0.243|360|0.161|0.533|0.992|—|333|0.126|0.553|0.994|
|secondary|C+|8/10|0.267|360|0.161|0.533|0.992|—|333|0.126|0.553|0.994|
|ice|C|1/8|0.282|510|0.265|0.763|0.996|0/1|441|0.186|0.748|1.000|
|ice|C+|1/8|0.277|510|0.265|0.763|0.996|0/1|441|0.186|0.748|1.000|

## 開発映像の診断比較

|予測|時刻対応|撃破時刻秒|各先頭8体MAE秒|在否|侵入種|侵入MAE秒|改訂秒|D02|water8|
|---|---|---|---|---|---|---|---|---|---|
|C|84/84|1.656|0.458|5/7|2/2|4.195|3.835|{'t': 167.9, 'id': 30, 'name': '浪裏玄跳', 'hp': 67365.0, 'pos': [4, -1]}|{'t': 149.8, 'id': 19, 'name': '浪裏玄跳', 'hp': 54721.7, 'pos': [4, -1]}|
|C+|84/84|1.753|0.458|5/7|2/2|4.195|3.835|{'t': 167.9, 'id': 30, 'name': '浪裏玄跳', 'hp': 67365.0, 'pos': [4, -1]}|{'t': 149.8, 'id': 19, 'name': '浪裏玄跳', 'hp': 54529.4, 'pos': [4, -1]}|

## 操作成立が変わった試行

なし。

## C+の不成立

|群|試行|結果|初エラーまたは侵入|
|---|---|---|---|
|development|water8|INVALID|[{'t': 122.33, 'reason': 'no free clone', 'action': {'t': 122.33, 'op': 'device', 'pos': [5, 2], 'value': 'Copy', 'cost': 0, 'facing': 'left'}}]|
|development|seven23|INVALID|[{'t': 138.36, 'reason': 'insufficient DP', 'action': {'t': 138.36, 'op': 'device', 'pos': [3, 0], 'value': 'Stone', 'cost': 2}}]|
|development|D02|INVALID|[{'t': 119.66, 'reason': 'missing 彷徨の檻@6,3', 'action': {'t': 119.66, 'op': 'device', 'pos': [6, 3], 'value': 'ReleaseCage', 'cost': 0}}]|
|development|A04|INVALID|[{'t': 94.34, 'reason': 'insufficient SP', 'action': {'t': 94.34, 'op': 'skill', 'name': 'マントラ', 'slot': 3}}]|
|validation|A01|INVALID|[{'t': 94.46, 'reason': 'insufficient SP', 'action': {'t': 94.46, 'op': 'skill', 'name': 'マントラ', 'slot': 3}}]|
|validation|A03|INVALID|[{'t': 94.46, 'reason': 'insufficient SP', 'action': {'t': 94.46, 'op': 'skill', 'name': 'マントラ', 'slot': 3}}]|
|validation|A05|INVALID|[{'t': 94.38, 'reason': 'insufficient SP', 'action': {'t': 94.38, 'op': 'skill', 'name': 'マントラ', 'slot': 3}}]|
|holdout|C01|INVALID|[{'t': 94.34, 'reason': 'insufficient SP', 'action': {'t': 94.34, 'op': 'skill', 'name': 'マントラ', 'slot': 3}}]|
|holdout|F01|INVALID|[{'t': 94.41, 'reason': 'insufficient SP', 'action': {'t': 94.41, 'op': 'skill', 'name': 'マントラ', 'slot': 3}}]|
|holdout|G01|INVALID|[{'t': 141.32, 'reason': 'insufficient DP', 'action': {'t': 141.32, 'op': 'device', 'pos': [3, 1], 'value': 'Drone', 'cost': 3}}]|
|secondary|silver_356bca2091140c35_1797076123216345600|INVALID|[{'t': 120.55, 'reason': 'no free clone', 'action': {'t': 120.55, 'op': 'device', 'pos': [5, 2], 'value': 'Copy', 'cost': 0, 'facing': 'left'}}]|
|secondary|back_a523289628840fa4_1797068537895262700|INVALID|[{'t': 119.66, 'reason': 'missing 彷徨の檻@5,3', 'action': {'t': 119.66, 'op': 'device', 'pos': [5, 3], 'value': 'ReleaseCage', 'cost': 0}}]|
|ice|ice_5a3001fef0601f3d_1797071334214453300|INVALID|[{'t': 119.55, 'reason': 'missing 彷徨の檻@6,3', 'action': {'t': 119.55, 'op': 'device', 'pos': [6, 3], 'value': 'ReleaseCage', 'cost': 0}}]|
|ice|ice_6aabd9f967819758_1797067261166928800|INVALID|[{'t': 119.66, 'reason': 'missing 彷徨の檻@6,3', 'action': {'t': 119.66, 'op': 'device', 'pos': [6, 3], 'value': 'ReleaseCage', 'cost': 0}}]|
|ice|ice_800116b13eac1d1b_1797070667441343300|INVALID|[{'t': 120.53, 'reason': 'no free clone', 'action': {'t': 120.53, 'op': 'device', 'pos': [5, 2], 'value': 'Copy', 'cost': 0, 'facing': 'left'}}]|
|ice|ice_9cde063ea2726906_1797069722810259900|DEFEAT|{'t': 147.3, 'id': 19, 'name': '浪裏玄跳', 'hp': 60926.4, 'pos': [4, -1]}|
|ice|ice_bb9fbe54a9f96ae0_1797070359599964100|INVALID|[{'t': 120.54, 'reason': 'no free clone', 'action': {'t': 120.54, 'op': 'device', 'pos': [5, 2], 'value': 'Copy', 'cost': 0, 'facing': 'left'}}]|
|ice|ice_e6bf1de6841b8584_1797067620098712400|INVALID|[{'t': 119.66, 'reason': 'missing 彷徨の檻@6,3', 'action': {'t': 119.66, 'op': 'device', 'pos': [6, 3], 'value': 'ReleaseCage', 'cost': 0}}]|
|ice|ice_f8c0b3f2e79ea9c6_1797069262217322500|INVALID|[{'t': 116.12, 'reason': 'no free clone', 'action': {'t': 116.12, 'op': 'device', 'pos': [5, 2], 'value': 'Copy', 'cost': 0, 'facing': 'left'}}]|

再実行は実験ディレクトリで python -B -X utf8 g275/eval/plus.py。plus_各群.json が予測、生の比較を plus_matched.json に保存。commonのAはC、CはC+（左・右）を表す。
