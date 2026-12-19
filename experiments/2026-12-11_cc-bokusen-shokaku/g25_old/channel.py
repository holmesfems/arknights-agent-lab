"""Convert seven-channel steps with measured game seconds into lab events."""

from seven_stage import read

DEPLOY = {
    "closure": ("クロージャ", 2, 3, 15),
    "pipe": ("バグパイプ", 3, 0, 11),
    "ines": ("イネス", 3, 0, 9),
    "wang": ("ウァン", 1, 1, 20),
    "trago": ("トラゴーディア", 4, 1, 15),
    "mag": ("マゼラン", 2, 2, 11),
    "mantra": ("マントラ", 2, 1, 40),
    "decoy": ("バグパイプ", 7, 1, 16),
    "ines_return": ("イネス", 5, 0, 13),
}
LEAVE = {
    "withdraw_pipe": "バグパイプ",
    "retire_ines": "イネス",
    "retreat_decoy": "バグパイプ",
}
SKILLS = {
    "closure": ("クロージャ", 2),
    "mag": ("マゼラン", 1),
    "mantra": ("マントラ", 3),
    "trago": ("トラゴーディア", 3),
    "ines": ("イネス", 2),
}


def replay_seven(rows, plan):
    steps = {s["id"]: s for s in plan["steps"]}
    events = []
    through = 0
    for r in rows:
        if r.get("error"):
            break
        key = r["id"]
        step = steps[key]
        t = r["game_t"]
        through = t
        if r["op"] == "deploy":
            n, x, y, price = DEPLOY[key]
            n = step.get("lab_name", n)
            price = step.get("lab_cost", price)
            if "lab_pos" in step:
                x, y = step["lab_pos"]
            events.append(
                dict(
                    t=t, op="deploy", name=n, pos=[x, y], cost=price, facing=step["dir"]
                )
            )
        elif r["op"] == "retreat":
            n = LEAVE[key]
            # Measured upper bound when the same operator was deployed again.
            follow = next(
                (
                    a
                    for a in rows
                    if a["game_t"] >= t
                    and a["op"] == "deploy"
                    and not a.get("error")
                    and DEPLOY[a["id"]][0] == n
                ),
                None,
            )
            params = {} if not follow else dict(cooldown=round(follow["game_t"] - t, 2))
            events.append(dict(t=t, op="retreat", name=n, **params))
        elif r["op"] == "skill":
            n, slot = next(v for k, v in SKILLS.items() if key.startswith(k))
            events.append(
                dict(
                    t=t,
                    op="skill",
                    name=step.get("lab_name", n),
                    slot=step.get("lab_slot", slot),
                )
            )
        if r.get("cost") is not None:
            events.append(dict(op="anchor", t=t, dp=r["cost"], step=key))
    return dict(events=events, contract="seven", mode="observed", through=through)


def join_runs(folders):
    """Merge paused continuations. A gauge sync restores absolute battle time."""
    rows = []
    steps = {}
    for folder in folders:
        segment = read(folder / "last_run.json")
        plan = {s["id"]: s for s in read(folder / "plan.json")["steps"]}
        offset = rows[-1]["game_t"] if rows else 0
        for row in segment:
            if row.get("error"):
                break
            key = row["id"]
            if key in steps:
                raise ValueError("repeated step " + key)
            if "gauge_s" in row:
                offset = 0
            t = round(row["game_t"] + offset, 3)
            if rows and t < rows[-1]["game_t"]:
                raise ValueError("clock moved backwards at " + key)
            rows.append(dict(row, game_t=t))
            steps[key] = plan[key]
    return replay_seven(rows, dict(steps=list(steps.values())))


def from_folder(folder):
    return replay_seven(read(folder / "last_run.json"), read(folder / "plan.json"))
