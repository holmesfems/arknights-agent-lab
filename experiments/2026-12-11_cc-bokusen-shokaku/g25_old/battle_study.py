"""Recompute Goal 2 comparisons without any raw media, live inputs or network."""

import argparse
import json
from pathlib import Path
from statistics import mean
from time import perf_counter

from battle import DATA, INES, MANTRA, TRAG, brief, simulate
from battle_history import TRIALS, plan, report
from battle_view import write


def save(root, name, data):
    (root / name).write_text(
        json.dumps(data, indent=1, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf8",
    )


def control(label, reset, hz):
    """Match the exact 117.8 s prefix. Change only the two command center withdrawals."""
    p = plan(label)
    events = [
        a for a in p["events"] if a["t"] <= 117.8 and a.get("value") != "ResetCenter"
    ]
    if reset:
        events.extend(
            a for a in plan("D02")["events"] if a.get("value") == "ResetCenter"
        )
    p["events"] = sorted(events, key=lambda x: x["t"])
    r = simulate(p, 117.8, False, [99.7], hz)
    prefix = brief(r)
    if not r["valid"]:
        r = simulate(p, 117.8, True, [99.7], hz)
    extra = [
        x
        for x in r["log"]
        if x["event"] == "spawn"
        and x["name"] == "浪裏玄跳"
        and x["id"] >= len(DATA["spawns"])
    ]
    return dict(
        label=label,
        reset=reset,
        hz=hz,
        strict=prefix,
        strict_99=brief(
            simulate(
                dict(p, events=[e for e in p["events"] if e["t"] <= 99.7]), 99.7, hz=hz
            )
        ),
        diagnostic=r["diagnostic"],
        added_fish=extra,
        ines_at_99_7=INES in r["frames"][0]["units"],
        trag_at_117_8=TRAG in r["frames"][-1]["units"],
        losses=[x for x in r["log"] if x["event"] == "death"],
        hits=[
            x for x in r["log"] if x["event"] == "hit" and x["target"] in (INES, TRAG)
        ],
        cage_bursts=[
            x for x in r["log"] if x["event"] == "burst" and x["id"] in (7, 9, 11)
        ],
        timeline=[x for x in r["stage_events"] if 60 <= x["t"] <= 100],
    )


def change(label, omit=False, relocate=False, shift=0):
    p = plan(label)
    if omit:
        p["events"] = [
            e
            for e in p["events"]
            if not (e.get("value") == "Stone" and e["t"] in (107.29, 140.25))
        ]
    if relocate:
        for e in p["events"]:
            if e.get("value") in ("Copy", "Clone"):
                e["pos"] = [3, 2]
    if shift:
        last = next(
            e
            for e in reversed(p["events"])
            if e.get("name") == MANTRA and e["op"] == "skill"
        )
        last["t"] = round(last["t"] + shift, 2)
        p["events"].sort(key=lambda a: a["t"])
    return p


def trial(p, hz=10):
    strict = simulate(p, 175, hz=hz)
    r = simulate(p, 175, True, [155.05, 155.899, 165], hz)
    m = r["metrics"]
    return dict(
        strict=brief(strict),
        diagnosis=dict(
            errors=r["errors"],
            kills_155=r["frames"][0]["kills"],
            kills_165=r["frames"][2]["kills"],
            gate_fish={
                k: v
                for k, v in r["frames"][1]["enemies"].items()
                if v["name"] == "浪裏玄跳"
            },
            first_leak=m["cause"],
            deaths=[x for x in m["deaths"] if "檻" not in x["name"]],
            fish_damage={i: m["credit"].get(i, {}) for i in (30, 34)},
            through_155={
                n: round(
                    sum(
                        e["amount"]
                        for e in r["log"]
                        if e["event"] == "hit" and e["source"] == n and e["t"] <= 155.05
                    )
                )
                for n in (MANTRA, TRAG, INES)
            },
        ),
    )


def ablation():
    """Hold inputs and checkpoint times fixed across the three model assumptions."""
    from battle_history import ROOT, checkpoints, read

    observations = read(ROOT / "observed.json")
    rows = {}
    for label in TRIALS:
        obs = checkpoints(observations[label])
        scores = rows[label] = {}
        for name, model in [
            ("product", {"paired_slow": 1}),
            ("one_cage", {"cage_limit": 1}),
            ("default", {}),
        ]:
            r = simulate(dict(plan(label), model=model), max(obs), True, list(obs))
            scores[name] = dict(
                kills_mae=round(
                    mean(abs(obs[f["t"]][0] - f["kills"]) for f in r["frames"]), 3
                ),
                last=r["frames"][-1]["kills"],
                errors=len(r["errors"]),
            )
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=Path("battle_results"))
    ap.add_argument("--html", action="store_true")
    args = ap.parse_args()
    root = args.out
    root.mkdir(exist_ok=True, parents=True)
    records = {label: report(label, True) for label in TRIALS}
    save(root, "validation.json", records)
    save(root, "ablation.json", ablation())
    controls = [
        control(l, b, hz)
        for hz in (10, 15, 30)
        for l in ("D02", "E05")
        for b in (False, True)
    ]
    save(root, "center.json", controls)
    layouts = {}
    for label in ("water8", "A", "B", "C", "D"):
        layouts[label] = trial(change(label))
        layouts[label + "_reduced"] = trial(change(label, True))
        if label in "ACD":
            layouts[label + "_moved"] = trial(change(label, True, True))
    for shift in (-1, 1):
        layouts[f"reduced_shift{shift}"] = trial(change("water8", True, shift=shift))
    save(root, "layouts.json", layouts)
    save(root, "reduced.json", change("water8", True))
    save(root, "reduced_right.json", change("B", True))
    cases = {}
    for label in ("water8", "B"):
        for hz in (5, 15, 30):
            cases[f"{label}_{hz}"] = trial(change(label), hz)
            cases[f"{label}_reduced_{hz}"] = trial(change(label, True), hz)
    for name, settings in {
        "swim_surface": {"stage": {"swim_rule": "surface"}},
        "single_cage": {"model": {"cage_limit": 1}},
        "stone_product": {"model": {"paired_slow": 1}},
        "additive": {"model": {"mantra_additive": True}},
        "multiply": {"model": {"additive": False}},
        "longer_delay": {"model": {"delay": 0.6}},
        "seed1": {"seed": 1},
        "seed2": {"seed": 2},
    }.items():
        cases[name] = dict(options=settings, **trial(dict(plan("water8"), **settings)))
    save(root, "sensitivity.json", cases)
    p = plan("water8")
    if args.html:
        write(
            simulate(p, 165, True, [i / 10 for i in range(1651)]), root / "water8.html"
        )
        write(
            simulate(plan("E05"), 117.8, False, [i / 10 for i in range(1179)]),
            root / "E05.html",
        )
    bench = {}
    for hz in (5, 10, 30):
        start = perf_counter()
        for _ in range(3):
            simulate(p, 165, True, hz=hz)
        bench[hz] = round((perf_counter() - start) / 3, 4)
    rows = [row for r in records.values() for row in r["timeline"]]
    out = dict(
        n=len(rows),
        mae=[round(mean(abs(o[i] - s[i]) for t, o, s in rows), 4) for i in range(3)],
        exact=[sum(o[i] == s[i] for t, o, s in rows) for i in range(3)],
        seconds_per_trial=bench,
    )
    print(json.dumps(out))


if __name__ == "__main__":
    main()
