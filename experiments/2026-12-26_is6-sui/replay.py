"""Offline chart/1 export, replay via the shared SimOps and controlled comparisons."""
from __future__ import annotations

from argparse import ArgumentParser
from copy import deepcopy
import json
from pathlib import Path
import sys

from combat import Combat, as_action, price
from extract import HERE, load, require, write
from field import Field, FPS, Rules, frames
from study import compact, evaluate, shift, signature, worlds

sys.path.insert(0, str(HERE.parents[1] / "scripts"))
from chart import load_chart
from chart_ops import run_chart
from chart_sim import SimOps


def export_chart(case, actions):
    units, deployed = case["units"], {}
    steps = []
    for i, a in enumerate(actions):
        step = a.as_dict()
        step["id"] = f"step{i+1}"
        step["at"] = round(step.pop("f") / FPS, 7)
        if a.op == "deploy":
            step["pos"] = list(a.pos)
            cost = price(units[a.name], deployed.get(a.name, 0))
            step["when"] = [f"dp>={cost}"]
            deployed[a.name] = deployed.get(a.name, 0)+1
        if a.op == "skill":
            step["when"] = [f"ready({a.name})"]
        if "when" in step:
            step["by"] = step["at"] + 2
        steps.append(step)
    squad = {n: ({"skill": u["skill"]["slot"]} if u["skill"] else {}) for n, u in units.items()}
    return dict(format="chart/1", stage=case["stage"],
                note=f'{case["run_id"]}/{case["battle_id"]}  初回案、時刻は戦闘開始基準。盤面・端末指定は別ファイル。',
                squad=squad, steps=steps)


def from_events(events):
    return tuple(as_action(dict(row, f=frames(row["t"]))) for row in events)


def play(field, path):
    """Read the file back. No access to the proposal sequence while running the chart."""
    return execute(field, load_chart(load(path)))


def execute(field, chart):
    require(chart.stage == field.case["stage"], "wrong chart stage")
    expected = {n: u["skill"]["slot"] for n, u in field.case["units"].items() if u["skill"]}
    require(set(chart.squad) == set(field.case["units"]), "hand mismatch")

    def simulate(plan, *, until, samples, hz):
        require(plan["loadout"] == expected, "skill mismatch")
        require(hz == FPS, "wrong clock")
        actions = from_events(plan["events"])
        return Combat(field, actions, detailed=False, samples=map(frames, samples)).run(until)

    ops = SimOps(simulate, chart, until=240)
    result = run_chart(chart, ops)
    require(result["status"] == "done", str(result))
    actions = from_events(ops.plan["events"])
    return result, actions


def verify(field, path, best):
    execution, actions = play(field, path)
    require(actions == tuple(map(as_action, best["actions"])), "chart changed actions or times")
    require(signature(actions) == best["plan"], "plan checksum mismatch")
    outcomes, rank = evaluate(worlds(field), actions)
    metrics = {k: compact(r) for k, r in outcomes.items()}
    require(metrics == best["results"] and list(rank) == best["rank"], "mismatch with search")
    return dict(execution=execution, signature=signature(actions), results=metrics, rank=rank), actions


def sample_result(field, actions, stride=FPS):
    result = Combat(field, actions, samples=range(0, 240*FPS+1, stride)).run()
    events = ("wave", "spawn", "deploy", "remove", "block", "kill", "leak", "object_down", "skill")
    timeline = [e for e in result["trace"] if e["event"] in events]
    return dict(summary=compact(result), peaks=result["peaks"], min_hp=result["min_hp"],
                shots=result["shots"], timeline=timeline, resolved=result["resolved"],
                seconds=[dict(F=frames(s["t"]), dp=round(s["dp"], 3), life=s["life"],
                              kills=s["kills"], slots=s["slots"],
                              units={n: round(u["hp"]) for n, u in s["units"].items()},
                              live=list(s["enemies"])) for s in result["frames"]])


def one_condition(field, actions):
    r = Combat(field, actions, detailed=False).run()
    return dict(**compact(r), first_leak=next(iter(r["leaks"]), None),
                first_death=next(iter(r["deaths"]), None), errors=r["errors"])


def jitter(field, actions):
    # Perturb the time of the actual input (no automatic rescue by a DP guard).
    results = []
    for i in range(len(actions)):
        for n in (-10, -7, -6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6, 7, 10, 15, 30, 60):
            plan = shift(actions, n, field.case["start"]["pause_F_est"], i)
            if any(a.f > b.f for a, b in zip(plan, plan[1:])):
                continue
            results.append(dict(step=i+1, delta=n, **one_condition(field, plan)))
    return results


def guarded(field, actions):
    """Test a shifted request to the chart engine, with its real DP and SP guards."""
    checks = []
    for delta in (-7, -4, 0, 4, 7):
        raw = shift(actions, delta, field.case["start"]["pause_F_est"])
        result, committed = execute(field, load_chart(export_chart(field.case, raw)))
        checks.append(dict(delta=delta, requested=[a.f for a in raw], actual=[a.f for a in committed],
                           status=result["status"], **one_condition(field, committed)))
    return checks


def sensitivities(field, actions):
    """Held out of selection. Stress bounds, not new trials on the device."""
    conditions = {
        "nominal": {},
        "no_summon": dict(summon_period=0),
        "no_aura": dict(statue=False),
        "frequent": dict(summon_period=15),
        "no_fences": dict(fences=False),
        "no_static_target": dict(target_statics=False),
        "no_caster_bonus": dict(caster_buff=False),
        "extra_lag": dict(hit_delay=.7, reach=.02, sp_lock=2, splash=.5),
        "fast": dict(speed_scale=2),
        "slow": dict(speed_scale=.75),
        "no_coin": dict(enemy_hp_scale=1/field.case["enemy_hp_factor"]),
        "critical": dict(crit_seed=23),
        "iron_box_bound": dict(reflect=.4),
        "joint_bound": dict(reflect=.4, hit_delay=.7, speed_scale=2, caster_buff=False,
                            summon_period=15, enemy_hp_scale=1.25, sp_lock=1.5, fences=False),
    }
    results = {}
    for name, options in conditions.items():
        c = deepcopy(field.case)
        if options.get("reflect"):
            for box in c["boxes"]:
                box["hp"] = 20000
        f = Field(c, Rules(**options))
        results[name] = dict(options=options, box_hp=c["boxes"][0]["hp"], **one_condition(f, actions))
    return results


def divergence(field, greedy, proposal):
    i = 0
    while i < min(len(greedy), len(proposal)) and greedy[i] == proposal[i]:
        i += 1
    t = min(a[i].f for a in (greedy, proposal) if i < len(a))
    pre = Combat(field, greedy[:i], samples=[t], detailed=False).run(until=t/FPS)
    result = dict(common=[a.as_dict() for a in greedy[:i]], F=t, before=pre["frames"][-1])
    for name, plan in (("greedy", greedy), ("chosen", proposal)):
        def one(actions):
            r = Combat(field, actions).run()
            return dict(summary=compact(r), resolved=r["resolved"], left=r["left"], pending=r["pending"],
                        deaths=r["deaths"], first_hits=[next((e for e in r["trace"] if e["event"] == "hit"
                                                             and e["id"] == sp.serial), None)
                                                       for sp in field.spawns])
        result[name] = dict(next=plan[i].as_dict() if i < len(plan) else None,
                            next_only=one(plan[:i+1]), full=one(plan))
    return result


def analyze(src, out):
    b = Field()
    require(load(src/"input.json") == b.case, "normalized inputs changed after search")
    best = load(src/"winner.json")
    summary = load(src/"summary.json")
    require(best == max(summary["rows"], key=lambda r: r["best"]["rank"]), "wrong winner")
    out.mkdir(parents=True, exist_ok=False)
    path = out / "best.chart.json"
    write(path, export_chart(b.case, tuple(map(as_action, best["best"]["actions"]))))
    replay, plan = verify(b, path, best["best"])
    write(out/"winner.json", best)
    write(out/"replay.json", replay)
    write(out/"prediction.json", sample_result(b, plan))
    write(out/"jitter.json", jitter(b, plan))
    write(out/"sensitivity.json", sensitivities(b, plan))
    greedy = tuple(map(as_action, summary["rows"][0]["best"]["actions"]))
    write(out/"divergence.json", divergence(b, greedy, plan))
    write(out/"greedy.chart.json", export_chart(b.case, greedy))
    verify(b, out/"greedy.chart.json", summary["rows"][0]["best"])
    write(out/"guarded.json", dict(greedy=guarded(b, greedy), chosen=guarded(b, plan)))
    print("verified", replay["signature"], replay["results"]["base"])


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--study", type=Path)
    p.add_argument("--out", type=Path, default=HERE/"first")
    args = p.parse_args()
    if args.study:
        analyze(args.study, args.out)
    else:
        b = Field()
        expected = load(args.out/"winner.json")["best"]
        replay, actions = verify(b, args.out/"best.chart.json", expected)
        prediction = sample_result(b, actions)
        require(json.loads(json.dumps(prediction)) == load(args.out/"prediction.json"), "timeline drift")
        print("verified", replay["signature"], replay["results"]["base"])


if __name__ == "__main__":
    main()
