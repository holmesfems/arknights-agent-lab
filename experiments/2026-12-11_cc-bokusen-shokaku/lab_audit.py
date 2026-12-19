"""Offline consistency checks. Observed timings are not independent predictions."""

import json
from lab_history import SOURCES
from lab import load, Tracks, coverage
from lab_sp import clock
from lab_team import timeline
from lab_validate import check
from lab_ice import read, HERE


def audit(label):
    plan = load(label)
    obs = plan["observations"]
    discrepancy = []
    slot_deltas = []
    for t, k, kills, cost, left in obs:
        # Use the actual event prefix even when adjacent actions share the same time.
        idx = [
            i
            for i, e in enumerate(plan["events"])
            if e.get("step") == k and e["t"] == t
        ][-1]
        predicted = timeline(dict(plan, events=plan["events"][: idx + 1]), t)[
            "slots_left"
        ]
        if predicted != left:
            slot_deltas.append([t, k, predicted, left])
        if k in (
            "mag",
            "trago",
            "mantra",
            "wang",
            "silver",
            "ines",
            "decoy",
            "ines_gate",
            "ines_return",
            "retire_ines",
            "leave_mu",
            "leave_silver",
            "closure",
            "pipe",
            "withdraw_pipe",
            "retreat_decoy",
            "muelsyse",
        ):
            j = next(i for i, e in enumerate(plan["events"]) if e.get("step") == k)
            short = dict(plan, events=plan["events"][:j])
            team = timeline(short, t)
            discrepancy.append(
                dict(key=k, slots=left - team["slots_left"], dp=cost - team["dp"])
            )
    checks = clock(plan, plan["through"])["casts"]
    return dict(
        samples=len(obs),
        slot_deltas=slot_deltas,
        operators=len(discrepancy),
        slots_ok=sum(e["slots"] == 0 for e in discrepancy),
        dp_ok=sum(e["dp"] == 0 for e in discrepancy),
        deltas=[e for e in discrepancy if e["slots"] or e["dp"]],
        casts=len(checks),
        sp_conflicts=[c for c in checks if c["missing"] > 0.1 or c["locked"]],
        last=obs[-1],
        stop=plan["failed_check"].get("error"),
    )


def report():
    cases = {}
    for name in ("open30", "sealed30", "held30"):
        a = load(name)
        tr = Tracks(a)
        cases[name] = dict(
            exposure=round(tr.hidden[30][-1][1], 3),
            exit=round(tr.ends[30], 3),
            joint_seconds=coverage(a, 150, 164, tr, [30])["elemental_pair"],
        )
    stone = [
        check(read(HERE / (f + ".json")))
        for f in (
            "lab_double126",
            "lab_auto130",
            "lab_pb145",
            "ice_trace",
            "lab_left_trace",
            "lab_mid_trace",
        )
    ]
    return dict(
        stone={k: sum(r[k] for r in stone) for k in ("matches", "total")},
        histories={s: audit(s) for s in SOURCES},
        fish=cases,
    )


if __name__ == "__main__":
    print(json.dumps(report(), ensure_ascii=False, indent=2))
