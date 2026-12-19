"""Piecewise natural SP clock. Cast timestamps are inputs, never inferred from kills."""

from lab_team import ROSTER, SEVEN

ATTACK = {("イネス", 1), ("マントラ", 1), ("トラゴーディア", 1)}
AUTO = {
    ("ウァン", 1),
    ("ウァン", 2),
    ("テキサス", 1),
    ("クロージャ", 1),
    ("バグパイプ", 2),
    ("ズィマー", 1),
    ("凛御シルバーアッシュ", 1),
    ("トラゴーディア", 2),
}


def clock(plan, until):
    loadout = {
        e["name"]: e["slot"] for e in plan.get("events", []) if e["op"] == "skill"
    }
    if plan.get("profile") == "seven":
        loadout.update({n: s[2] for n, s in SEVEN.items()})
    loadout.update(plan.get("loadout", {}))
    clocks = {}
    active = set()
    casts = []
    errors = []

    def speed(n):
        if ROSTER[n]["job"] == "補助" and "スズラン" in active:
            return 1 + plan.get("support_bonus", 0.4)
        return 1

    def advance(t):
        for n, c in clocks.items():
            if c["kind"] == "natural":
                rate = speed(n)
                start = max(c["at"], c["locked_until"])
                if t > start:
                    c["sp"] = min(c["max"], c["sp"] + (t - start) * rate)
            c["at"] = t

    def ready(n, c):
        if c["kind"] != "natural":
            return None
        return round(
            max(c["at"], c["locked_until"]) + (c["max"] - c["sp"]) / speed(n), 4
        )

    for e in plan.get("events", []):
        t = e["t"]
        if t > until:
            break
        op = e["op"]
        n = e.get("name")
        if op not in ("deploy", "skill", "retreat", "sp"):
            continue
        advance(t)
        if op == "deploy":
            active.add(n)
            if n not in loadout:
                continue
            s = loadout[n]
            duration, _, initial, need = ROSTER[n]["skills"][s - 1]
            kind = "natural"
            if not need:
                kind = "passive"
            elif (n, s) in ATTACK:
                kind = "attack"
            elif (n, s) in AUTO:
                kind = "first_auto_only"
            if ROSTER[n]["job"] == "先鋒":
                initial += plan.get(
                    "vanguard_sp", 8 if plan.get("profile") == "seven" else 0
                )
            initial = e.get("initial_sp", initial)
            clocks[n] = dict(
                at=t,
                slot=s,
                sp=min(need, initial),
                max=need,
                locked_until=t,
                kind=kind,
                duration=duration,
            )
            if kind == "first_auto_only":
                clocks[n]["first_auto"] = round(
                    t + max(0, need - initial) / speed(n), 4
                )
        elif op == "retreat":
            clocks.pop(n, None)
            active.discard(n)
        elif n in clocks:
            c = clocks[n]
            if op == "sp":
                if t >= c["locked_until"]:
                    c["sp"] = min(c["max"], c["sp"] + e["amount"])
                continue
            if c["kind"] not in ("natural", "attack"):
                continue
            if e["slot"] != c["slot"]:
                errors.append(dict(t=t, name=n, reason="skill slot mismatch"))
                continue
            short = max(0, c["max"] - c["sp"])
            casts.append(
                dict(
                    name=n,
                    t=t,
                    missing=round(short, 3),
                    locked=t < c["locked_until"] - 1e-6,
                )
            )
            c["sp"] = 0
            c["locked_until"] = t + max(0, e.get("duration", c["duration"]))
    advance(until)
    for n, c in clocks.items():
        c["ready_if_unchanged"] = ready(n, c)
        c["sp"] = (
            round(c["sp"], 3)
            if c["kind"] not in ("passive", "first_auto_only")
            else None
        )
        c["locked_until"] = round(c["locked_until"], 3)
    return dict(units=clocks, casts=casts, errors=errors)
