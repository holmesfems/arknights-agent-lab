"""Extract the small numeric fixture from local JP data. No network or MuMu."""

import hashlib
import json
from pathlib import Path

from seven_stage import Board, CACHE, read, scheduler, stats, xy

HERE = Path(__file__).resolve().parent


def build():
    level = read(CACHE / "jp-stage.json")
    board = Board(level)
    tiles = [
        [
            x,
            y,
            t["tileKey"][5:],
            t["buildableType"],
            t["heightType"],
            t["passableMask"],
            board.glyphs.get((x, y)),
        ]
        for (x, y), t in board.tiles.items()
        if t["tileKey"] != "tile_forbidden"
    ]
    routes = []
    for r in level["routes"]:
        steps = []
        for c in r["checkpoints"]:
            kind = c["type"]
            steps.append(
                [
                    kind,
                    xy(c["position"])
                    if kind in ("MOVE", "APPEAR_AT_POS")
                    else c["time"],
                ]
            )
        routes.append(
            dict(
                mode=r["motionMode"],
                start=xy(r["startPosition"]),
                end=xy(r["endPosition"]),
                steps=steps,
            )
        )
    enemies = {k: dict(name=n, base=s) for k, (n, s) in stats(level)}
    roster = {}
    for name in "イネス トラゴーディア クロージャ 凛御シルバーアッシュ テキサス ミュルジス マントラ マゼラン バグパイプ ズィマー Lancet-2 ウァン".split():
        prefix = "p6" if name == "ウァン" else "p1"
        a = read(CACHE / f"{prefix}_{name}.json")
        s = a["stats"]["total"]
        op = a["operator"]
        skills = []
        for skill in a["skills"]:
            lv = skill["levels"][-1]
            skills.append(
                [
                    lv["duration"],
                    (lv.get("range") or a["range"])["grid"],
                    lv["init_sp"],
                    lv["sp_cost"],
                ]
            )
        roster[name] = dict(
            level=a["conditions"]["level"],
            potential=a["conditions"]["potential"],
            tile="MELEE" if op["position"] == "近距離" else "RANGED",
            job=op["profession"],
            block=int(s["block_cnt"]),
            cd=s["respawn_time"],
            base_cost=int(s["cost"]),
            grid=a["range"]["grid"],
            skills=skills,
        )
    return dict(
        source_sha256=hashlib.sha256(
            (CACHE / "jp-stage.json").read_bytes()
        ).hexdigest(),
        speed=level["options"]["moveMultiplier"],
        tiles=tiles,
        routes=routes,
        spawns=[vars(e) for e in sorted(scheduler(level))],
        enemies=enemies,
        roster=roster,
    )


if __name__ == "__main__":
    (HERE / "lab_data.json").write_text(
        json.dumps(build(), ensure_ascii=False, indent=1), encoding="utf8"
    )
