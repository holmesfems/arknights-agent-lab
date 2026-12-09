"""基地シフトの評価モデル（search.py 用）。2026-12-09 の手持ち（roster.json）の「いま解放されている」基地スキルで組む。

- 基地: 153（制御中枢・応接室・製造所5（中級作戦記録4・純金1）・貿易所1・発電所3・事務室）
- 交代: 2班を1日1回の队列轮换で入れ替え → 1シフト24時間
- スキルの値: building_data（大陸版）で各人の昇進・レベルで解放済みのスキルを選び（unlocked_buffs.json）、
  所属などの用語は base_skills の terms で確かめた。
- 単位: 理性/時（risei_lists values, mainland, 2026-12-09T03:21Z: 中級作戦記録 3.44448 / 純金 1.8 / 龍門幣1000 3.6）

  python <skill>/scripts/search.py model.py --seconds 120
"""

import os
import sys

SKILL = r"C:/Users/holmesfems/AppData/Local/Claude-Data/claude_pzs8sxrjxfjjc/rpm/d9cf5b94/b90f9f19/plugin_012tkvFdEkDZHTtxSrFh4e4t/skills/arknights-base-shift/scripts"
sys.path.insert(0, SKILL)
from trade import trade_rate  # noqa: E402

SHIFTS = 2
SHIFT_HOURS = 24
DORM_SLOTS = 20

SANITY_PER_LMD = 3.6 / 1000
SANITY_PER_GOLD = 1.8
RECORD_SANITY_PER_HOUR = 3.44448 / 3
GOLD_ITEM_HOURS = 4320 / 3600
TIE = 0.001

ROOMS = (
    [{"id": "trade", "type": "trading", "slots": 3, "depends": ["ctrl"]}]
    + [{"id": "gold", "type": "manufacture", "product": "gold", "slots": 3, "depends": ["ctrl", "pow1", "pow2", "pow3"]}]
    + [{"id": f"rec{i}", "type": "manufacture", "product": "record", "slots": 3, "depends": ["ctrl"]} for i in (1, 2, 3, 4)]
    + [{"id": f"pow{i}", "type": "power", "slots": 1} for i in (1, 2, 3)]
    + [
        {"id": "ctrl", "type": "control", "slots": 5},
        {"id": "meet", "type": "meeting", "slots": 2},
        {"id": "office", "type": "hire", "slots": 1, "depends": ["ctrl"]},
    ]
)

# 作業用プラットフォーム（terms cc.tag.op のうち手持ち）
PLATFORMS = {"Lancet-2", "THRM-EX", "正义骑士号", "Friston-3", "PhonoR-0", "CONFESS-47", "GALLUS²"}
# ラテラーノ（cc.g.laterano のうち手持ち。新約エクシア本人は入っていない）
LATERANO = {"蕾缪安", "CONFESS-47"}
# シラクーザ（cc.g.siracusa のうち、貿易所のスキルを持つ手持ち）
SIRACUSA = {"拉普兰德", "贝洛内"}

# 製造所: record=作戦記録だけ, gold=純金だけ, any=両方。値は 24時間シフトの平均。
OPS = {
    # --- 製造所 ---
    "酒神": {"record": 0.35},
    "怒潮凛冬": {"record": 0.30},
    "红豆": {"record": 0.30},
    "圣约送葬人": {"record": 0.20},
    "杰西卡": {"any": 0.25},
    "香草": {"any": 0.25},
    "泡普卡": {"any": 0.25},  # 体力消費+0.25
    "芬": {"any": 0.246, "trade": 0.30},  # 急性子: 20%→毎時+1%→25%（24hの平均）
    "克洛丝": {"any": 0.242},  # 慢性子: 15%→毎時+2%→25%
    "雪猎": {"any": 0.20},  # 体力消費+0.25
    "裁度": {"any": 0.20},  # 体力消費+0.25
    "铅踝": {"any": 0.18},  # 30%−（体力の落差4ごとに5%）。24hの平均を約18%と見積もり
    "白面鸮": {"any": 0.15},
    "夜刀": {"any": 0.15, "trade": 0.30},
    "历阵锐枪芬": {"any": 0.15},
    "野鬃": {"any": 0.15},
    "洋灰": {"any": 0.15},
    "豆苗": {"any": 0.15},
    "石英": {"any": 0.15},
    "流星": {"any": 0.15},
    "褐果": {"any": 0.15},
    "黑角": {"any": 0.10, "trade": 0.10},
    "蛇屠箱": {"any": 0.10},
    "卡缇": {"any": 0.10},
    "米格鲁": {"any": 0.10},
    "引星棘刺": {"gold": 0.30},
    "夜烟": {"gold": 0.30},
    "阿罗玛": {"gold": 0.25},  # 体力消費+0.25
    "杏仁": {"gold": 0.25},  # 体力消費+0.25
    "阿兰娜": {"gold_per_platform": 0.05},  # 発電所の作業用プラットフォーム1体につき金属+5%
    # --- 貿易所 ---
    "德克萨斯": {"trade_with": ("拉普兰德", 0.65)},  # 拉普兰德と同じ貿易所で+65%（体力消費+0.3）
    "拉普兰德": {"trade": 0.0},  # 德克萨斯と同室で 体力-0.1・上限+2
    "冻河": {"trade_per_other": 0.20},
    "吉星": {"trade_per_other": 0.10},
    "新约能天使": {"trade_per_laterano": 0.15},
    "蕾缪安": {"trade": 0.20},
    "CONFESS-47": {"trade": 0.0, "power": 0.10},
    "贝洛内": {"trade": 0.40},  # 30% + 伺夜が基地内で+10%（伺夜は応接室で使う前提）
    "古米": {"trade": 0.30},
    "月见夜": {"trade": 0.30},
    "空爆": {"trade": 0.30},
    "慕斯": {"trade": 0.30},
    "真言": {"trade": 0.27},  # 25% + エリート（真言本人だけ）の施設1室×2%
    "莫菲丝": {"trade": 0.25},
    "远山": {"trade": 0.25},
    "玫兰莎": {"trade": 0.25},
    "深巡": {"trade": 0.25},  # 乌尔比安は在籍だが基地にいないなら+5%は無し
    "银灰": {"trade": 0.20},
    "风絮": {"trade": 0.20},
    "海蒂": {"trade": 0.20},
    "衡沙": {"trade": 0.20},
    "深海色": {"trade": 0.20},
    "安德切尔": {"trade": 0.20},
    "讯使": {"trade": 0.15},
    "角峰": {"trade": 0.15},
    "可露希尔": {"trade": 0.10, "ctrl_morale": True},
    # --- 制御中枢 ---
    "阿米娅": {"ctrl_trade": 0.07},
    "明椒": {"ctrl_trade": 0.07},
    "八幡海铃": {"ctrl_siracusa": 0.05, "heat": 10},
    "Mon3tr": {"ctrl_manu": 0.02, "ctrl_morale": True},
    "结城理": {"ctrl_manu": 0.02},
    "丰川祥子": {"ctrl_gold_heat": True},
    "若叶睦": {"heat": 20},
    "祐天寺若麦": {"heat": 10},
    "三角初华": {"heat_dorm": True},
    "维什戴尔": {"ctrl_morale": True},
    "电弧": {"ctrl_morale": True},
    "凛御银灰": {"ctrl_filler": True},  # 圣聆初雪（事務室）+10% の条件
    "暴雨": {"ctrl_morale": True},
    "清道夫": {"ctrl_morale": True},
    "杜宾": {"ctrl_morale": True},
    "歌蕾蒂娅": {"ctrl_morale": True},
    "红隼": {"ctrl_filler": True},
    # --- 発電所 ---
    "承曦格雷伊": {"power": 0.25},
    "烛煌": {"power": 0.20},
    "格雷伊": {"power": 0.20},
    "雷蛇": {"power": 0.15},
    "国度": {"power": 0.15},
    "埃癸斯": {"power": 0.15},
    "海霓": {"power": 0.15},
    "布丁": {"power": 0.15},
    "清流": {"power": 0.15},
    "空构": {"power": 0.14},
    "煌": {"power": 0.10},
    "炎熔": {"power": 0.10},
    "菲莱": {"power": 0.10},
    "深靛": {"power": 0.10},
    "协律": {"power": 0.10},
    **{n: {"power": 0.10} for n in ("Lancet-2", "THRM-EX", "正义骑士号", "Friston-3", "PhonoR-0", "GALLUS²")},
    # --- 応接室 ---
    "忍冬": {"meeting": 0.20, "meeting_with": ("铃兰", 0.30)},
    "铃兰": {"meeting": 0.0},
    "伺夜": {"meeting": 0.25},
    "赤刃明霄陈": {"meeting": 0.20},
    "暗索": {"meeting": 0.20},
    "12F": {"meeting": 0.20},
    "白雪": {"meeting": 0.20},
    "梅": {"meeting": 0.20},
    "信仰搅拌机": {"meeting": 0.15},
    "风丸": {"meeting": 0.15},
    "虎狼丸": {"meeting": 0.10},
    # --- 事務室 ---
    "遥": {"hire": 0.45},
    "圣聆初雪": {"hire": 0.35, "hire_if_ctrl": ("凛御银灰", 0.10)},
    "淬羽赫默": {"hire": 0.40},
    "宴": {"hire": 0.40},
    "酸糖": {"hire": 0.40},
    "伊桑": {"hire": 0.40},
    "梓兰": {"hire": 0.40},
}
OPERATORS = list(OPS)


def has(op, key):
    return key in OPS.get(op, {})


CANDIDATES = {
    "trading": [o for o in OPS if any(k.startswith("trade") for k in OPS[o])],
    "manufacture": [o for o in OPS if any(has(o, k) for k in ("record", "gold", "any", "gold_per_platform"))],
    "power": [o for o in OPS if has(o, "power")],
    "control": [o for o in OPS if any(k.startswith("ctrl") or k.startswith("heat") for k in OPS[o])],
    "meeting": [o for o in OPS if has(o, "meeting")],
    "hire": [o for o in OPS if has(o, "hire")],
}


def heat(ctrl):
    h = sum(OPS[c].get("heat", 0) for c in ctrl)
    if any(has(c, "heat_dorm") for c in ctrl):
        h += 20  # 宿舎20人
    return h


def manufacture_eff(room, ms, ctx):
    if not ms:
        return 0.0
    product = room["product"]
    skill = sum(OPS[o].get(product, 0.0) + OPS[o].get("any", 0.0) for o in ms)
    ctrl = ctx.members("ctrl")
    skill += max((OPS[c].get("ctrl_manu", 0.0) for c in ctrl), default=0.0)
    if product == "gold":
        plats = sum(1 for p in ("pow1", "pow2", "pow3") for o in ctx.members(p) if o in PLATFORMS)
        skill += sum(OPS[o].get("gold_per_platform", 0.0) for o in ms) * plats
        if any(has(c, "ctrl_gold_heat") for c in ctrl):
            skill += 0.01 + 0.01 * (heat(ctrl) // 20)
    return 1 + 0.01 * len(ms) + skill


def trade_eff(ms, ctx):
    eff = 0.0
    n = len(ms)
    for o in ms:
        d = OPS[o]
        eff += d.get("trade", 0.0)
        if "trade_with" in d and d["trade_with"][0] in ms:
            eff += d["trade_with"][1]
        eff += d.get("trade_per_other", 0.0) * (n - 1)
        eff += d.get("trade_per_laterano", 0.0) * sum(1 for m in ms if m in LATERANO)
    ctrl = ctx.members("ctrl")
    eff += max((OPS[c].get("ctrl_trade", 0.0) for c in ctrl), default=0.0)
    eff += sum(OPS[c].get("ctrl_siracusa", 0.0) for c in ctrl) * sum(1 for m in ms if m in SIRACUSA)
    return eff


def trade_numbers(ms, ctx):
    if not ms:
        return 0.0, 0.0
    return trade_rate(trade_eff(ms, ctx), ops=len(ms), shift_hours=SHIFT_HOURS)


def meeting_val(ms):
    v = 0.0
    for o in ms:
        d = OPS[o]
        v += d.get("meeting", 0.0)
        if "meeting_with" in d and d["meeting_with"][0] in ms:
            v += d["meeting_with"][1]
    return v


def room_value(room, ms, ctx):
    t = room["type"]
    if t == "manufacture":
        eff = manufacture_eff(room, ms, ctx)
        if room["product"] == "record":
            return RECORD_SANITY_PER_HOUR * eff
        return SANITY_PER_GOLD * eff / GOLD_ITEM_HOURS
    if t == "trading":
        lmd, _ = trade_numbers(ms, ctx)
        return SANITY_PER_LMD * lmd
    if t == "power":
        return TIE * sum(OPS[o].get("power", 0.0) for o in ms)
    if t == "meeting":
        return TIE * meeting_val(ms)
    if t == "hire":
        v = 0.0
        for o in ms:
            d = OPS[o]
            v += d.get("hire", 0.0)
            if "hire_if_ctrl" in d and d["hire_if_ctrl"][0] in ctx.members("ctrl"):
                v += d["hire_if_ctrl"][1]
        return TIE * v
    if t == "control":
        return TIE * len(ms) + TIE * 0.5 * sum(1 for c in ms if has(c, "ctrl_morale"))
    return 0.0


def total_value(plan, room_values):
    S = plan.shifts
    kind = {r["id"]: (r["type"], r.get("product")) for r in plan.rooms}
    records = sum(v for (s, rid), v in room_values.items() if kind[rid] == ("manufacture", "record")) / S
    misc = sum(v for (s, rid), v in room_values.items() if kind[rid][0] in ("power", "meeting", "hire", "control")) / S
    supply = lmd = gold_use = 0.0
    for ctx in plan.ctxs:
        for r in ctx.rooms("manufacture", "gold"):
            supply += manufacture_eff(r, ctx.members(r["id"]), ctx) / GOLD_ITEM_HOURS / S
        for r in ctx.rooms("trading"):
            l, g = trade_numbers(ctx.members(r["id"]), ctx)
            lmd += l / S
            gold_use += g / S
    raw = lmd
    if gold_use > supply:
        lmd *= supply / gold_use
    surplus_gold = max(0.0, supply - gold_use)  # 売り切れない純金も倉庫に残る（価値は純金の理性価値で数える）
    return records + SANITY_PER_LMD * lmd + misc + TIE * SANITY_PER_LMD * raw


def scenarios():
    return [
        {"id": "free", "name": "制約なし（全部探索）"},
        {
            "id": "texlap",
            "name": "德克萨斯+拉普兰德を片方の班に",
            "fixed": {"0": {"trade": ["德克萨斯", "拉普兰德"]}},
        },
        {
            "id": "final",
            "name": "德克+拉普の班に维什戴尔（体力対策）、texlap の結果から詰める",
            "fixed": {"0": {"trade": ["德克萨斯", "拉普兰德"], "ctrl": ["维什戴尔"]}},
            "start": {
                "0": {"trade": ["冻河"], "gold": ["夜烟", "引星棘刺", "阿罗玛"], "rec1": ["酒神", "圣约送葬人", "洋灰"],
                      "rec2": ["豆苗", "卡缇", "褐果"], "rec3": ["铅踝", "米格鲁", "裁度"], "rec4": ["蛇屠箱", "流星", "野鬃"],
                      "pow1": ["承曦格雷伊"], "pow2": ["烛煌"], "pow3": ["格雷伊"],
                      "ctrl": ["Mon3tr", "丰川祥子", "若叶睦", "三角初华"], "meet": ["伺夜", "赤刃明霄陈"], "office": ["遥"]},
                "1": {"trade": ["古米", "贝洛内", "慕斯"], "gold": ["杏仁", "阿兰娜", "香草"], "rec1": ["雪猎", "怒潮凛冬", "黑角"],
                      "rec2": ["历阵锐枪芬", "芬", "石英"], "rec3": ["白面鸮", "泡普卡", "克洛丝"], "rec4": ["杰西卡", "夜刀", "红豆"],
                      "pow1": ["CONFESS-47"], "pow2": ["Lancet-2"], "pow3": ["THRM-EX"],
                      "ctrl": ["结城理", "暴雨", "清道夫", "可露希尔", "电弧"], "meet": ["忍冬", "铃兰"], "office": ["宴"]},
            },
        },
        {
            "id": "texlap_vis",
            "name": "德克+拉普＋中枢に八幡海铃・维什戴尔（体力対策）",
            "fixed": {"0": {"trade": ["德克萨斯", "拉普兰德"], "ctrl": ["八幡海铃", "维什戴尔"]}},
        },
    ]
