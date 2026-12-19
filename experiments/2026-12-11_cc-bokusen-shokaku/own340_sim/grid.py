import os, sys, json, copy, itertools
os.environ["SQUAD"] = "own"
from own import BASE, prep, solve
import copy
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
SEEDS = [r["seed"] for r in json.loads(Path("v2_best_229.json").read_text(encoding="utf-8"))["rows"]][:int(os.environ.get("NSEED", 12))]
def variant(sail, chil_ret, trag_after_chil):
    s3 = round(sail + 1.1, 2); tx = round(s3 + 0.03, 2)
    m = {("deploy", "サイラッハ", 1.6): sail, ("skill", "サイラッハ", 2.7): s3,
         ("deploy", "テキサス", 0.9): tx, ("skill", "テキサス", 1.0): round(tx + 0.1, 2),
         ("deploy", "ケルシー・エスペランタ", 1.5): round(tx + 0.17, 2), ("retreat", "テキサス", 1.5): round(tx + 0.57, 2),
         ("deploy", "チルチャック", 1.8): round(tx + 0.62, 2), ("retreat", "チルチャック", 19.1): chil_ret}
    if trag_after_chil:
        m[("deploy", "トラゴーディア", 17.6)] = chil_ret
    return m
def one(args):
    key, seed = args
    p = prep(copy.deepcopy(BASE))
    m = variant(*key)
    for e in p["events"]:
        k = (e["op"], e.get("name"), e["t"])
        if k in m: e["t"] = m[k]
    p["events"].sort(key=lambda x: x["t"])
    b, sh = solve(p, seed, end=float(os.environ.get("END", 66)))
    return key, seed, round(b.t, 1), (b.errors[0]["reason"] if b.errors else None), sh
if __name__ == "__main__":
    keys = list(itertools.product([0.9, 1.0, 1.1], [17.1, 17.6, 18.3, 19.1], [False, True]))
    jobs = [(k, s) for k in keys for s in SEEDS]
    with ProcessPoolExecutor(8) as ex:
        res = list(ex.map(one, jobs))
    from collections import defaultdict
    agg = defaultdict(list)
    for k, s, t, err, sh in res: agg[k].append((t, err, sh))
    for k, v in sorted(agg.items(), key=lambda kv: -sum(t >= 63 for t, _, _ in kv[1])):
        errs = {}
        for t, e, _ in v: errs[e] = errs.get(e, 0) + 1
        sh = v[0][2]
        print(k, "reach63", sum(t >= 63 for t, _, _ in v), "/", len(v), "median end", sorted(t for t, _, _ in v)[len(v)//2], errs, {a: b for a, b in sh.items()})
