"""Join analyst decisions to immutable evidence by question ID."""
from pathlib import Path
import re
h=Path(__file__).resolve().parent
raw=(h.parent/'HUMAN_RULINGS.md').read_text(encoding='utf8')
decisions="""R50-01 B 仮 高 Aは檻を抑止者から除外、非発動の機序は未確定。27597で180/300秒と左下を対照
R50-02 B 修 高 一括捕捉は既存、位置と印字資格は別。r50の299.1秒captureと押印スナップショット
D02-01 A 修 高 旧6体・矩形寄せが不一致。test_cageで7体以上、距離境界、後着、更新、外部無効と解放
R50-03 A 修 高 当初DをT2で更新。小編成の追加魚必須を解除。test_fish_finish、57体目と途中侵入を分離
T2-01 B 保 低 黒い演出の映像分類は対象外。f9738より前のHP消失・飛沫を照合
T2-02 A 修 高 visibleのみでは直接hitを防げず。test_hiddenで着弾、麻痺、損傷と書刀
T2-03 A 仮 高 枠外浮上と連結抑止は一致。逆走除外は不一致。PとQ、印字中のtest_print_lock
T2-04 A 試 高 5秒と40秒は一致。test_print_lock及び旧vacancy_and_locks
T2-05 A 修 高 1命中2層を1層に。test_stonesとtest_speed、飛行補正有無は別途探索
D02-02 B 済 高 露出後の機体のみ被弾。test_coin_exposure_and_consumptionで5200と機体除去
D02-03 B 試 中 発射時消費は一致。旧retreat_does_not_redirect_a_coinとtest_coinsで弾の行先と中断
W8-01 A 試 高 一射1枚は一致。test_coinsで中断→二対象2回と残弾
R50-04 A 修 高 旧不死処理を変更。r50/test_run50.py、4754と5296、本人退場と保護を照合
D02-04 B 修 高 旧2回制は不一致。test_contract_wallと旧arrival_and_paralysisで接触と攻撃区別
W8-02 A 修 高 HP4000・防御200・5枠へ。契約半減は仮説。test_contract_wall、旧wall_hits比較
Silver-01 A 修 高 固定+60と自己回復欠落を修正。test_ashとeval/silver.pyで33.1秒死亡も確認
Silver-02 A 仮 高 2体分は一致。付与時値がPRTSと整合、基礎値仮説と旧追加9本を比較
Silver-03 D 検 高 終了時刻は操作起算。f558〜559と31.1秒のarmor、遅延の固定は見送り
D02-05 B 検 中 生存魚を追えるが出入口の同定不足。164.03秒の候補はeval/C_detail.json
D02-06 B 検 高 別個体という制約。164秒旺財近傍と上段のsurface履歴を区別し侵入と照合
D02-07 B 検 高 Aは133〜135.9秒を魚が占有。probeとビューアで右檻消失から遡る
D02-08 D 検 高 2体は暫定。中央の可視魚数と左右blockを121秒で照合
D02-09 B 検 高 A両方未捕捉。evalの121秒左右檻候補数を比較
D02-10 B 修 高 原入力は左。D02_right.jsonのみ右へ。ARとA、probeのotherSide/noRelease比較
D02-11 D 検 中 Aは麻痺1体。119.5秒の挟潮3体のparalysisとcancelを集計
D02-12 B 検 高 Aは右4体で魚なし。119.5秒のcaughtと占有数を別々に比較
D02-13 D 仮 中 120.2秒の発光を単独IDに対応させず、右檻周囲のburst候補集合
D02-14 B 検 中 損傷と回復状態は別。119.51秒付近のnerve・burst・位置を輪の濃淡と比較
D02-15 B 検 中 121秒の挟潮という種別のみ。120.2秒と分け前後のburst集合を比較
D02-16 B 検 中 123.31秒の抜山を種別で比較。印字や挟潮の発光を除く
D02-17 B 検 高 中央2体は再現不足。135.9秒のblockと位置を候補集合で比較
D02-18 B 試 高 2被撃機構は一致。test_cageで別個体各1発。140秒の全経過は未再現
D02-19 B 検 高 (4,3)の文字化は可能。141.992秒のdiveと直前の中央捕捉を連結して確認
D02-20 C 仮 高 左への浮上は可能。同一魚は暫定。loop.pyで競合時の次の1手を照合
D02-21 B 試 高 上と左上の魚字を独立に変更。test_competitionとloop.py
D02-22 D 検 中 145.8秒から154秒の対応は不明。浮上窓の候補と直前2hopを照合
D02-23 B 検 高 160.6秒の上段可視魚数を時系列で確認。後続を侵入魚と混同しない
D02-24 B 検 高 Aは135.9秒浮上で早い。154秒窓と初侵入IDの交差を比較
W8-03 B 検 高 f1992→2044を基準に上段候補を比較。時計飛び補正前後を併記
W8-04 B 検 中 重なりだけでは捕捉扱いしない。149.5秒のblockとS3終了を照合
W8-05 B 検 高 抜山近傍とは別。surface履歴とleakの組を照合
W8-06 E 修 高 初回の財浮上を訂正。loop.pyで単独循環・財2枚・魚字併用の後退をQで検証。F棄却
W8-07 B 済 中 初回答をW8-08で訂正。(4,3)初期Empty、f1876の後続状態とは区別
W8-08 A 済 中 (5,3)の兵は一致。f350・JPデータと契約の初期上書きを確認
W8-09 B 検 高 Aは119.7秒消失。122.05秒の右檻と魚を照合
W8-10 B 検 高 Aは119.6秒に1体のみ。3体の麻痺残と攻撃中断、右檻消失を追跡
W8-11 B 検 中 最後尾IDは未確定。f1503の相対位置とparalysisで照合
W8-12 D 仮 中 f1522の爆発者は暫定。118.14秒近傍の挟潮群を候補化
W8-13 B 試 高 二重潜行は不可、通常と魚字は共存可。旧vacancy_and_locksとtest_competition
W8-14 B 検 中 歩行とhopを区別。f1876から上に歩いた可視個体の経路を比較
W8-15 A 試 高 A待機との不一致。loop.pyで財あり・上占有時の左浮上を検査
W8-16 A 試 高 上隣の魚字を外す対照を追加。loop.pyで左と上の分岐を検査"""
res=['# 52件の判定台帳','','A＝データまたは独立観測で補強、B＝明瞭な目視、C＝経験的推定、D＝同定困難、E＝矛盾あり。確度は回答中の主現象に付け、因果の確定度は別記。高は勝敗・操作、中は識別や時間、低は表示中心。各IDは原文の映像根拠へ。実装と照合結果を区別する。','','|ID|戦闘イベント|人間判定|確度|影響|処置|Aとの一致・差と検証方法|','|---|---|---|---|---|---|---|']
states=dict(済='実装済み・変更不要',修='今回反映',試='回帰テスト追加',仮='複数仮説',検='追加検証',保='低影響で保留')
sections={s.split('　')[0]:s for s in raw.split('\n## ')[1:]}
assert len(sections)==52
seen=set()
for line in decisions.splitlines():
    k,certainty,state,impact,notes=line.split(' ',4)
    sec=sections[k]
    assert k not in seen
    seen.add(k)
    q=sec.splitlines()[0].split('　',1)[1]
    a=next((x.split('　',1)[-1] for x in sec.splitlines() if x.startswith('- 人間の回答')),'原文参照')
    a=re.sub(r'\[([^]]+)\]\([^)]+\)',r'\1',a)
    if k=='R50-03':a='追試T2で文字魚残存勝利。追加魚は下の赤門。'
    if k=='W8-06':a+=' 後日訂正。単独時は財手前を循環、財2枚でも財と別魚でも後退浮上。'
    target=next(iter(re.findall(r'\((human_rulings/[^)]+)\)',sec)),'HUMAN_RULINGS.md')
    res.append(f'|[{k}](../{target})|{q}|{a}|{certainty}|{impact}|{states[state]}|{notes}|')
assert seen==set(sections)
(h/'RULINGS.md').write_text('\n'.join(res)+'\n',encoding='utf8')

