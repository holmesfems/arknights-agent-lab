"""Goal2 independent audit: recompute accuracy from scratch, breakdowns, baselines.

Re-runs simulate() itself (does not read battle_results/validation.json for predictions).
Run from the experiment directory:  python -X utf8 review_goal2_out/audit_stats.py
"""
import json
import sys
import time
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from battle import simulate, load  # noqa: E402

LABELS = ["water8", "seven23", "D02", "E05", "A04"]
obs_all = json.loads((ROOT / "battle_plans/observed.json").read_text(encoding="utf8"))


def checkpoints(label):
    d = {}
    for t, _, k, dp, s in obs_all[label]["observations"]:
        d[t] = [k, dp, s]  # last per time (after simultaneous actions)
    return d


def run(label, diagnostic=True, hz=10, until=None):
    cps = checkpoints(label)
    p = load(label)
    u = until or max(cps) + 0.01
    r = simulate(p, until=u, diagnostic=diagnostic, samples=sorted(cps), hz=hz)
    fr = {round(f["t"], 4): f for f in r["frames"]}
    rows = []
    for t, o in sorted(cps.items()):
        f = fr.get(round(t, 4))
        if f is None:
            continue
        rows.append((t, o, [f["kills"], f["dp"], f["slots"]]))
    return r, rows


def mae(rows, i):
    return round(mean(abs(o[i] - p[i]) for _, o, p in rows), 4) if rows else None


out = {"per_trial": {}, "bins": {}, "baselines": {}, "strict": {}, "determinism": {}, "speed": {}}
all_rows = {}
for lab in LABELS:
    r, rows = run(lab)
    all_rows[lab] = rows
    errs = [abs(o[0] - p[0]) for _, o, p in rows]
    first_div = next((t for t, o, p in rows if o[0] != p[0]), None)
    first_err = r["errors"][0]["t"] if r["errors"] else None
    leaks = r["metrics"]["leaks"] if r["metrics"] else []
    out["per_trial"][lab] = dict(
        n=len(rows), kills_mae=mae(rows, 0), dp_mae=mae(rows, 1), slots_mae=mae(rows, 2),
        slots_exact=sum(o[2] == p[2] for _, o, p in rows),
        kills_exact=sum(o[0] == p[0] for _, o, p in rows),
        max_kill_err=max(errs), first_kill_divergence_t=first_div,
        diag_first_error_t=first_err, diag_errors=len(r["errors"]),
        first_leak=(leaks[0]["t"] if leaks else None),
        final_obs=rows[-1][1], final_pred=rows[-1][2],
        frac_rows_with_obs_kills_zero=round(sum(o[0] == 0 for _, o, _ in rows) / len(rows), 3),
    )

flat = [r for rows in all_rows.values() for r in rows]
out["pooled"] = dict(n=len(flat), kills_mae=mae(flat, 0), dp_mae=mae(flat, 1), slots_mae=mae(flat, 2),
                     slots_exact_rate=round(sum(o[2] == p[2] for _, o, p in flat) / len(flat), 4))
# trial-weighted (each trial = 1 unit)
out["trial_weighted"] = {k: round(mean(out["per_trial"][l][k] for l in LABELS), 4)
                         for k in ("kills_mae", "dp_mae", "slots_mae")}

# time bins
bins = [(0, 30), (30, 60), (60, 90), (90, 120), (120, 140), (140, 999)]
for a, b in bins:
    rows = [r for r in flat if a <= r[0] < b]
    out["bins"][f"{a}-{b}"] = dict(n=len(rows), kills_mae=mae(rows, 0), dp_mae=mae(rows, 1),
                                   slots_exact=sum(o[2] == p[2] for _, o, p in rows),
                                   obs_kills_mean=round(mean(o[0] for _, o, _ in rows), 2) if rows else None)

# strict (non-diagnostic) evaluable region
for lab in LABELS:
    r, rows = run(lab, diagnostic=False)
    stop = r["errors"][0]["t"] if r["errors"] else None
    out["strict"][lab] = dict(valid=r["valid"], status=r["status"], stop=stop,
                              evaluable_rows=len(rows), of=len(all_rows[lab]),
                              kills_mae=mae(rows, 0), dp_mae=mae(rows, 1))
srows = []
for lab in LABELS:
    r, rows = run(lab, diagnostic=False)
    srows += rows
out["strict_pooled"] = dict(n=len(srows), kills_mae=mae(srows, 0), dp_mae=mae(srows, 1),
                            fraction_evaluable=round(len(srows) / len(flat), 3))


# baselines with same info (observation times + other trials only, leave-one-out)
def step_lookup(cps, t):
    ks = [t0 for t0 in cps if t0 <= t]
    return cps[max(ks)] if ks else [0, 0, 0]


base = {}
for lab in LABELS:
    rows = all_rows[lab]
    others = [l for l in LABELS if l != lab]
    oc = {l: checkpoints(l) for l in others}
    b_zero = mean(abs(o[0]) for _, o, _ in rows)
    b_loo = mean(abs(o[0] - mean(step_lookup(oc[l], t)[0] for l in others)) for t, o, _ in rows)
    b_med = mean(abs(o[0] - median(step_lookup(oc[l], t)[0] for l in others)) for t, o, _ in rows)
    donors = {l: mean(abs(o[0] - step_lookup(oc[l], t)[0]) for t, o, _ in rows) for l in others}
    base[lab] = dict(model=out["per_trial"][lab]["kills_mae"], zero=round(b_zero, 3),
                     loo_mean=round(b_loo, 3), loo_median=round(b_med, 3),
                     donor_D02=round(donors.get("D02", float("nan")), 3) if "D02" in donors else None,
                     best_donor_oracle=min(donors, key=donors.get),
                     best_donor_mae=round(min(donors.values()), 3))
out["baselines"] = base

# end-state accuracy (one number per trial: the only independent outcomes we have)
out["final_kills_abs_err"] = {l: abs(out["per_trial"][l]["final_obs"][0] - out["per_trial"][l]["final_pred"][0]) for l in LABELS}

# determinism + speed
p = load("water8")
t0 = time.perf_counter()
a = simulate(p, until=165, diagnostic=True)
t1 = time.perf_counter()
b = simulate(p, until=165, diagnostic=True)
out["determinism"]["water8_identical"] = json.dumps(a, sort_keys=True, default=str) == json.dumps(b, sort_keys=True, default=str)
out["speed"]["water8_165s_10hz_diag_sec"] = round(t1 - t0, 3)
for hz in (5, 10, 30, 60):
    t0 = time.perf_counter(); simulate(p, until=165, diagnostic=True, hz=hz)
    out["speed"][f"hz{hz}"] = round(time.perf_counter() - t0, 3)
# input not mutated
import copy
p2 = load("E05"); snap = copy.deepcopy(p2); simulate(p2, until=120)
out["determinism"]["input_unchanged"] = p2 == snap

(HERE / "audit_stats.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf8")
with open(HERE / "timeline_errors.csv", "w", encoding="utf8") as fh:
    fh.write("trial,t,obs_kills,pred_kills,obs_dp,pred_dp,obs_slots,pred_slots\n")
    for lab, rows in all_rows.items():
        for t, o, pr in rows:
            fh.write(f"{lab},{t},{o[0]},{pr[0]},{o[1]},{pr[1]},{o[2]},{pr[2]}\n")
print(json.dumps(out, ensure_ascii=False, indent=1))
