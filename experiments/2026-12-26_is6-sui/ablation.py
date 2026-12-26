"""Post-hoc controlled changes. Never fed back into the first search."""
from __future__ import annotations

from argparse import ArgumentParser
from dataclasses import replace
from pathlib import Path
from itertools import product
from statistics import median

from combat import Combat, as_action
from diagnose import AFTER, FIRST, DiagnosticCombat, Mode, adjusted, as_recorded, calibrate
from extract import load, require, write
from field import DIRECTIONS, Field, frames
from search import Draft, Pick, Pool
from study import compact, shift, worlds


def alternatives(b, pair):
    """Keep other placements fixed on omission. Recompute DP times only when noted."""
    require(len(pair)==2 and all(a.op=="deploy" for a in pair), "need a pair of deployments")
    pool = Pool(b)
    slack = pair[0].f - frames((b.case["units"][pair[0].name]["cost"] - b.case["start"]["cost"])*b.case["dp_s"])
    def reprice(order):
        return pool.build(Draft(tuple(Pick(a.name,a.pos,a.facing) for a in order), slack=slack))
    require(reprice(pair)==pair, "unexplained timing change")
    yield "chosen", pair
    yield "reverse_affordable", reprice(pair[::-1])
    for i in (0, 1):
        yield f"only_{i+1}", (pair[i],)
        earlier = reprice((pair[i],))
        if earlier != (pair[i],):
            yield f"only_{i+1}_affordable", earlier
        for facing in DIRECTIONS:
            if facing != pair[i].facing:
                alt = list(pair)
                alt[i] = pair[i]._replace(facing=facing)
                yield f"rotate_{i+1}_{facing}", tuple(alt)
    # One square at a time, same operator, facing, deployment sequence and time.
    for i, a in enumerate(pair):
        for pos in b.legal[b.case["units"][a.name]["position"]]:
            if abs(pos[0]-a.pos[0])+abs(pos[1]-a.pos[1])==1 and pos != pair[1-i].pos:
                alt = list(pair)
                alt[i] = a._replace(pos=pos)
                yield f"move_{i+1}_{pos[0]}_{pos[1]}", tuple(alt)


def outcome(res):
    return {**compact(res), "first_leak": next(iter(res["leaks"]),None),
            "first_death": next(iter(res["deaths"]),None), "remaining":res["left"],
            "pending_ids":res["pending"],"errors":res["errors"],"min_hp":res["min_hp"],
            "shots": res["shots"]}


def analyze():
    b = Field()
    notes = load(AFTER/"landmarks.json")
    pair = tuple(map(as_action, load(FIRST/"winner.json")["best"]["actions"]))
    actual = as_recorded(b,load(AFTER/"measurement.json"))
    mode = Mode(True,True,True,True)
    fit = calibrate(b,actual,notes)
    scale = fit["hp_ratio"]
    options = dict(enemy_factor=scale, box_factor=scale*b.case["enemy_hp_factor"])
    revised = adjusted(b,notes,fit,mode,**options)
    cases = worlds(b)
    rows = []
    for label, actions in alternatives(b,pair):
        results = {name:Combat(board,shift(actions,delta,b.case["start"]["pause_F_est"]),detailed=False).run()
                   for name,board,delta in cases}
        r = DiagnosticCombat(revised,actions,fit,mode).run()
        rows.append(dict(label=label,actions=[a.as_dict() for a in actions], base=outcome(results["base"]),
                         first_variant_losses={name:v["loss"] if v["win"] else v["reason"]
                                               for name,v in results.items()}, scaled=outcome(r),
                         reflections=sum(e["event"]=="reflection" for e in r["trace"]),
                         heals=sum(e["event"]=="heal" for e in r["trace"])))
    # No selection. Full Cartesian product, including the less favorable options.
    stress = []
    for contact, health, reflect in product((.4,.5,.55,.6),(.75,.8,.85,1.),(.2,.4)):
        b2 = Field(b.case, replace(b.rules,contact=contact))
        fit2 = calibrate(b2,actual,notes)
        field = adjusted(b2,notes,fit2,mode,enemy_factor=health,
                         box_factor=health*b.case["enemy_hp_factor"],reflect=reflect)
        r = DiagnosticCombat(field,actual,fit2,mode,detailed=False).run()
        stress.append(dict(contact=contact, hp=health, reflect=reflect, result=compact(r)))
    return dict(run_id=b.case["run_id"],battle_id=b.case["battle_id"],comparisons=rows,stress=stress)


if __name__ == "__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    args=p.parse_args()
    report=analyze()
    for a in report["comparisons"]:
        print(a["label"],[f'{a[k]["reason"]} {a[k]["loss"]} {a[k]["deaths"]}' for k in ("base","scaled")],
              a["reflections"],a["heals"])
    worlds2=report["stress"]
    print("stress",sum(v["result"]["win"] for v in worlds2),"/",len(worlds2),
          "median loss",median(v["result"]["loss"] for v in worlds2))
    if args.out:
        require(not args.out.exists(),"will not overwrite")
        write(args.out,report)
