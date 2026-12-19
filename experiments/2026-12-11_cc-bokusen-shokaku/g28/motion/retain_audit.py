"""Paired Mantra retention sensitivity. Offline only, no replay seed selection."""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, "g28/ranged")
import flight_study as f
from modes import configure


class Retention:
    def __init__(self, battle, seed):
        self.battle = battle
        self.rng = random.Random(seed)
        self.draws = []

    def random(self):
        actor = self.battle.units[f.battle.MANTRA]
        probability = actor["p"]["retain"]
        value = self.rng.random()
        self.draws.append((self.battle.t, probability, value < probability))
        return value


def trial(cls, plan, obs, until, seed):
    sim = cls(plan, False)
    sim.rng = roll = Retention(sim, seed)
    result = sim.run(until, sorted(t for t in obs if t <= until), 30)
    end = min([until]+[x["t"] for x in result["errors"]])
    log = [x for x in result["log"] if x["t"] < end]
    draws = iter(roll.draws)
    cancel = []
    pending = next(draws, None)
    for event in log:
        if event["event"] == "cancel" and pending and event["t"] == pending[0]:
            cancel.append([event["id"], *pending])
            pending = next(draws, None)
    if pending and pending[0] < end:
        raise ValueError("unexpected random draw outside Mantra cancellation")
    return dict(seed=seed, errors=result["errors"][:1], cancels=cancel,
                blocks=[[x["id"], x["t"], x["name"]] for x in log if x["event"] == "block"],
                kills=[[x["id"], x["t"]] for x in log if x["event"] == "kill"],
                hud=[[x["t"], obs[x["t"]], x["kills"], x["dp"]] for x in result["frames"]
                     if x["t"] in obs and x["t"] < end])


def run(key, mode, until, count):
    if count < 1 or until <= 0:
        raise ValueError("positive duration and sample count required")
    matches = [(path, k, obs) for path in f.PANELS.values()
               for k, obs in f.ev.observations(path).items() if k.startswith(key)]
    if len(matches) != 1:
        raise ValueError((key, len(matches)))
    path, name, obs = matches[0]
    plan = f.plan_for(path, name)
    cls = configure(type("Trial", (f.Base,), {"trace_motion": True}), mode)
    return dict(chart=name, mode=mode, until=until,
                samples=[trial(cls, plan, obs, until, i) for i in range(count)])


if __name__ == "__main__":
    output, key, mode, until, count = sys.argv[1:]
    data = run(key, mode, float(until), int(count))
    Path(output).write_text(json.dumps(data, ensure_ascii=False), "utf8")
