"""Offline CC analysis. All times are game seconds, positions (column,row)."""

import argparse
from collections import Counter
from math import dist
import json
from pathlib import Path

from lab_ice import HERE, read, replay, variant
from lab_routes import DATA, TILES, RULES, Tracks, adjusted, cell
from lab_team import ROSTER, area, allowed, timeline
from lab_sp import clock
from lab_history import SOURCES

LIMITS = "Nominal geometry only. No kills, automatic blocks or damage. SP is conditional. Swimming needs swims or swim query. DP anchors are observations."


def load(name):
    if name in SOURCES:
        return read(HERE / f"history_{name}.json")
    variants = read(HERE / "lab_variants.json")
    if name in variants:
        changes = variants[name]
        plan = load(changes.pop("base"))
        if glyph := changes.pop("remove_glyph", None):
            plan["glyphs"] = [e for e in plan["glyphs"] if e["value"] != glyph]
        if patch := changes.pop("deploy", None):
            after = patch.pop("after", -1)
            for event in plan["events"]:
                if (event["op"] == "deploy" and event["name"] == patch["name"]
                        and event["t"] > after):
                    event.update(patch)
        plan.update(changes)
        return plan
    if "+" in name and all(Path(x).is_dir() for x in name.split("+")):
        from channel import join_runs

        return join_runs([Path(x) for x in name.split("+")])
    if Path(name).is_dir():
        from channel import from_folder

        return from_folder(Path(name))
    if name == "right-run":
        return replay(read(HERE / "lab_right_trace.json"), variant("right"))
    if name in ("mid-run", "left-run"):
        left = name == "left-run"
        rows = read(HERE / ("lab_left_trace.json" if left else "lab_mid_trace.json"))
        if not left:
            rows = rows[:-1] + read(HERE / "lab_resume.json")
        return replay(rows, variant("left" if left else "mid"), left)
    if name in ("ice", "left"):
        return replay(read(HERE / "ice_trace.json"), variant(), name == "left")
    return read(Path(name))


def snapshot(plan, t, tracks, ids):
    team = timeline(plan, t)
    team.pop("history")
    allies = team["units"]
    enemies = []
    for i in ids:
        e = tracks.events[i]
        p = tracks.at(i, t)
        if p is None:
            continue
        targets = [
            n for n, u in allies.items() if cell(p) in u["area"] and n != "Lancet-2"
        ]
        hidden = tracks.invulnerable(i, t)
        if hidden:
            targets = []
        radius = DATA["enemies"][e["enemy"]]["base"]["range_radius"]
        if e["name"] == "旺財":
            radius = 3.75
        candidates = [
            n
            for n in reversed(allies)
            if radius and dist(p, allies[n]["pos"]) <= radius
        ]
        enemies.append(
            dict(
                id=i,
                name=e["name"],
                route=e["route"],
                xy=[round(x, 3) for x in p],
                attackers=targets,
                invulnerable=hidden,
                mode=tracks.mode(i),
                caged=any(
                    c["t"] <= t < c["end"] and i in c["caught"] for c in tracks.cages
                ),
                block_candidates=[
                    n
                    for n, u in allies.items()
                    if not hidden
                    and tracks.mode(i) == "WALK"
                    and e["name"] not in ("操戈", "餉事")
                    and cell(p) == u["pos"]
                    and ROSTER[n]["tile"] == "MELEE"
                    and u["block"] >= (2 if e["name"] in ("旺財", "浪裏玄跳") else 1)
                ],
                range_priority=candidates,
                exit=round(tracks.ends[i], 3),
            )
        )
    for n, u in allies.items():
        if n == "Lancet-2" or (n == "マントラ" and u["slot"] == 3):
            u["allies"] = [k for k, v in allies.items() if v["pos"] in u["area"]]
    healed = list(allies.get("Lancet-2", {}).get("allies", []))
    if allies.get("スズラン", {}).get("slot") == 3:
        suzu = allies["スズラン"]
        suzu["allies"] = [n for n, v in allies.items() if v["pos"] in suzu["area"]]
        healed += suzu["allies"]
        for enemy in enemies:
            if "スズラン" in enemy["attackers"]:
                enemy["attackers"].remove("スズラン")
    counts = Counter(
        p
        for n, u in allies.items()
        if n != "Lancet-2" and not (n == "スズラン" and u["slot"] == 3)
        for p in u["area"]
    )
    return dict(
        t=t,
        glyphs={
            ",".join(map(str, e["pos"])): e["value"]
            for e in plan.get("glyphs", [])
            if e["t"] <= t
        },
        sp=clock(plan, t)["units"],
        **team,
        enemies=enemies,
        unhealed=[n for n in allies if n not in healed],
        focus=[[x, y, c] for (x, y), c in counts.most_common() if c >= 2],
        cages=[c for c in tracks.cages if c["t"] <= t < c["end"]],
        trace_end=plan.get("through"),
    )


def geometry_check(plan, until):
    measured = plan.get("mode") == "observed"
    checked = timeline(dict(plan, strict_sp=not measured), until)
    return dict(valid=False, diagnostic=True, errors=checked["errors"])


def coverage(plan, a, b, tracks, ids):
    if a >= b:
        raise ValueError("empty window")
    check = geometry_check(plan, b)
    if check["errors"]:
        return check
    cuts = {a, b}
    for e in plan.get("events", []):
        cuts.add(e["t"])
        if e["op"] == "skill":
            cuts.add(
                e["t"]
                + e.get("duration", ROSTER[e["name"]]["skills"][e["slot"] - 1][0])
            )
    cuts = sorted(x for x in cuts if a <= x <= b)
    per, overlap, union = {}, 0, 0
    elemental_pair = 0
    hot = Counter()
    dwell = list(tracks.dwell(a, b, ids))
    for start, end in zip(cuts, cuts[1:]):
        team = timeline(plan, start)
        for i, p, lo, h in dwell:
            dt = min(end, h) - max(start, lo)
            if dt <= 0:
                continue
            names = [
                n
                for n, u in team["units"].items()
                if n != "Lancet-2"
                and not (n == "スズラン" and u["slot"] == 3)
                and p in u["area"]
            ]
            if (
                "トラゴーディア" in names
                and "マントラ" in names
                and team["units"]["マントラ"]["slot"] == 3
            ):
                elemental_pair += dt
            if names:
                union += dt
            if len(names) >= 2:
                overlap += dt
                hot[p] += dt
            for n in names:
                per.setdefault(n, Counter())[i] += dt
    return dict(
        valid=plan.get("mode") != "observed",
        diagnostic=plan.get("mode") == "observed",
        union=round(union, 3),
        elemental_pair=round(elemental_pair, 3),
        overlap=round(overlap, 3),
        hot=[[x, y, round(v, 3)] for (x, y), v in hot.most_common(6)],
        seconds={n: {i: round(v, 3) for i, v in c.items()} for n, c in per.items()},
        errors=timeline(plan, b)["errors"],
        trace_end=plan.get("through"),
    )


def rank(plan, tracks, ids, a, b, name, slot):
    check = geometry_check(plan, b)
    if check["errors"]:
        return check
    used = {u["pos"] for n, u in timeline(plan, a)["units"].items() if n != name}
    used.update(map(tuple, plan.get("reserved", [])))
    counts = Counter()
    for _, p, lo, h in tracks.dwell(a, b, ids):
        counts[p] += h - lo
    result = []
    for pos in TILES:
        if allowed(name, pos, used):
            for facing in ("right", "down", "left", "up"):
                seconds = sum(counts[p] for p in sorted(area(name, pos, facing, slot)))
                result.append(dict(pos=pos, facing=facing, seconds=round(seconds, 3)))
    return sorted(result, key=lambda x: -x["seconds"])[:10]


def stamps(plan, tracks, until):
    """Independent stamp snapshots. No recursive glyph/summon propagation."""
    result = []
    for t in range(20, int(until) + 1, 40):
        heavies = [
            cell(p)
            for i, e in tracks.events.items()
            if e["name"] == "抜山" and (p := tracks.at(i, t))
        ]
        allies = [u["pos"] for u in timeline(plan, t)["units"].values()]
        glyphs = tracks.board.glyphs.copy()
        for edit in plan.get("glyphs", []):
            if edit["t"] <= t:
                glyphs[tuple(edit["pos"])] = edit["value"]
        state = tracks.board.print_at(
            glyphs,
            heavies,
            allies,
            surviving_blockers=map(tuple, plan.get("survivors", {}).get(str(t), [])),
        )
        result.append(
            dict(
                t=t,
                heavies=heavies,
                **{
                    k: sorted(v.items()) if isinstance(v, dict) else sorted(v)
                    for k, v in state.items()
                },
            )
        )
    return result


def swim(tracks, ids):
    """Alternative glyph states for the lower fish. Stop at first exposure."""
    result = []
    route = DATA["routes"][20]
    points = [tuple(route["start"])] + [
        tuple(pos) for kind, pos in route["steps"] if kind == "MOVE"
    ]
    distance = sum(dist(a, b) for a, b in zip(points, points[1:]))
    for i in ids:
        e = tracks.events[i]
        if e["name"] != "浪裏玄跳" or DATA["routes"][e["route"]] != route:
            continue
        velocity = DATA["speed"] * DATA["enemies"][e["enemy"]]["base"]["move_speed"]
        for occupied in [[(5, 3)], [(5, 3), (3, 1)]]:
            path = tracks.board.swim_window(
                e["t"], points[-1], tuple(route["end"]), distance, velocity, 4, occupied
            )
            result.append(
                dict(id=i, occupied=occupied, entry=path[:-1], exposure=path[-1])
            )
    return result


def suspects(tracks, ids, start, end):
    return [
        dict(
            id=i,
            name=e["name"],
            route=e["route"],
            spawn=e["t"],
            exit=round(tracks.ends[i], 3),
            goal=DATA["routes"][e["route"]]["end"],
        )
        for i in sorted(ids, key=tracks.ends.get)
        if start <= tracks.ends[i] <= end and (e := tracks.events[i])
    ]


def probe(plan, tracks, ids, args):
    """Probe a location without charging DP or moving the existing team."""
    if not args.pos:
        raise ValueError("probe needs --pos X Y")
    pos = tuple(args.pos)
    s = snapshot(plan, args.time, tracks, ids)
    used = {u["pos"] for n, u in s["units"].items() if n != args.name}
    used.update(map(tuple, plan.get("reserved", [])))
    zone = area(args.name, pos, args.facing, args.slot)
    ground = [
        i
        for i in tracks.events
        if not tracks.invulnerable(i,args.time)
        and tracks.mode(i) == "WALK"
        and (p := tracks.at(i, args.time))
        and cell(p) == pos
    ]
    return dict(
        pos=pos,
        area=sorted(zone),
        allowed=allowed(args.name, pos, used),
        ground_ids=ground,
        enemies=[
            e["id"]
            for e in s["enemies"]
            if not e["invulnerable"] and cell(e["xy"]) in zone
        ],
        allies=[
            n for n, u in s["units"].items() if u["pos"] in zone and n != args.name
        ],
        errors=s["errors"],
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "query",
        choices="sp brief map swim stamps roster probe suspects spawns route enemy rules state compare rank ledger import".split(),
    )
    ap.add_argument("plans", nargs="*", default=["ice"])
    ap.add_argument("--time", type=float, default=120)
    ap.add_argument("--start", type=float, default=109)
    ap.add_argument("--routes", type=int, nargs="+")
    ap.add_argument("--ids", type=int, nargs="+")
    ap.add_argument("--name", default="マントラ")
    ap.add_argument("--pos", type=int, nargs=2)
    ap.add_argument(
        "--facing", choices=("up", "right", "down", "left"), default="right"
    )
    ap.add_argument("--slot", type=int, default=3)
    ap.add_argument("--svg", type=Path)
    ap.add_argument("--log", type=Path)
    ap.add_argument("--offset", type=float, default=0)
    args = ap.parse_args()
    q = args.query
    if args.svg and (q != "state" or len(args.plans) != 1):
        ap.error("--svg requires a single state query")
    if q == "import":
        if not args.log or args.plans[0] not in ("ice", "mid", "left", "right"):
            ap.error("import needs --log and a known ice/left/mid/right plan")
        raw = read(args.log)
        out = replay(
            raw if isinstance(raw, list) else raw["rows"],
            variant(args.plans[0]),
            args.plans[0] == "left",
            args.offset,
        )
    elif q in ("map", "rules", "roster", "enemy"):
        out = {
            "map": [
                dict(pos=p, **d, disabled=list(p) in RULES["disabled_known"])
                for p, d in TILES.items()
            ],
            "rules": RULES,
            "roster": ROSTER,
            "enemy": {k: adjusted(k) for k in DATA["enemies"]},
        }[q]
    else:
        out = {}
        for label in args.plans:
            plan = load(label)
            tracks = Tracks(plan)
            ids = [
                i
                for i, e in tracks.events.items()
                if not args.routes or e["route"] in args.routes
            ]
            if args.ids:
                ids = [i for i in ids if i in args.ids]
            if q == "sp":
                value = clock(plan, args.time)
            elif q == "brief":
                s = snapshot(plan, args.time, tracks, ids)
                value = dict(
                    t=args.time,
                    dp=s["dp"],
                    slots=s["slots_left"],
                    errors=s["errors"],
                    through=plan.get("through"),
                    live=[
                        [e["id"], e["xy"], e["attackers"], e["invulnerable"]]
                        for e in s["enemies"]
                    ],
                    last_observation=next(
                        (
                            r
                            for r in reversed(plan.get("observations", []))
                            if r[0] <= args.time
                        ),
                        None,
                    ),
                )
            elif q == "swim":
                value = swim(tracks, ids)
            elif q == "probe":
                value = probe(plan, tracks, ids, args)
            elif q == "suspects":
                value = suspects(tracks, ids, args.start, args.time)
            elif q == "stamps":
                value = stamps(plan, tracks, args.time)
            elif q == "spawns":
                value = [tracks.events[i] for i in ids]
            elif q == "route":
                value = {
                    i: dict(
                        **tracks.events[i],
                        path=tracks.paths[i],
                        hidden=tracks.hidden.get(i, []),
                        exit=tracks.ends[i],
                        spec=DATA["routes"][tracks.events[i]["route"]],
                    )
                    for i in ids
                }
            elif q == "state":
                value = snapshot(plan, args.time, tracks, ids)
                if args.svg:
                    from lab_svg import draw

                    draw(value, args.svg)
            elif q == "compare":
                value = coverage(plan, args.start, args.time, tracks, ids)
            elif q == "rank":
                value = rank(
                    plan, tracks, ids, args.start, args.time, args.name, args.slot
                )
            else:
                value = timeline(plan, args.time)
            out[label] = value
    print(
        json.dumps(
            out if q == "import" else dict(limit=LIMITS, result=out), ensure_ascii=False
        )
    )


if __name__ == "__main__":
    main()
