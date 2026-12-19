"""Convert the Japanese panel transcript and replay the fixed 84 seeds offline."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
from statistics import median

from v2_sim import LOADOUT, KAL, CHIL, WANG, BAG, INES, E, plan, simulate, judge
from battle import BANNED, DATA, DIRECTIONS, TILES

SOURCE = Path("../../tmp/cc/v2_ops.json")
SEEDS = range(108524, 108608)
TOTAL = len(DATA["spawns"])
# pv2/episodes.csv, panels 19, 27, 29, 31–34, 37, 38, 40, REF2_920.md,
# and frames at 125.90 / 730.30 video seconds (42.5 / 355.2 battle seconds).
REFERENCE = {28.2: 2, 39: 2, 42.5: 4, 44.6: 5, 52.9: 7, 57.1: 9, 59.8: 9,
             63: 10, 76.2: 11, 98.6: 11, 101.3: 12, 252: 31, 288: 49, 355.2: 57}
DEVICES = {"碁石": "Stone", "書刀": "Knife", "山字": "Highland", "山": "Highland",
           "財": "Fortune", "兵": "Camp", "指揮センター": "Center"}
REMOVE = {"碁石": "RemoveStone", "指揮センター": "ResetCenter", "彷徨の檻": "ReleaseCage"}
ALIASES = {"ケルシー": KAL, "ケルシー・エスペランタ": KAL, "エスペランタ": KAL,
           "戦術点": "指揮センター", "財字": "財", "棋子": "碁石"}


def convert_ops(rows):
    """Preserve order within a pause. Passive effects are observations, not inputs."""
    if not isinstance(rows, list) or not rows:
        raise ValueError("expected a non-empty array of operations")
    events, observations = [], []
    previous = 0
    for i, row in enumerate(rows, 1):
        try:
            t, op, name = row["t"], row["op"], row["name"]
            if type(t) not in (int, float) or not isfinite(t) or t < previous:
                raise ValueError("invalid or decreasing battle time")
            previous = t
            name = ALIASES.get(name, name)
            if ((op == "skill" and name in (CHIL, WANG, BAG, INES))
                    or name in ("自動碁石", "碁石（自動）", "碁石(自動)")
                    or (name == "碁石" and (row.get("auto") or op == "auto"))):
                observations.append(i)
                continue
            a = dict(t=t, op=op)
            if name in DEVICES or name in REMOVE:
                value = (REMOVE if op == "retreat" else DEVICES)[name]
                if op not in ("deploy", "device", "retreat"):
                    raise ValueError("invalid device operation")
                a.update(op="device", value=value)
            elif name in LOADOUT:
                a.update(name=name)
                if op in ("skill", "stop"):
                    a.update(op="skill", slot=LOADOUT[name])
                    if op == "stop":
                        if name != KAL:
                            raise ValueError("only Esperanta S2 can be stopped")
                        a["stop"] = True
                elif op == "deploy":
                    if row.get("facing") not in DIRECTIONS:
                        raise ValueError("missing or invalid facing")
                    a["facing"] = row["facing"]
                elif op != "retreat":
                    raise ValueError("invalid operator action")
            else:
                raise ValueError(f"unknown name {name!r}")
            if a["op"] in ("device", "deploy"):
                pos = row["pos"]
                if (not isinstance(pos, list) or len(pos) != 2 or
                        not all(type(x) is int and 0 <= x < n for x, n in zip(pos, (10, 6)))):
                    raise ValueError("invalid tile")
                a["pos"] = pos.copy()
            events.append(a)
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"operation {i} {row!r}: {error}") from error
    if not events:
        raise ValueError("transcript has no manual actions")
    return plan(events), observations


def tile_warnings(p, observations):
    """Flag even late transcription errors without suppressing the raw replay."""
    warnings = []
    index = 0
    skipped = set(observations)
    for a in p["events"]:
        index += 1
        while index in skipped:
            index += 1
        if a["op"] == "deploy" or a.get("value") == "Stone":
            pos = tuple(a["pos"])
            if pos in BANNED or TILES.get(pos, {}).get("buildableType", "NONE") == "NONE":
                warnings.append(dict(row=index, t=a["t"], pos=pos, name=a.get("name", "碁石")))
    return warnings


def result(b):
    times = [e["t"] for e in b.log if e["event"] == "kill" and e["id"] < TOTAL]
    assert len(times) == b.kills
    tile = tuple(b.errors[0]["action"].get("pos", ())) if b.errors else ()
    blocker = next((u["name"] for u in b.units.values() if u["pos"] == tile), None)
    if tile in b.stones:
        blocker = "碁石"
    return dict(seed=b.plan["seed"], t=b.t, kills=b.kills, dp=b.dp, win=judge(b),
                changes=[e for e in b.log if e["event"] == "route_change"],
                blocker=blocker, upper_kill=next((e["t"] for e in b.log
                    if e["event"] == "kill" and e["id"] == 8), None),
                leak=next(iter(b.leaks), None), error=next(iter(b.errors), None),
                picks=[[e["t"], e["amount"]] for e in b.log if e["event"] == "pick"],
                waits=sum(e["event"] == "wait" for e in b.log),
                skipped=sum(e["event"] == "skip" for e in b.log),
                pace={str(t): sum(x <= t for x in times) for t in REFERENCE
                      if t <= b.t or judge(b)})


def trial(args):
    p, seed = args
    return result(simulate(p, seed))


def spread(values):
    return dict(n=len(values), min=min(values), median=median(values), max=max(values)) if values else dict(n=0)


def summary(rows):
    wins = sum(r["win"] for r in rows)
    leaks, errors = Counter(), Counter()
    for row in rows:
        if row["leak"]:
            leak = row["leak"]
            kind = "追加" if leak["id"] >= TOTAL else "予定"
            leaks[f"{kind} {leak['name']} #{leak['id']}"] += 1
        if row["error"]:
            err = row["error"]
            a = err["action"]
            errors[f"{a.get('name', a.get('value'))} {a['op']} {err['reason']}"] += 1
    return dict(trials=len(rows), wins=wins, win_rate=wins / len(rows),
                seconds=spread([r["t"] for r in rows]), kills=spread([r["kills"] for r in rows]),
                leaks=dict(leaks.most_common()), errors=dict(errors.most_common()),
                timeouts=sum(not (r["win"] or r["leak"] or r["error"]) for r in rows),
                pace={str(t): dict(reference=k, **spread([r["pace"][str(t)] for r in rows
                                                        if str(t) in r["pace"]]))
                      for t, k in REFERENCE.items()})


def wave_two(p, *, early_refund=False, hold=False, save_dp=False, early_bind=False,
             texas_safe=False):
    """Apply optional player inputs only to the checked second reference."""
    def event(t, name, op):
        match, = [a for a in p["events"] if a["t"] == t and a.get("name") == name
                  and a["op"] == op]
        return match

    if texas_safe:
        event(246.5, "テキサス", "deploy")["pos"] = [5, 0]
        event(247.5, "テキサス", "skill")["t"] = 248.6
        event(248.3, "テキサス", "retreat")["t"] = 249.4
    if early_refund:
        event(179.7, "サイラッハ", "retreat")["t"] = 179.4
        event(179.7, "チルチャック", "deploy")["t"] = 179.9
    if early_bind:
        event(229.3, "イーサン", "skill")["t"] = 219.0
        p["events"].sort(key=lambda a: a["t"])
    if hold:
        event(142.6, "イーサン", "deploy").update(pos=[3, 0], facing="right")
        stone = event(149.0, None, "device")
        if stone.get("value") != "Stone" or stone["pos"] != [3, 0]:
            raise ValueError("expected stone at (3,0)")
        p["events"].remove(stone)
    if save_dp:
        for t, value in ((175.1, "Stone"), (177.5, "RemoveStone")):
            action = event(t, None, "device")
            if action.get("value") != value or action["pos"] != [8, 0]:
                raise ValueError("expected second stone cycle at (8,0)")
            p["events"].remove(action)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", type=Path, default=SOURCE)
    parser.add_argument("--output", type=Path, default=Path("v2_results.json"))
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--dp-bind", action="store_true", help="Ethan S2 at 164.5 if DP <= 16 at 163.6")
    parser.add_argument("--live-costs", action=argparse.BooleanOptionalAction, default=True,
                        help="use the v2seg1y2 deployment costs (disable for reference video)")
    parser.add_argument("--ground-first", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--gate-first", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--early-refund", action="store_true", help="retreat at 179.4, redeploy at 179.9")
    parser.add_argument("--hold", action="store_true", help="Ethan (3,0) right, omit 149 stone")
    parser.add_argument("--save-dp", action="store_true", help="omit second (8,0) stone and removal")
    parser.add_argument("--early-bind", action="store_true", help="second Ethan S2 at 219.0")
    parser.add_argument("--texas-safe", action="store_true", help="Texas (5,0) left at 246.5, S2 at 248.6")
    parser.add_argument("--cage-over-auto", action="store_true",
                        help="test cage creation replacing a prior Wang talent projectile")
    parser.add_argument("--cage-route", type=int, choices=(0, 1, 2), default=0,
                        help="1 shift blocked 118.1 stone, 2 also release cage before Ethan")
    parser.add_argument("--bag-start", action=argparse.BooleanOptionalAction, default=True,
                        help="test Bagpipe S2 first swing 1.2 s after placement (video 122.4 s)")
    parser.add_argument("--fish-fit", action=argparse.BooleanOptionalAction, default=True,
                        help="test the observed first fish path (no previous-tile penalty, +1.1s first hop)")
    args = parser.parse_args()
    if args.source.resolve() == args.output.resolve() or args.jobs < 1:
        parser.error("choose a separate output file and a positive worker count")
    raw = args.source.read_bytes()
    transcript = json.loads(raw.decode("utf-8-sig"))
    p, observations = convert_ops(transcript)
    warnings = tile_warnings(p, observations)
    wave_two(p, early_refund=args.early_refund, hold=args.hold, save_dp=args.save_dp,
             early_bind=args.early_bind, texas_safe=args.texas_safe)
    p["model"]["ground_first"] = args.ground_first
    p["model"]["live_costs"] = args.live_costs
    p["model"]["cage_over_auto"] = args.cage_over_auto
    p["model"].update(gate_first=args.gate_first, cage_route=args.cage_route)
    if args.bag_start:
        p["model"]["bag_start"] = 1.2
    if args.fish_fit:
        # With a 30F soldier entry the first dive is near 43.9 in v2_checked.
        # The first visible hop spans 48.7–49.2. Apply a common offset to all fish.
        p["stage"] = dict(previous_tie=False, entry_delay=1.1)
    if args.dp_bind:
        if not any(a["t"] == 163.7 and a.get("name") == E and a["op"] == "skill"
                   for a in p["events"]) or any(163.7 < a["t"] <= 164.5 for a in p["events"]):
            parser.error("--dp-bind requires the 163.7 Ethan skill and a free delay window")
        p["model"]["dp_bind"] = True
    batch = [(p, seed) for seed in SEEDS]
    if args.jobs == 1:
        rows = list(map(trial, batch))
    else:
        with ProcessPoolExecutor(args.jobs) as pool:
            rows = list(pool.map(trial, batch))
    report = dict(source=str(args.source), sha256=sha256(raw).hexdigest(), tile_warnings=warnings,
                  observations=observations, low=[i for i, row in enumerate(transcript, 1)
                                                  if row.get("confidence") == "low"],
                  plan=p, summary=summary(rows), rows=rows)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+"\n",
                           encoding="utf-8")
    print(f"{len(p['events'])} actions through {p['events'][-1]['t']}s, {len(observations)} observations")
    if warnings:
        print("Unbuildable tiles in transcript rows", [w["row"] for w in warnings])
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
