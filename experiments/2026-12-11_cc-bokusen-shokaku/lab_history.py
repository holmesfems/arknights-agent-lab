"""Import selected historical observations into compact offline fixtures. No device calls."""

import json
from pathlib import Path
from seven_stage import CACHE, read
from channel import DEPLOY, LEAVE, SKILLS

HERE = Path(__file__).parent
SOURCES = {
    "water8": "fedc278b5213ba4c",
    "seven23": "2cebd26192d8b057",
    "mag-record": "D02",
    "fox-record": "E05",
}
GLYPHS = {
    "knife": ([0, 4], "Empty"),
    "mountain": ([6, 0], "Highland"),
    "knife2": ([0, 0], "Empty"),
    "fortune": ([3, 1], "Fortune"),
}


def convert(label, rows, steps):
    water = label == "water8"
    placements = DEPLOY.copy()
    if water:
        placements.update(
            closure=("クロージャ", 2, 3, 14),
            ines=("イネス", 3, 0, 8),
            silver=("凛御シルバーアッシュ", 0, 3, 11),
            mantra=("マントラ", 2, 1, 3),
            muelsyse=("ミュルジス", 2, 2, 9),
            ines_gate=("イネス", 3, 0, 12),
        )
    if label == "fox-record":
        placements["mag"] = ("スズラン", 2, 2, 15)
    skills = dict(SKILLS, silver=("凛御シルバーアッシュ", 3), mu=("ミュルジス", 3))
    if label == "fox-record":
        skills["mag"] = ("スズラン", 3)
    leaves = dict(LEAVE, leave_silver="凛御シルバーアッシュ", leave_mu="ミュルジス")
    edits = []
    events = []
    observations = []
    for r in rows:
        k = r["id"]
        t = r["game_t"]
        if r.get("error"):
            break
        op = r["op"]
        if op == "deploy":
            n, x, y, price = placements[k]
            events.append(
                dict(t=t, op=op, name=n, pos=[x, y], cost=price, facing=steps[k]["dir"])
            )
        if label == "fox-record" and k == "to107":
            events.append(
                dict(
                    t=t,
                    op="retreat",
                    name="イネス",
                    refund=0,
                    source="absence observed by this checkpoint",
                )
            )
        if op == "retreat":
            n = leaves[k]
            extra = (
                {"cooldown": 35, "source": "measured first redeployment"}
                if n == "イネス"
                else {}
            )
            if n == "バグパイプ":
                extra["refund"] = 16 if k == "retreat_decoy" else 11
            events.append(dict(t=t, op=op, name=n, **extra))
        if op == "skill" and k != "copy":
            n, slot = next(v for prefix, v in skills.items() if k.startswith(prefix))
            events.append(dict(t=t, op=op, name=n, slot=slot))
        if k in GLYPHS:
            p, v = GLYPHS[k]
            edits.append(dict(t=t, pos=p, value=v))
        if r.get("cost") is not None:
            events.append(dict(t=t, op="anchor", dp=r["cost"], step=k))
        if r.get("enemies"):
            observations.append(
                [t, k, r["enemies"][0], r["cost"], r.get("deploy_left")]
            )
    return dict(
        contract="five" if water else "seven",
        mode="observed",
        source=SOURCES[label],
        events=events,
        glyphs=edits,
        observations=observations,
        through=observations[-1][0],
        failed_check=rows[-1],
        vanguard_sp=8,
        loadout={
            **{e["name"]: e["slot"] for e in events if e["op"] == "skill"},
            "ウァン": 2,
            "バグパイプ": 3,
        },
    )


def build():
    for label, key in SOURCES.items():
        if len(key) == 16:
            folder = CACHE / "seven/attempts" / key
            (log,) = folder.glob("1*.json")
            rows = read(log)["rows"]
        else:
            folder = CACHE / "film" / key
            rows = read(folder / "last_run.json")
        steps = {r["id"]: r for r in read(folder / "plan.json")["steps"]}
        data = convert(label, rows, steps)
        (HERE / f"history_{label}.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf8"
        )


if __name__ == "__main__":
    build()
