"""DP, legal deployments and skill windows. Times in game seconds."""

from seven_sim import Recovery, spend
from seven_stage import cells
from lab_routes import DATA, TILES, RULES, CONTRACTS

# Astesiabot operator_profile, 2026-12-13, E2 Lv90 P1 M3. Actual cost comes from replay.
ROSTER = {
    **DATA["roster"],
    "スズラン": {
        "level": 90,
        "potential": 1,
        "tile": "RANGED",
        "job": "補助",
        "block": 1,
        "cd": 70,
        "base_cost": 16,
        "grid": "■■■■\n■◎■■\n■■■■",
        "skills": [
            [30, "■■■■\n■◎■■\n■■■■", 0, 20],
            [-1, "■■■■\n■◎■■\n■■■■", 0, 80],
            [35, "■■■■・\n■■■■■\n■◎■■■\n■■■■■\n■■■■・", 50, 70],
        ],
    },
}
BANNED = set(map(tuple, RULES["disabled_known"]))


def allowed(name, pos, used):
    return (
        pos not in BANNED
        and pos not in used
        and pos in TILES
        and TILES[pos]["buildableType"] in (ROSTER[name]["tile"], "ALL")
    )


def area(name, pos, facing, slot=0):
    spec = ROSTER[name]
    grid = spec["skills"][slot - 1][1] if slot else spec["grid"]
    return cells(grid, pos, facing) & TILES.keys()


# First cost, observed second cost, equipped slot in the seven-person record.
SEVEN = {
    "クロージャ": (15, None, 2),
    "イネス": (9, 13, 2),
    "ウァン": (20, None, 2),
    "トラゴーディア": (15, None, 3),
    "マゼラン": (11, None, 1),
    "マントラ": (40, None, 3),
    "バグパイプ": (11, 16, 3),
}


def timeline(plan, until):
    limit, initial = CONTRACTS[plan.get("contract", "five")]
    dp = plan.get("dp", initial)
    rec = Recovery(round(plan.get("start", 0) * 100), plan.get("phase", 0))
    if not 0 <= rec.phase < 800:
        raise ValueError("phase must be 0..799")
    units, ready, history, errors = {}, {}, [], []
    distinct = set()
    deployed = {}
    measured = plan.get("profile") == "seven"
    if measured and limit != 9:
        raise ValueError("seven profile requires seven contract")
    if plan.get("strict_sp"):
        from lab_sp import clock

        sp = clock(plan, until)
        invalid = {
            (s["name"], s["t"])
            for s in sp["casts"]
            if s["missing"] > 0.001 or s["locked"]
        }
        invalid.update((s["name"], s["t"]) for s in sp["errors"])
    observed = plan.get("mode") == "observed"
    used = set(map(tuple, plan.get("reserved", [])))
    events = list(plan.get("events", []))
    if not observed:
        events.extend(
            dict(t=t, op="income", amount=5) for t in plan.get("courier_exits", [])
        )
    if not all(
        a["t"] <= b["t"]
        for a, b in zip(plan.get("events", []), plan.get("events", [])[1:])
    ):
        raise ValueError("event times must be nondecreasing")
    for event in sorted(events, key=lambda e: e["t"]):
        t = event["t"]
        if t > until:
            break
        dp = min(99, rec.advance(dp, round(t * 100)))
        op = event["op"]
        name = event.get("name")
        before = dp
        try:
            if op == "deploy":
                pos = tuple(event["pos"])
                spec = ROSTER[name]
                if event["facing"] not in ("right","left","up","down"):
                    raise ValueError("invalid facing")
                if name in units or not allowed(name, pos, used):
                    raise ValueError("illegal tile or duplicate")
                if name in ready and t < ready[name]:
                    raise ValueError(f"redeploy at {ready[name]}")
                if limit == 9 and name not in distinct and len(distinct) >= 7:
                    raise ValueError("seven-operator squad")
                if len(units.keys() - {"Lancet-2"}) >= limit and name != "Lancet-2":
                    raise ValueError("slots")
                if measured and name not in SEVEN:
                    raise ValueError("not in seven profile")
                index = deployed.get(name, 0)
                measured_cost = SEVEN[name][index] if measured and index < 2 else None
                if name in ready and "cost" not in event and measured_cost is None:
                    raise ValueError("supply redeploy cost")
                price = event.get(
                    "cost",
                    measured_cost
                    if measured_cost is not None
                    else spec["base_cost"]
                    * (RULES["caster_specialist_cost"] if spec["job"] in ("術師", "特殊") else 1),
                )
                if price < 0:
                    raise ValueError("negative cost")
                dp = spend(dp, price)
                units[name] = dict(
                    pos=pos,
                    facing=event["facing"],
                    since=t,
                    slot=0,
                    end=t,
                    block=event.get("block", spec["block"]),
                    cost=price,
                )
                deployed[name] = index + 1
                distinct.add(name)
                used.add(pos)
            elif op == "retreat":
                if name not in units:
                    raise ValueError("absent")
                u = units.pop(name)
                used.remove(u["pos"])
                ready[name] = round(
                    t
                    + event.get(
                        "cooldown",
                        35
                        if measured and name == "イネス" and deployed[name] == 1
                        else ROSTER[name]["cd"] * RULES["redeploy_factor"],
                    ),
                    6,
                )
                dp += event.get(
                    "refund",
                    u["cost"] if measured and name == "バグパイプ" else u["cost"] // 2,
                )
            elif op == "skill":
                if name not in units:
                    raise ValueError("absent")
                slot = event["slot"]
                if not 1 <= slot <= len(ROSTER[name]["skills"]):
                    raise ValueError("unknown skill")
                if measured and SEVEN[name][2] != slot:
                    raise ValueError("wrong skill for profile")
                if plan.get("strict_sp") and (name, t) in invalid:
                    raise ValueError("skill not ready or wrong slot")
                dur = ROSTER[name]["skills"][slot - 1][0]
                units[name].update(
                    slot=slot, end=t + event.get("duration", dur if dur >= 0 else 1e9)
                )
            elif op == "device":
                dp = spend(dp, event["cost"])
            elif op == "sp":
                continue
            elif op == "income":
                dp += event["amount"]
            elif op == "anchor" and observed:
                dp = event["dp"]
            else:
                raise ValueError("unknown event or anchor outside replay")
        except ValueError as exc:
            errors.append(dict(t=t, name=name, op=op, reason=str(exc)))
            if not observed:
                break
        dp = min(99, dp)
        history.append(dict(t=t, op=op, name=name, before=before, after=dp))
    dp = min(99, rec.advance(dp, round(until * 100)))
    for name, u in units.items():
        if u["end"] <= until:
            u["slot"] = 0
        u["area"] = sorted(area(name, u["pos"], u["facing"], u["slot"]))
        if name == "バグパイプ" and u["slot"] == 3:
            u["block"] += 1
    return dict(
        units=units,
        dp=dp,
        slots_left=limit - len(units.keys() - {"Lancet-2"}),
        ready=ready,
        history=history,
        errors=errors,
        mode="anchored" if observed else "conditional",
    )
