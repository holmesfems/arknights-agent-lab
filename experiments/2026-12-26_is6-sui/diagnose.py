"""Post-battle diagnostics. Never used to produce or score the sealed proposals.

This is a retrospective of one recording, not a new independent test. The logged
actor names, timings and special items live in the observation file, not the solver.
"""
from __future__ import annotations

from argparse import ArgumentParser
from copy import deepcopy
from dataclasses import dataclass, replace
from pathlib import Path
from statistics import mean, median

from combat import Combat, as_action
from extract import HERE, load, require, write
from field import FPS, Field, damage, frames
from replay import play
from study import compact, signature

AFTER = HERE/"after"
FIRST = HERE/"first"


def as_recorded(field, measurements):
    _, planned = play(field, FIRST/"best.chart.json")
    commits = [r for r in measurements["clips"] if r.get("step")]
    require(len(planned) == len(commits), "unmatched operations")
    actual = []
    for i, (act, seen) in enumerate(zip(planned, commits), 1):
        require(act.op == "deploy" and seen["step"] == i and seen["action"] == "向き "+act.name, "input drift")
        require(seen["spent"] == field.case["units"][act.name]["cost"], "DP mismatch")
        require(seen["slots"] == field.case["start"]["slots"]-i, "slot mismatch")
        actual.append(act._replace(f=seen["committed_F"]))
    return tuple(actual)


def first_wounds(result):
    first = {}
    for e in result["trace"]:
        if e["event"] == "wound":
            first.setdefault(e["name"], e)
    return first


def calibrate(field, actual, notes):
    """Fit descriptive quantities to early video measurements. No solution inputs."""
    fit = notes["fit"]
    early = Combat(field, actual).run(until=fit["through_F"]/FPS)
    first = first_wounds(early)
    delays = {}
    for seen in notes["fences"]:
        expected = first[seen["name"]]
        enemy = field.spawns[expected["id"]]
        extra = seen["first_wound"]["F"]-expected["F"]
        delays.setdefault(enemy.key, []).append(extra)
    left = notes["fences"][0]
    large = next(e for e in early["trace"] if e["event"] == "wound" and e["name"] == left["name"]
                 and e["id"] != first[left["name"]]["id"])
    high = field.spawns[large["id"]].key
    low = field.spawns[first[left["name"]]["id"]].key
    delays[high] = [left["big_hits"][0] - large["F"]]
    # Difference of two physical hits cancels flat armor. Effective, not underlying, stats.
    ratio_large = median(fit["drop_widths"])/fit["reference_width"]
    ratio_small = (1-fit["pre_slam_width"]/fit["reference_width"])/fit["prior_small_hits"]
    enemy = field.case["enemies"]
    hp = (enemy[high]["atk"]-enemy[low]["atk"])/(ratio_large-ratio_small)
    armor = enemy[low]["atk"]-ratio_small*hp
    require(enemy[low]["atk"]-armor >= .05*enemy[low]["atk"], "minimum damage invalidates fit")
    caster = fit["caster"]
    first_hit = next(e for e in early["trace"] if e["event"]=="hit" and e["name"]==caster)
    lag = fit["first_landing_F"] - first_hit["F"]
    # One normal attack interval is the test increment. Do not tune on later kills.
    init = frames(field.case["units"][caster]["interval"])
    require(abs(init-lag) < 4, "opening lag no longer close to one attack interval")
    first_enemy = enemy[field.spawns[first_hit["id"]].key]
    predicted_hp = field.case["enemy_hp_factor"]*first_enemy["hp"]
    remaining = fit["first_bar"]["remaining"]
    scale = first_hit["amount"] / ((1-remaining)*predicted_hp)
    return dict(window_F=fit["through_F"], extra_contact_F={k:round(median(v)) for k,v in delays.items()},
                fence_hp=round(hp, 2), fence_armor=round(armor, 2),
                first_hit_damage=first_hit["amount"], nominal_hp=predicted_hp,
                estimated_ratio=round(scale, 4), hp_ratio=round(scale*20)/20,
                opening_difference_F=lag, opening_interval_F={caster:init})


@dataclass(frozen=True)
class Mode:
    contact: bool = False
    deployment: bool = False
    durability: bool = False
    box: bool = False


class DiagnosticCombat(Combat):
    """Three isolated adjustments plus one alternative object interpretation."""
    def __init__(self, field, actions, fit, mode, **kwargs):
        self.fit = fit
        self.mode = mode
        super().__init__(field, actions, **kwargs)
        self.enemy_key = {id(spec):key for key,spec in self.case["enemies"].items()}

    def contact(self, e):
        free = e.block is None
        super().contact(e)
        if self.mode.contact and free and e.block:
            e.hit += self.fit["extra_contact_F"].get(self.enemy_key[id(e.spec)], 0)

    def apply(self, action):
        super().apply(action)
        if not self.errors and self.mode.deployment and action.op=="deploy":
            self.units[action.name].ready_at += self.fit["opening_interval_F"].get(action.name, 0)

    def hit_object(self, pos, u, atk, kind):
        if not self.mode.box or pos == self.field.statue:
            return super().hit_object(pos, u, atk, kind)
        # Apply the tentative reflection to the identified box only.
        obj = self.static[pos][0]
        amount = damage(atk, kind, obj["armor"], obj["res"])
        self.box_hp[pos] -= amount
        if obj.get("reflect") and self.units.get(u.name) is u:
            u.hp -= amount * obj["reflect"]
            self.low[u.name] = min(self.low.get(u.name, u.hp), u.hp)
            self.log("reflection", name=u.name, hp=round(u.hp, 2))
            if u.hp <= 0:
                self.remove(u, "death")
        if self.box_hp[pos] <= 0:
            self.log("object_down", pos=pos, by=u.name)

    def land(self, u, target, atk, kind, effect):
        # Explosions can clip a gourd without selecting it as the main target.
        if self.mode.box and effect=="ignition" and target in self.live:
            p = self.live[target].point
            for pos, hp in self.box_hp.items():
                if hp > 0 and (p.x-pos[0])**2 + (p.y-pos[1])**2 <= self.rules.splash**2:
                    self.hit_object(pos, u, atk*u.spec["skill"]["params"]["atk_scale"], kind)
        super().land(u, target, atk, kind, effect)


def adjusted(field, notes, fit, mode, box_factor=1, reflect=None, enemy_factor=None):
    case = deepcopy(field.case)
    if mode.durability:
        for f in case["fences"]:
            f.update(hp=fit["fence_hp"], armor=fit["fence_armor"])
    if mode.box:
        seen = notes["other_observations"]["box"]
        box = next(b for b in case["boxes"] if b["pos"] == seen["tile"])
        box.update(id=seen["hypothesis"], armor=seen["armor"], res=seen["res"],
                   hp=seen["max_hp"]*box_factor, reflect=seen["talent_scale"] if reflect is None else reflect)
    rules = field.rules if enemy_factor is None else replace(field.rules, enemy_hp_scale=enemy_factor)
    return Field(case, rules)


def milestone_F(result, measurement):
    """Count only the 17 enemies in the normalized wave script in the HUD projection.

    Conditional summons still attack, block, take damage and must be resolved for a win.
    Count transitions are observational, not guaranteed enemy identifiers.
    """
    ticks = [e["F"] for e in result["resolved"] if e["route"] >= 0]
    return [{"count":v["kills"], "seen":v["F"],
             "model":ticks[v["kills"]-1] if len(ticks)>=v["kills"] else None}
            for v in measurement["count_changes"]]


def metrics(result, measurement, notes):
    a = milestone_F(result, measurement)
    def error(items):
        if not items or any(r["model"] is None for r in items):
            return None
        return round(mean(abs(r["model"]-r["seen"]) for r in items), 2)
    after = [r for r in a if r["seen"]>notes["fit"]["through_F"]]
    first = first_wounds(result)
    gone = {e["name"]:e["F"] for e in result["trace"] if e["event"]=="remove"}
    fences = {f["name"]:dict(initial_hit=first.get(f["name"],{}).get("F"), gone=gone.get(f["name"]))
              for f in notes["fences"]}
    return dict(result=compact(result), hud=a, mean_abs_F=error(a), later_mean_abs_F=error(after),
                fences=fences, first_reflection=next((e for e in result["trace"] if e["event"]=="reflection"), None),
                object_down=[e for e in result["trace"] if e["event"]=="object_down"],
                first_landing=next((e for e in result["trace"] if e["event"]=="hit"), None),
                min_hp=result["min_hp"], leaks=result["leaks"], deaths=result["deaths"])


def run(measurement=None, notes=None):
    m = measurement or load(AFTER/"measurement.json")
    notes = notes or load(AFTER/"landmarks.json")
    b = Field()
    for key in ("run_id","battle_id"):
        require(b.case[key] == m[key] == notes[key], "mixed runs")
    actual = as_recorded(b, m)
    fit = calibrate(b, actual, notes)
    all_changes = Mode(True, True, True, True)
    scaled = dict(enemy_factor=fit["hp_ratio"], box_factor=fit["hp_ratio"]*b.case["enemy_hp_factor"])
    variants = {
        "as_recorded": (Mode(), {}),
        "contact_only": (Mode(contact=True), {}),
        "opening_only": (Mode(deployment=True), {}),
        "fences_only": (Mode(durability=True), {}),
        "box_only": (Mode(box=True), {}),
        "timings": (Mode(contact=True, deployment=True), {}),
        "timings_fences": (Mode(True,True,True), {}),
        "combined": (all_changes, {}),
        "box_coin": (all_changes, dict(box_factor=b.case["enemy_hp_factor"])),
        "box_upper": (all_changes, dict(reflect=notes["other_observations"]["box"]["override_scale"])),
        "hp_only": (Mode(), dict(enemy_factor=fit["hp_ratio"])),
        "scaled": (all_changes, scaled),
        "scaled_upper": (all_changes, dict(**scaled, reflect=notes["other_observations"]["box"]["override_scale"])),
    }
    results = {}
    for label, (mode, options) in variants.items():
        field = adjusted(b, notes, fit, mode, **options)
        result = DiagnosticCombat(field, actual, fit, mode).run()
        if label == "as_recorded":
            require(result == Combat(b, actual).run(), "neutral diagnostics changed the original simulation")
        results[label] = metrics(result, m, notes)
    rows = load(FIRST/"comparison.json")["rows"]
    revised = adjusted(b, notes, fit, all_changes)
    conditional = adjusted(b, notes, fit, all_changes, **scaled)
    rechecks = []
    for row in rows:
        actions = tuple(map(as_action,row["best"]["actions"]))
        require(signature(actions)==row["best"]["plan"],"proposal drift")
        r = DiagnosticCombat(revised, actions, fit, all_changes).run()
        alt = DiagnosticCombat(conditional, actions, fit, all_changes).run()
        rechecks.append(dict(method=row["method"],seed=row["seed"],actions=len(actions),plan=signature(actions),
                             old=row["best"]["results"]["base"],revised=compact(r),failures=r["errors"],
                             scaled=compact(alt), scaled_errors=alt["errors"], scaled_deaths=alt["deaths"]))
    return dict(run_id=m["run_id"],battle_id=m["battle_id"],actions=[a.as_dict() for a in actual],
                fit=fit, variants=results, rechecks=rechecks)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    metrics_by_variant=run()
    for name, row in metrics_by_variant["variants"].items():
        print(name, row["mean_abs_F"],row["later_mean_abs_F"],row["result"]["F"],
              row["result"]["loss"],row["result"]["reason"])
    if args.out:
        require(not args.out.exists(),"use a fresh output path")
        write(args.out,metrics_by_variant)
