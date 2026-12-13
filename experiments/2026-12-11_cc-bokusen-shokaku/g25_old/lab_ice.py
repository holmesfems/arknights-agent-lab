"""Translate the calibrated ice-s3line opening into game-second events."""

from pathlib import Path
import json
from seven_stage import read

HERE = Path(__file__).resolve().parent
DEPLOY = {
    "closure": ("クロージャ", 2, 3, 14),
    "silver_open": ("凛御シルバーアッシュ", 3, 0, 11),
    "wang": ("ウァン", 1, 1, 20),
    "trago": ("トラゴーディア", 4, 1, 15),
    "mantra": ("マントラ", 2, 2, 3),
    "ines_pull": ("イネス", 3, 0, 8),
    "muelsyse": ("ミュルジス", 2, 1, 9),
    "line": ("イネス", 5, 0, 12),
}
SKILL = {
    "silver3": ("凛御シルバーアッシュ", 3),
    "mantra_early": ("マントラ", 3),
    "mantra2": ("マントラ", 3),
    "trago_s3": ("トラゴーディア", 3),
    "trago_again": ("トラゴーディア", 3),
    "mu3": ("ミュルジス", 3),
    "ines_pull": ("イネス", 3),
    "line": ("イネス", 3),
    "closure_s2": ("クロージャ", 2),
    "closure_again": ("クロージャ", 2),
    "closure3": ("クロージャ", 2),
}
RETREAT = {
    "bye_silver": "凛御シルバーアッシュ",
    "retire_ines": "イネス",
    "leave_mu": "ミュルジス",
}


def variant(label="left"):
    if label not in ("ice", "mid", "left", "right"):
        raise ValueError(label)
    plan = read(HERE / "ice-s3line.json")
    for s in plan["steps"]:
        if s["id"] == "swap":
            s["expect"] = {"card_count": 12}
        if label == "right" and s["id"] == "line":
            s.update(dir="right")
        if label in ("mid", "right") and s["id"] == "mid154":
            s.update(tx=1030, ty=294)
        if label in ("mid", "right") and s["id"] == "foot138":
            s.update(tx=742, ty=467)
        if label in ("mid", "right") and s["id"] in (
            "wave2a",
            "to138",
            "foot138",
            "line_hits",
            "mantra2",
            "trago_again",
            "mountain",
            "mu3",
        ):
            s["shot"] = "trace_" + s["id"]
        if label != "left":
            continue
        if s["id"] == "mantra":
            s.update(tx=548, ty=387)
        if s["id"] in ("mantra_early", "mantra2"):
            s.update(x=405)
    if label in ("mid", "right"):
        plan["steps"].extend(
            dict(id=f"sample{i}", op="run", ms=350, shot=f"frame{i:02}")
            for i in range(1, 19)
        )
    return plan


def replay(rows, plan, left=False, offset=0):
    steps = {s["id"]: s for s in plan["steps"]}
    events = []
    t = offset
    line = next(
        (r["game_t"] for r in rows if r["id"] == "line" and not r.get("error")), None
    )
    for r in rows:
        key = r["id"]
        if r.get("error"):
            break
        t = round(r["game_t"] + offset, 2)
        if key in DEPLOY:
            name, x, y, cost = DEPLOY[key]
            if left and key == "mantra":
                x = 1
            events.append(
                dict(
                    t=t,
                    op="deploy",
                    name=name,
                    pos=[x, y],
                    facing=steps[key]["dir"],
                    cost=cost,
                )
            )
        if key in RETREAT:
            event = dict(t=t, op="retreat", name=RETREAT[key])
            if key == "retire_ines" and line is not None:
                # The observed second deployment bounds the CD, not a predicted ready time.
                event.update(
                    cooldown=round(line - r["game_t"], 2), source="observed upper bound"
                )
            events.append(event)
        if key in SKILL:
            name, slot = SKILL[key]
            events.append(dict(t=t, op="skill", name=name, slot=slot))
        if r.get("cost") is not None:
            events.append(dict(t=t, op="anchor", dp=r["cost"], step=key))
    return dict(
        events=events,
        mode="observed",
        through=t,
        contract="five",
        glyphs=[
            dict(t=e["t"], pos=p, value=v)
            for e in events
            for key, p, v in [
                ("knife", [0, 4], "Empty"),
                ("mountain", [6, 0], "Highland"),
                ("knife2", [0, 0], "Empty"),
                ("fortune", [3, 1], "Fortune"),
            ]
            if e.get("step") == key
        ],
    )


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("label", choices=["ice", "left", "mid", "right"])
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    args.output.write_text(
        json.dumps(variant(args.label), ensure_ascii=False, indent=2), encoding="utf8"
    )
