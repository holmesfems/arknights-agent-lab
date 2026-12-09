"""Score a single-team layout (held all day) or a 2-team plan with model.py's formulas."""
import json, sys
import model as M

class Ctx:
    def __init__(self, team): self.team = team
    def members(self, rid): return self.team.get(rid, [])
    def rooms(self, t, product=None):
        return [r for r in M.ROOMS if r["type"] == t and (product is None or r.get("product") == product)]

def score(teams):
    for t in teams:
        for ms in t.values():
            for o in ms:
                M.OPS.setdefault(o, {})
    S = len(teams)
    ctxs = [Ctx(t) for t in teams]
    rv = {(s, r["id"]): M.room_value(r, ctxs[s].members(r["id"]), ctxs[s]) for s in range(S) for r in M.ROOMS}
    class Plan: pass
    p = Plan(); p.shifts = S; p.rooms = M.ROOMS; p.ctxs = ctxs
    detail = {}
    for s, c in enumerate(ctxs):
        lmd, gold = M.trade_numbers(c.members("trade"), c)
        sup = sum(M.manufacture_eff(r, c.members(r["id"]), c) / M.GOLD_ITEM_HOURS for r in c.rooms("manufacture", "gold"))
        recs = sum(v for (ss, rid), v in rv.items() if ss == s and rid.startswith("rec"))
        detail[s] = {"lmd_per_h": round(lmd, 1), "gold_use_per_h": round(gold, 3), "gold_supply_per_h": round(sup, 3),
                     "record_sanity_per_h": round(recs, 3), "trade_eff": round(M.trade_eff(c.members("trade"), c), 3)}
    return M.total_value(p, rv), detail

if __name__ == "__main__":
    M.OPS.setdefault("地灵", {})["hire"] = 0.30
    before = {"ctrl": ["阿米娅", "幽灵鲨", "Mon3tr", "芬", "翎羽"], "gold": ["阿兰娜", "米格鲁", "石英"],
              "rec1": ["泡泡", "卡缇", "红豆"], "rec2": ["历阵锐枪芬", "圣约送葬人", "流星"], "rec3": ["缠丸", "黑角", "讯使"],
              "rec4": ["杰西卡", "烈夏", "松果"], "trade": ["慕斯", "夜刀", "深海色"], "office": ["地灵"],
              "meet": ["暗索", "白雪"], "pow1": ["THRM-EX"], "pow2": ["PhonoR-0"], "pow3": ["炎熔"]}
    plan = json.load(open("plan.json", encoding="utf-8"))["shifts"]
    vb, db = score([before])
    va, da = score(plan)
    v1, d1 = score([plan[0]]); v2, d2 = score([plan[1]])
    out = {"before": round(vb, 3), "after": round(va, 3), "after_team1": round(v1, 3), "after_team2": round(v2, 3),
           "gain_pct": round((va / vb - 1) * 100, 1), "before_detail": db, "after_detail": da,
           "before_layout": before,
           "card_note": "前＝変更前の実際の配置　どちらも同じ計算式での見積もり",
           "note": "before = 2026-12-09 の实际の当前进驻（ピッカーの部屋バッジから読んだ）を1日中置いた場合。単位は理性/時。体力切れ（注意力涣散）は考えていない。"}
    json.dump(out, open("before_after.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))
