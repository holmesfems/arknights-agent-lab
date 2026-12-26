"""Retrospective controls. Leave all initial search inputs, raw scores and plans intact.

Run an extra arm with the same selection and budget, hiding failure locations from
proposal generation. Compare exact signatures and mechanically identical rotations.
No commands in this file operate the device or write to the first experiment.
"""
from __future__ import annotations

from argparse import ArgumentParser
import json
from pathlib import Path
from time import perf_counter

from audit import repeat
from combat import as_action
from diagnose import AFTER, FIRST, DiagnosticCombat, Mode, adjusted, as_recorded, calibrate
from extract import load, require, write
from field import Field, footprint
from search import Pool
from seal import check, digest
from study import BUDGET, SEEDS, compact, run_one, signature, worlds


class Unfocused(Pool):
    """Keep the ranking signal but hide the victim, enemy and time of each failure."""
    def repair(self, rng, draft, diagnostic, variant):
        return super().repair(rng, draft, {"deaths": [], "leaks": []}, variant)


def effective_key(field, actions):
    """In Combat, facing is used only to choose attack and healing masks."""
    rows = []
    for a in actions:
        if a.op == "deploy":
            offsets = field.case["units"][a.name]["skill"].get("range", ())
            heal = field.bits(footprint(a.pos, a.facing, offsets))
            attack = field.areas[a.name, a.pos, a.facing]
            rows.append((a.f, a.op, a.name, a.pos, attack, heal))
        else:
            rows.append(tuple(a))
    return tuple(rows)


def clean(row):
    return row["win"] and row["loss"] == 0


def flags(row):
    results = row["results"]
    central = results["base"]
    stable = all(clean(r) for r in results.values())
    return dict(win=central["win"], clean=clean(central), stable=stable,
                stable_except_early=all(clean(r) for k, r in results.items() if k != "early4"),
                stable_no_death=stable and not any(r["deaths"] for r in results.values()),
                stable_two_or_fewer=stable and len(row["actions"]) <= 2,
                early_invalid=results["early4"]["reason"] == "invalid")


def count(rows):
    return dict(n=len(rows), **{k:sum(r[k] for r in rows) for k in rows[0]})


def readlog(path):
    return [json.loads(s) for s in path.read_text(encoding="utf8").splitlines()]


def controls(study, out):
    check(FIRST)
    repeat(study)
    out.mkdir(parents=True, exist_ok=False)
    b = Field()
    blind = Unfocused(b)
    variants = worlds(b)
    groups = {"greedy": [], "random": [], "local": [], "unfocused": []}
    for row in load(FIRST/"comparison.json")["rows"]:
        path = study / f"{row['method']}-{row['seed']}.jsonl"
        groups[row["method"]].append((row, path))

    for seed in SEEDS:
        path = out / f"unfocused-{seed}.jsonl"
        with path.open("x", encoding="utf8") as stream:
            row = run_one("local", seed, BUDGET, blind, variants, stream)
        row["method"] = "unfocused"
        # Match the JSON logs' list representation for coordinates and rank.
        groups["unfocused"].append((json.loads(json.dumps(row)), path))
        print(row["method"], seed, row["stable"], row["best"]["plan"], flush=True)

    # Score existing plans without changing their timing, rank, or which one was used.
    m, notes = load(AFTER/"measurement.json"), load(AFTER/"landmarks.json")
    fit = calibrate(b, as_recorded(b, m), notes)
    mode = Mode(True, True, True, True)
    post = adjusted(b, notes, fit, mode, enemy_factor=fit["hp_ratio"],
                    box_factor=fit["hp_ratio"] * b.case["enemy_hp_factor"])
    known = {v["plan"]:v["scaled"] for v in load(AFTER/"diagnosis.json")["rechecks"]}
    cache, scores, reports = {}, {}, {}
    start = perf_counter()
    with (out/"rescore.jsonl").open("x", encoding="utf8") as stream:
        for method, group in groups.items():
            by_plan, by_mask, by_seed = {}, {}, []
            for summary, path in group:
                rows = readlog(path)
                require(len(rows) == summary["proposals"] == len({r["plan"] for r in rows}), "budget")
                require(sum(flags(r)["stable"] for r in rows) == summary["stable"], "count")
                require(max(rows, key=lambda r:r["rank"]) == summary["best"], "winner")
                detail = []
                for row in rows:
                    plan = row["plan"]
                    acts = tuple(map(as_action, row["actions"]))
                    require(signature(acts)==plan, "signature")
                    key = effective_key(b, acts)
                    prior = scores.setdefault(key, row["results"])
                    require(prior == row["results"], "inequivalent rotation")
                    if plan not in cache:
                        res = DiagnosticCombat(post, acts, fit, mode, detailed=False).run()
                        cache[plan] = compact(res)
                        print(json.dumps({"plan":plan,"scaled":cache[plan]}, separators=(",", ":")),file=stream)
                    alt = cache[plan]
                    if plan in known:
                        require(known[plan] == alt, "diagnostic drift")
                    item = flags(row)
                    item.update(scaled_win=alt["win"], scaled_clean=clean(alt),
                                scaled_no_death=clean(alt) and not alt["deaths"],
                                scaled_timeout=alt["reason"]=="timeout",
                                scaled_invalid=alt["reason"]=="invalid",
                                stable_scaled_clean=item["stable"] and clean(alt))
                    require(by_plan.setdefault(plan,item) == item, "nondeterminism")
                    require(by_mask.setdefault(key,item) == item, "mask mismatch")
                    detail.append(item)
                best = summary["best"]
                idx = best["i"]
                by_seed.append(dict(seed=summary["seed"], log_hash=digest(path), seconds=summary["seconds"],
                                    first_win=summary["first_win"], first_stable=summary["first_stable"],
                                    best_i=idx, best_id=best["plan"], actions=len(best["actions"]),
                                    best_base=best["results"]["base"], best_scaled=cache[best["plan"]],
                                    tally=count(detail)))
            reports[method] = dict(by_seed=by_seed, by_plan=count(list(by_plan.values())),
                                   by_mask=count(list(by_mask.values())))
            print(method, reports[method]["by_mask"], flush=True)
    return dict(run_id=b.case["run_id"], battle_id=b.case["battle_id"],
                phase="retrospective only", budget=BUDGET, seeds=SEEDS,
                simulations_per_arm=BUDGET*len(SEEDS)*len(variants),
                scaled_distinct=len(cache), scaled_seconds=round(perf_counter()-start, 3),
                scaled_hash=digest(out/"rescore.jsonl"), arms=reports)


def normalized(report):
    return json.loads(json.dumps(report), object_hook=lambda d:{
        k:v for k,v in d.items() if k not in ("seconds", "scaled_seconds")})


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("study", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--compare", type=Path)
    a = p.parse_args()
    result = controls(a.study, a.out)
    write(a.out/"controls.json", result)
    if a.compare:
        require(normalized(result)==normalized(load(a.compare)), "different control experiment")
        print("same logs, arm counts and post-battle scores")
