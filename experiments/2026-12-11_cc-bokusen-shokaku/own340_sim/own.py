"""Own Closure (P0, X3: cost 15, floor -5) + P6 Mantra (cost 19) vs current live squad.
A deploy/device that the floor refuses is pushed back 1 frame at a time until it pays."""
import sys, json, copy, os, time
sys.path.insert(0, r"C:\Users\holmesfems\Documents\Codex\2026-12-18\920\work")
sys.path.insert(0, r"G:\Videos\an39_risei2\riseiCalculator\git\arknights-agent-lab\experiments\2026-12-11_cc-bokusen-shokaku")
os.chdir(r"G:\Videos\an39_risei2\riseiCalculator\git\arknights-agent-lab\experiments\2026-12-11_cc-bokusen-shokaku")
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import v2_run, v2_sim
from v2_sim import simulate
BASE = json.loads(Path("v2_best_229.json").read_text(encoding="utf-8"))["plan"]
END = float(os.environ.get("END", 240))

OPENS = {
 # B: Texas waits for Saileach S3; Chilchuck after Texas leaves (4,3)  (first try)
 "B": {("skill", "テキサス", 1.0): 2.8, ("retreat", "テキサス", 1.5): 3.3,
       ("deploy", "ケルシー・エスペランタ", 1.5): 2.75, ("deploy", "チルチャック", 1.8): 3.35},
 # A: Saileach first so her S3 comes earlier and pays for Texas; Chilchuck right after Texas
 "A": {("deploy", "サイラッハ", 1.6): 0.9, ("skill", "サイラッハ", 2.7): 2.0,
       ("deploy", "テキサス", 0.9): 2.03, ("skill", "テキサス", 1.0): 2.13,
       ("deploy", "ケルシー・エスペランタ", 1.5): 2.2, ("retreat", "テキサス", 1.5): 2.6,
       ("deploy", "チルチャック", 1.8): 2.65},
}
OPEN = OPENS.get(os.environ.get("REORDER", ""), {})
def run(seed):
    p = prep(copy.deepcopy(BASE))
    b, shifts = solve(p, seed)
    return dict(seed=seed, end=round(b.t, 1), err=(b.errors[0]["reason"] if b.errors else None),
                erract=(b.errors[0]["action"] if b.errors else None),
                leaks=len(b.leaks), win=b.victory(), shifts=shifts)

def prep(p):
    p["model"]["own340"] = os.environ.get("SQUAD", "own") == "own"
    if os.environ.get("REORDER"):
        for e in p["events"]:
            k = (e["op"], e.get("name"), e["t"])
            if k in OPEN: e["t"] = OPEN[k]
    for f in EXTRA_PREP: f(p)
    p["events"].sort(key=lambda x: x["t"])
    return p
EXTRA_PREP = []

def solve(p, seed, end=None):
    end = END if end is None else end
    orig = {id(e): e["t"] for e in p["events"]}
    def same(e, a):
        return all(e.get(f) == a.get(f) for f in ("t","op","name","pos","value"))
    shifts = {}
    for _ in range(600):
        b = simulate(p, seed, end=end)
        err = b.errors[0] if b.errors else None
        wang_late = (err and err["reason"] == "stone unavailable" and "ウァン" not in b.units
                     and any(w.get("name") == "ウァン" and w["op"] == "deploy" for w in p["events"]))
        if not err or not ("insufficient DP" in err["reason"] or wang_late):
            break
        a = err["action"]
        e = next(e for e in p["events"] if same(e, a))
        t0 = orig[id(e)]
        e["t"] = round(e["t"] + 1/30, 4)
        for f in p["events"]:
            if f is not e and orig[id(f)] == t0 and f["t"] < e["t"] and p["events"].index(f) > p["events"].index(e):
                f["t"] = e["t"]
        p["events"].sort(key=lambda x: x["t"])
        shifts[f"{e['op']} {e.get('name') or e.get('value')} @{t0}"] = round(e["t"] - t0, 3)
    return b, shifts

if __name__ == "__main__":
    seeds = [int(x) for x in sys.argv[1:]] or [r["seed"] for r in json.loads(Path("v2_best_229.json").read_text(encoding="utf-8"))["rows"]]
    t0 = time.time()
    with ProcessPoolExecutor(8) as ex:
        res = list(ex.map(run, seeds))
    print(json.dumps(res, ensure_ascii=False))
    print("time", round(time.time()-t0, 1), file=sys.stderr)
