"""Equal-budget comparison. Per-candidate evidence belongs in a fresh local output folder."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from time import perf_counter

from combat import Combat
from extract import HERE, load, write
from field import Field, Rules
from search import Pool, neighbor

SEEDS = (7, 23, 47, 89, 131)
BUDGET = 128


def worlds(base):
    # Five calls per candidate, including invalid actions. No discounted or cached scores.
    return (
        ("base", base, 0),
        ("early4", base, -4),
        ("late4", base, 4),
        ("fast", Field(base.case, Rules(speed_scale=2, hit_delay=.52, reach=.04,
                                        summon_period=15, caster_buff=False, player_atk_scale=.9)), 4),
        ("attrition", Field(base.case, Rules(enemy_hp_scale=1.25, enemy_atk_scale=1.2,
                                             self_protect=True, splash=.65, sp_lock=1.3,
                                             first_enemy_hit=.15, crit_seed=None)), 0),
    )


def shift(actions, delta, first, only=None):
    return tuple(a._replace(f=max(first, a.f+delta)) if only is None or only == i else a
                 for i, a in enumerate(actions))


def compact(r):
    return dict(win=r["win"], reason=r["reason"], F=r["F"], loss=r["loss"], life=r["life"],
                hp_loss=r["hp_loss"], leaks=len(r["leaks"]), deaths=len(r["deaths"]),
                kills=r["kills"], pending=len(r["pending"]), extra=r["extra"],
                left=len(r["left"]), hp_left=round(sum(e["hp"] for e in r["left"]), 3))


def objective(outcomes, actions):
    r = outcomes["base"]
    variants = list(outcomes.values())
    # Among losses, prefer removing threats to simply keeping the clock running.
    if not r["win"]:
        return (0, int(not r["errors"]), r["kills"]-r["extra"], -len(r["pending"]),
                -sum(e["hp"] for e in r["left"]), -len(r["leaks"]), -len(actions))
    return (1, -r["loss"], sum(v["win"] for v in variants),
            -sum(v["loss"] if v["win"] else 100 for v in variants),
            -len(actions), -sum(len(v["deaths"]) for v in variants), -r["F"])


def evaluate(cases, actions):
    results = {}
    for label, b, delta in cases:
        plan = shift(actions, delta, b.case["start"]["pause_F_est"])
        results[label] = Combat(b, plan, detailed=False).run()
    return results, objective(results, actions)


def signature(actions):
    return sha256(json.dumps(actions, separators=(",", ":")).encode()).hexdigest()[:16]


def record(i, op, parent, actions, outcomes, rank):
    r = outcomes["base"]
    issue = min(r["deaths"] + r["leaks"], key=lambda e:e["F"], default=None)
    veto = {k: v["errors"] for k, v in outcomes.items() if v["errors"]}
    return dict(i=i, op=op, parent=parent, plan=signature(actions), actions=[a.as_dict() for a in actions],
                results={k:compact(v) for k, v in outcomes.items()}, rank=rank, first_issue=issue,
                leaks=r["leaks"], remaining=r["left"], pending=r["pending"], invalid=veto)


def run_one(method, seed, budget, pool, cases, log):
    start = perf_counter()
    rng = Random(seed)
    archive, seen = [], set()
    first = first_clean = first_stable = best = None
    wins = clean = stable = 0
    for i in range(1, budget+1):
        for attempt in range(200):
            parent = None
            if method == "greedy" or (i == 1 and method == "local"):
                op, draft = "greedy", pool.greedy()
            elif method == "random" or attempt >= 24 or (i>7 and rng.random()<.08):
                op, draft = "resample", pool.random(rng)
            else:
                anchor = archive[0] if rng.random()<.72 else rng.choice(archive)
                _, parent, old, problem = anchor
                op, draft = neighbor(rng, pool, (old, problem), i-1 if attempt == 0 else 7)
            actions = pool.build(draft)
            if actions and actions not in seen:
                break
        else:
            raise RuntimeError("unique proposal budget exhausted")
        seen.add(actions)
        outcomes, rank = evaluate(cases, actions)
        r = outcomes["base"]
        row = record(i, op, parent, actions, outcomes, rank)
        if log:
            print(json.dumps(row, ensure_ascii=False, separators=(",", ":")), file=log)
        if r["win"]:
            wins += 1
            first = first or i
            if r["loss"] == 0:
                clean += 1
                first_clean = first_clean or i
        if all(v["win"] and not v["loss"] for v in outcomes.values()):
            stable += 1
            first_stable = first_stable or i
        if best is None or rank > best["rank"]:
            best = row
        diagnosis = next((v for v in outcomes.values() if v["leaks"] or v["deaths"]), r)
        archive.append((rank, i, draft, diagnosis))
        archive.sort(key=lambda entry: entry[0], reverse=True)
        del archive[6:]
    return dict(method=method, seed=seed, proposals=len(seen), simulations=len(seen)*len(cases),
                first_win=first, first_clean=first_clean, first_stable=first_stable,
                wins=wins, clean=clean, stable=stable, best=best, seconds=round(perf_counter()-start, 4))


def compare(out, budget=BUDGET, seeds=SEEDS):
    out.mkdir(exist_ok=False, parents=True)
    t0 = perf_counter()
    base = Field()
    pool, cases = Pool(base), worlds(base)
    write(out/"coverage.json", list(pool.coverage_rows()))
    write(out/"settings.json", dict(budget=budget, seeds=list(seeds), variants=[x[0] for x in cases],
                                    game_Fps=30, run_id=base.case["run_id"], battle_id=base.case["battle_id"]))
    write(out/"input.json", base.case)
    rows = []
    for method, seed in [("greedy", None)] + [(m, s) for s in seeds for m in ("random", "local")]:
        with (out/f"{method}-{seed}.jsonl").open("x", encoding="utf-8") as log:
            result = run_one(method, seed, 1 if seed is None else budget, pool, cases, log)
        rows.append(result)
        best = result["best"]
        print(method, seed, result["first_win"], result["first_stable"], result["stable"],
              best["rank"], best["plan"], f"{result['seconds']:.2f}s", flush=True)
        write(out/"progress.json", rows)
    winner = max(rows, key=lambda row: row["best"]["rank"])
    write(out/"winner.json", winner)
    write(out/"summary.json", dict(rows=rows, seconds=round(perf_counter()-t0, 4)))
    print("complete", winner["method"], winner["seed"], winner["best"]["actions"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("output", type=Path)
    p.add_argument("--budget", type=int, default=BUDGET)
    p.add_argument("--seeds", nargs="+", type=int, default=SEEDS)
    a = p.parse_args()
    compare(a.output, a.budget, a.seeds)
