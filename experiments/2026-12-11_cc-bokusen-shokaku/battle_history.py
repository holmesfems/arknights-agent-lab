"""Historical plans and out-of-sample evaluation. Never accesses a device."""
from pathlib import Path
import argparse
import json
from statistics import mean

from seven_stage import CACHE, read
from lab_history import SOURCES, convert

ROOT = Path(__file__).resolve().parent / "battle_plans"
TRIALS = {"water8": "water8", "seven23": "seven23", "D02": "mag-record",
          "E05": "fox-record", "A04": "A04"}
HOLDOUT = ("E05", "A04")
LABELS = (*TRIALS, "A", "B", "C", "D")
SPECIAL = {
    "center": ("Center", 2, 0), "reset_center": ("ResetCenter", 2, 0),
    "reset_center2": ("ResetCenter", 2, 0), "release_middle": ("ReleaseCage", 5, 3),
    "knife": ("Knife", 0, 4), "knife2": ("Knife", 0, 0),
    "mountain": ("Highland", 6, 0), "fortune": ("Fortune", 3, 1),
    "drone": ("Drone", 6, 0), "second_drone": ("Drone", 3, 1),
    "clone": ("Clone", 5, 2), "mag_copy": ("Copy", 5, 2),
    "remove_right": ("RemoveStone", 7, 0),
}
STONE = {
    (1420, 638): (9, 5), (1360, 425): (9, 3), (1375, 458): (9, 3),
    (1145, 401): (7, 2), (1145, 425): (7, 3), (762, 236): (3, 0),
    (1030, 294): (6, 1), (1033, 365): (6, 2), (742, 465): (3, 3),
    (1126, 212): (7, 0),
}


def device(step, t):
    k = step["id"]
    if k in SPECIAL:
        v, x, y = SPECIAL[k]
    else:
        v = "Stone"
        x, y = STONE[step["tx"], step["ty"]]
    cost = {"Stone": 2, "Drone": 3, "Knife": 20}.get(v, 0)
    e = dict(t=t, op="device", pos=[x, y], value=v, cost=cost)
    if v in ("Clone", "Copy"):
        e.update(facing=step["dir"])
    return e


def extract(label):
    """Optional rebuild from local machine logs. Never run during simulation."""
    old = TRIALS[label]
    key = SOURCES.get(old, old)
    if len(key) == 16:
        folder = CACHE / "seven/attempts" / key
        log, = folder.glob("1*.json")
        rows = read(log)["rows"]
    else:
        folder = CACHE / "film" / key
        rows = read(folder / "last_run.json")
    steps = {s["id"]: s for s in read(folder / "plan.json")["steps"]}
    if label == "E05":
        # Failed guard at a pause, no action until the resumed segment.
        first = rows.pop()
        assert first["id"] == "to_horse" and first["game_t"] == 107.29
        resume = CACHE / "film/E05b"
        steps.update({s["id"]: s for s in read(resume / "plan.json")["steps"]})
        offset = first["game_t"]
        for r in read(resume / "last_run.json"):
            if "gauge_s" in r:
                offset = 0
            rows.append(dict(r, game_t=round(r["game_t"] + offset, 3)))
    raw = convert("mag-record" if label == "A04" else old, rows, steps)
    # Discard DP anchors and the old fixture's scripted removal of a missing ally.
    ops = iter(e for e in raw["events"] if e["op"] != "anchor"
               and not e.get("source", "").startswith("absence"))
    actions = []
    for r in rows:
        if r.get("error"):
            break
        k, t = r["id"], r["game_t"]
        if r["op"] in ("device", "withdraw_token"):
            actions.append(device(steps[k], t))
        elif r["op"] in ("deploy", "skill", "retreat") and k != "copy":
            e = next(ops)
            assert e["op"] == r["op"] and e["t"] == t
            for annotation in ("source", "refund", "cooldown"):
                e.pop(annotation, None)
            actions.append(e)
    assert next(ops, None) is None
    actual = dict(observations=raw["observations"], end=rows[-1]["game_t"],
                  last_step=rows[-1]["id"], error=rows[-1].get("error"))
    return dict(contract=raw["contract"], loadout=raw["loadout"], events=actions), actual


def variant(base, label):
    """Change deployments only. In particular, do not move the water clone."""
    from copy import deepcopy
    out = deepcopy(base)
    if label not in ("A", "B", "C", "D"):
        raise ValueError(label)
    deployments = [e for e in out["events"] if e["op"] == "deploy"]
    if label in ("A", "C", "D"):
        name = "マントラ" if label == "A" else "トラゴーディア"
        target, = [e for e in deployments if e["name"] == name]
        target.update(pos=[5, 2], facing="up")
    if label in ("B", "D"):
        last = [e for e in deployments if e["name"] == "イネス"][-1]
        last.update(facing="right")
    return out


def rebuild():
    ROOT.mkdir(exist_ok=True)
    data, observed = {}, {}
    for label in TRIALS:
        data[label], observed[label] = extract(label)
    for label in LABELS:
        if label not in TRIALS:
            data[label] = variant(data["water8"], label)
    for label, payload in {**data, "observed": observed}.items():
        (ROOT / (label + ".json")).write_text(
            json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf8")


def plan(label):
    key = {"mag-record": "D02", "fox-record": "E05"}.get(label, label)
    if key not in LABELS:
        raise ValueError(label)
    return read(ROOT / (key + ".json"))


def checkpoints(trial):
    """Keep the last observation per time, i.e. after simultaneous actions."""
    return {t: [kills, dp, slots] for t, _, kills, dp, slots in trial["observations"]}


def err(values):
    return round(mean(abs(x) for x in values), 3) if values else None


def fish_near(frame, pos, radius=1):
    """Unlabelled visual match, independent of spawn order."""
    from math import dist
    return [i for i, e in frame["enemies"].items()
            if e["name"] == "浪裏玄跳" and not e["hidden"] and e["pos"]
            and dist(pos, e["pos"]) <= radius]


def compare(label, actual, prediction, *, details=False):
    expected = checkpoints(actual[label])
    frames = {round(f["t"], 4): f for f in prediction["frames"]}
    missed = expected.keys() - frames.keys()
    if missed:
        raise ValueError(f"missing {len(missed)} samples, first {min(missed)}")
    rows = []
    for t, obs in expected.items():
        f = frames[t]
        rows.append((t, obs, [f[k] for k in ("kills", "dp", "slots")]))
    errors = prediction["errors"]
    metrics = prediction["metrics"]
    leaks = metrics["leaks"]
    first = leaks[0] if leaks else None
    stop = min([float("inf")] + [e["t"] for e in errors] + [e["t"] for e in leaks])
    prefix = [r for r in rows if r[0] < stop]
    skills = [e for e in plan(label)["events"] if e["op"] == "skill"]
    casts = [e for e in prediction["log"] if e["event"] == "skill"]
    absent = [[e["t"], e["name"]] for e in skills if not any(
        c.get("name") == e["name"] and abs(c["t"] - e["t"]) < .051 for c in casts)]
    out = dict(
        split="holdout" if label in HOLDOUT else "development",
        diagnostic=True, valid=prediction["valid"], n=len(rows), last=rows[-1],
        errors=len(errors), first_error=errors[0] if errors else None,
        first_leak=first, deaths=metrics["deaths"],
        mae={k: err([o[i] - p[i] for _, o, p in rows])
             for i, k in enumerate(("kills", "dp", "slots"))},
        before_first_error_or_leak=dict(n=len(prefix), kills_mae=err(
            [o[0] - p[0] for _, o, p in prefix])),
        slots_exact=sum(o[2] == p[2] for _, o, p in rows),
        zero_kill_mae=err([o[0] for _, o, _ in rows]),
        manual_casts=len(skills), unmatched_casts=absent,
        forced_casts=[[e["t"], e["action"]["name"]] for e in errors
                      if "insufficient SP" in e.get("reason", "")],
        observed_stop=actual[label]["last_step"])
    if label in HOLDOUT:
        # Stronger comparator than assuming zero kills: the prior D02 recording.
        donor = checkpoints(actual["D02"])
        out["D02_last_known_kills_mae"] = err(
            [o[0] - donor[max(t0 for t0 in donor if t0 <= t)][0] for t, o, _ in rows])
    if label in ("D02", "E05"):
        out["visible_fish_107_29"] = [
            dict(approximate_position=pos, candidates=fish_near(frames[107.29], pos))
            for pos in ((7.5, 0), (6.3, 3.3))]
        out["survival"] = {}
        for t, name in ((99.7, "イネス"), (117.8, "トラゴーディア")):
            out["survival"][name] = dict(t=t, observed=label == "D02",
                                           predicted=name in frames[t]["units"])
    if label == "water8":
        out["film_kills"] = [155.557, 24, frames[155.557]["kills"]]
        out["film_gate"] = dict(t=155.899, observed="上出口に魚",
            near=fish_near(frames[155.899], (4, -.5)),
            predicted={i: e for i, e in frames[155.899]["enemies"].items()
                       if e["name"] == "浪裏玄跳"})
    if details:
        out["timeline"] = rows
        out["cast_samples"] = [[c["t"], c["name"], c.get("sp")] for c in casts]
    return out


def report(label, details=False):
    from battle import simulate
    actual = read(ROOT / "observed.json")
    source = plan(label)
    times = set(checkpoints(actual[label]))
    times.update(e["t"] for e in source["events"] if e["op"] == "skill")
    if label == "water8":
        times.update([155.557, 155.899])
    result = simulate(source, until=actual[label]["end"], diagnostic=True, samples=sorted(times))
    return compare(label, actual, result, details=details)


def bird_bars():
    """Opt-in validation on a development video. No pixels enter the simulator."""
    import cv2
    from numpy import uint8
    v = cv2.VideoCapture(str(CACHE / "film/D02/battle.mp4"))
    result = []
    try:
        for frame in (1646, 1890, 2070, 2240, 2470, 2598, 2645):
            v.set(cv2.CAP_PROP_POS_FRAMES, frame)
            ok, image = v.read()
            if not ok or image.shape[:2] != (900, 1600):
                raise ValueError("D02 video missing or re-encoded")
            b, g, r = cv2.split(image)
            orange = ((r > 145) & (g > 62) & (g < 150) & (r > g*1.45)
                      & (r > 1.8*b) & (g > b*1.3)).astype(uint8)
            _, _, stats, _ = cv2.connectedComponentsWithStats(orange)
            candidates = [[int(x), int(y), int(w)] for x, y, w, h, a in stats
                          if 1320 <= x < 1450 and 520 <= y <= 528
                          and 3 <= h <= 10 and w >= 8 and a >= w*h*.65]
            result.append(dict(frame=frame, xy_width=candidates))
    finally:
        v.release()
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("labels", nargs="*", help="water8 seven23 D02 E05 A04")
    p.add_argument("--rebuild", action="store_true", help="refresh fixtures from local logs only")
    p.add_argument("--details", action="store_true", help="include all aligned checkpoints")
    p.add_argument("--bird-bars", action="store_true", help="measure D02 recording with OpenCV")
    args = p.parse_args()
    if args.bird_bars:
        print(json.dumps(bird_bars()))
        return
    if args.rebuild:
        rebuild()
        return
    labels = args.labels or TRIALS
    if set(labels) - TRIALS.keys():
        p.error("no measurements for an unknown or hypothetical plan")
    print(json.dumps({k: report(k, args.details) for k in labels}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
