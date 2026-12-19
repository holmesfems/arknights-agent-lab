"""Offline R5 stone occupancy audit. Run from this experiment's directory."""
import json
import math
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent / "g28"))
import replay
import shoal

KEYS = ("closure center closure_s2 pipe withdraw_pipe ines ines_s2 wang trago "
        "stone reset_center stone2 stone3 stone4 trago_s3 stone5 stone6").split()


def audit(name, plan, until):
    original = replay.PeriodicBattle.device
    accepted = []

    def trace(battle, action):
        if action.get("value") != "Stone":
            return original(battle, action)
        x, y = action["pos"]
        ground = [tuple(e["pos"]) for e in battle.visible() if not e["air"]]
        nearest = min((math.dist(p, (x, y)) for p in ground), default=math.inf)
        same = any(math.floor(a + .5) == x and math.floor(b + .5) == y for a, b in ground)
        result = original(battle, action)
        accepted.append((battle.t, nearest, same))
        return result

    with patch.object(replay.PeriodicBattle, "device", trace):
        result = shoal.simulate(plan, until, hz=30)
    print(name, len(accepted), "first error", next(iter(result["errors"]), None))
    for t, d, same in accepted:
        if name.startswith("G3") or same or d <= .4:
            print(f"  {t:.2f}s d={d:.4f} radius04={d <= .4} same_tile={same}")
    return accepted


def main():
    replay.install()
    print("R5 radius", shoal.engine.MODEL["stone_occupancy"])
    for name in ("G3A02", "G3A03"):
        path = Path("../../tmp/cc/film") / name / "index.jsonl"
        if not path.exists():
            print(name, "missing local log")
            continue
        rows = [json.loads(line) for line in path.read_text("utf8").splitlines()]
        steps = [r for r in rows if r["id"] in KEYS]
        if [r["id"] for r in steps] != KEYS:
            raise ValueError(f"{name}: unexpected action order")
        plan = shoal.load("g28/plans/center.json")
        plan["events"] = plan["events"][:len(KEYS)]
        for action, row in zip(plan["events"], steps):
            action["t"] = row["game_t"]
        audit(name, plan, 45)

    # Report disagreements on the original trajectory. Never feed them back into R5.
    old = []
    split = json.loads(Path("g25_data/split.json").read_text("utf8"))
    for group in ("development", "validation", "holdout"):
        folder = Path("battle_plans" if group == "development" else "g25_data/" + group)
        for name in split[group]:
            if name == "H01":  # no recorded plan, documented in split.json
                continue
            plan = shoal.load(folder / (name + ".json"))
            old.extend(audit(name, plan, 210))
    print("Historical accepted", len(old), "radius04 rejects", sum(d <= .4 for _, d, _ in old),
          "same tile rejects", sum(s for _, _, s in old))


if __name__ == "__main__":
    main()
