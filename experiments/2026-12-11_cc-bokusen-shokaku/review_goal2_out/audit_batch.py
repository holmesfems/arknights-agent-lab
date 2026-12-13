"""Goal2 audit: random-mutation batch search around a strictly-valid plan.
Measures validity rate, speed, score spread, rank stability under model perturbation,
and lists the top plans for manual exploit review.
python -X utf8 review_goal2_out/audit_batch.py [N]
"""
import copy
import json
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from battle import simulate, load, DIRECTIONS  # noqa: E402
from battle import TILES  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 600
UNTIL = 175
rng = random.Random(20261213)
base = load(str(ROOT / "battle_results/reduced.json"))
tiles = [list(t) for t in TILES]


def score(r):
    if not r["valid"] or not r["metrics"]:
        return None
    m = r["metrics"]
    return round(m["defense"] + 0.01 * m["kills"], 3)


def mutate(p):
    q = copy.deepcopy(p)
    ev = q["events"]
    kind = rng.choice(["facing", "time", "pos", "drop", "facing2"])
    idx = [i for i, e in enumerate(ev) if e["op"] in ("deploy", "skill", "retreat", "device")]
    i = rng.choice(idx)
    e = ev[i]
    if kind in ("facing", "facing2") and e["op"] == "deploy":
        e["facing"] = rng.choice(DIRECTIONS)
    elif kind == "time":
        e["t"] = round(max(0, e["t"] + rng.uniform(-5, 5)), 2)
    elif kind == "pos" and e["op"] == "deploy":
        e["pos"] = rng.choice(tiles)
    elif kind == "drop":
        ev.pop(i)
    ev.sort(key=lambda a: a["t"])  # keep order legal
    q.pop("_mut", None)
    return q, f"{kind}@{i}"


rows = []
t0 = time.perf_counter()
fails = {}
for k in range(N):
    q, tag = mutate(base)
    if rng.random() < 0.5:
        q, tag2 = mutate(q); tag += "+" + tag2
    r = simulate(q, until=UNTIL)
    s = score(r)
    if s is None:
        reason = (r["errors"][0]["reason"] if r["errors"] else r["status"]).split(":")[0]
        fails[reason] = fails.get(reason, 0) + 1
    rows.append(dict(k=k, tag=tag, valid=r["valid"], status=r["status"], score=s,
                     kills=r["metrics"]["kills"] if r["metrics"] else None, plan=q))
elapsed = time.perf_counter() - t0
valid = [x for x in rows if x["score"] is not None]
base_r = simulate(base, until=UNTIL)

# rank stability under model perturbations (top 60 valid by default score)
top = sorted(valid, key=lambda x: -x["score"])[:60]
perturb = {"delay0.3": {"delay": 0.3}, "windup0.9": {"windup": 0.9}, "paired0.2": {"paired_slow": 0.2},
           "cage1": {"cage_limit": 1}, "hz30": None}


def spearman(a, b):
    n = len(a)
    ra = {v: i for i, v in enumerate(sorted(range(n), key=lambda i: a[i]))}
    rb = {v: i for i, v in enumerate(sorted(range(n), key=lambda i: b[i]))}
    d2 = sum((ra[i] - rb[i]) ** 2 for i in range(n))
    return round(1 - 6 * d2 / (n * (n * n - 1)), 3)


stab = {}
for name, mdl in perturb.items():
    sc = []
    for x in top:
        q = copy.deepcopy(x["plan"])
        if mdl:
            q["model"] = {**q.get("model", {}), **mdl}
            r = simulate(q, until=UNTIL)
        else:
            r = simulate(q, until=UNTIL, hz=30)
        sc.append(score(r) if score(r) is not None else -1)
    pairs = [(a["score"], b) for a, b in zip(top, sc)]
    stab[name] = dict(spearman=spearman([p[0] for p in pairs], [p[1] for p in pairs]),
                      became_invalid=sum(b == -1 for _, b in pairs),
                      top1_default_rank_under_perturb=sorted(range(len(sc)), key=lambda i: -sc[i]).index(0) + 1)

summary = dict(
    N=N, seconds=round(elapsed, 2), per_trial=round(elapsed / N, 4),
    valid_rate=round(len(valid) / N, 3), fail_reasons=fails,
    base_score=score(base_r), base_kills=base_r["metrics"]["kills"],
    score_quantiles=[sorted(x["score"] for x in valid)[int(q * (len(valid) - 1))] for q in (0, .25, .5, .75, .9, 1)],
    n_better_than_base=sum(x["score"] > score(base_r) for x in valid),
    clears=sum(x["status"] == "clear" for x in rows),
    rank_stability_top60=stab,
    top10=[dict(tag=x["tag"], score=x["score"], kills=x["kills"], status=x["status"]) for x in top[:10]],
)
(HERE / "audit_batch.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf8")
(HERE / "audit_batch_top_plans.json").write_text(json.dumps([x["plan"] for x in top[:5]], ensure_ascii=False, indent=1), encoding="utf8")
print(json.dumps(summary, ensure_ascii=False, indent=1))
