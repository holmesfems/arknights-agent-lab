"""Nominal movement, no combat. Continuous seconds with half-cell boundaries."""

from math import dist, floor
from seven_stage import Board, read
from lab_ice import HERE

DATA = read(HERE / "lab_data.json")
TILES = {
    (x, y): dict(
        tileKey="tile_" + kind,
        buildableType=build,
        heightType=h,
        passableMask=mask,
        glyph=g,
    )
    for x, y, kind, build, h, mask, g in DATA["tiles"]
}
CONTRACTS = {"five": (5,12), "seven": (9,10)}
RULES = {
    "enemy_atk_pct": 100,
    "enemy_def_flat": 200,
    "physical_taken": 0.4,
    "arts_taken": 0.4,
    "ally_hp_factor": 0.5,
    "ally_atk_factor": 0.5,
    "redeploy_factor": 1.75,
    "life": 1,
    "dp_per_second": 0.25,
    "extra_dp_max": 10,
    "caster_specialist_cost": 2,
    "disabled_known": [[4, 0], [5, 1], [8, 1], [9, 1], [9, 2], [5, 3]],
    "disabled_total": 6,
    "initial_glyph_overrides": [{"pos": [5, 3], "value": "Camp"}],
    "stamp_first": 20,
    "period": 40,
    "stamp_stun": 10,
    "knife_extra": 10,
    "guard_note": "重装配置後10秒スタン",
    "knife": "隣接4マス強制撤退",
    "camp_count": 2,
    "courier": "到達時に魚を追加",
}
for override in RULES["initial_glyph_overrides"]:
    TILES[tuple(override["pos"])]["glyph"] = override["value"]
# Percentages are deltas, separate from flat bonuses. Stacking order unverified.
MODS = {
    "旺財": dict(
        hp_pct=250,
        atk_pct=100,
        def_pct=80,
        def_flat=300,
        mass=2,
        block_extra=1,
        coins=2,
        targets=2,
        coin_radius=3.75,
        ability="銅貨消費後は近接",
    ),
    "浪裏玄跳": dict(
        hp_pct=150,
        atk_pct=200,
        def_flat=500,
        res=30,
        mass=5,
        block_extra=1,
        ability="字枠を泳ぐ。書刀無効。印字時スタン",
    ),
    "抜山": dict(
        hp_pct=70,
        atk_pct=90,
        def_pct=50,
        res=25,
        mass=2,
        ability="連結字枠の印字抑制、印字被ダメ20%、スタン・凍結・睡眠・誘導耐性",
    ),
    "操戈": dict(
        hp_pct=120, atk_pct=100, def_pct=100, ability="ブロック不可、他の敵を強化"
    ),
    "挟潮・来": dict(hp_pct=100, atk_pct=100, ability="空字枠に兵を書く"),
    "雲中墨賊・蝕": dict(
        atk_pct=100,
        def_pct=70,
        res=50,
        ability="飛行、文字回収後に減速・攻撃+150%・射程拡大",
    ),
    "餉事": dict(ability="中立、到達時DP回復と魚追加"),
    "真面目な「クヒツム」": dict(ability="地上移動"),
}


def adjusted(key):
    enemy = DATA["enemies"][key]
    base = enemy["base"]
    m = MODS[enemy["name"]]
    return dict(
        **enemy,
        local=m,
        estimate={
            "hp": round(base["max_hp"] * (1 + m.get("hp_pct", 0) / 100)),
            "atk": round(base["atk"] * (1 + RULES['enemy_atk_pct']/100 + m.get("atk_pct", 0) / 100)),
            "def": round(
                base["def"] * (1 + m.get("def_pct", 0) / 100)
                + RULES["enemy_def_flat"]
                + m.get("def_flat", 0)
            ),
            "res": base["magic_resistance"] + m.get("res", 0),
            "mass": base["mass_level"] + m.get("mass", 0),
        },
    )


def cell(p):
    return tuple(floor(x + 0.5) for x in p)


class Tracks:
    def __init__(self, plan):
        board = Board.from_tiles(TILES)
        self.events = {}
        self.paths = {}
        self.ends = {}
        self.board = board
        self.swims = {s["id"]: s for s in plan.get("swims", [])}
        self.hidden = {}
        self.walls = set(map(tuple, plan.get("walls", [])))
        controls = list(plan.get("controls", []))
        extra = [
            dict(t=t, enemy="enemy_10168_tjgly", route=20, origin="cai_fish")
            for t in plan.get("courier_exits", [])
        ]
        for i, e in enumerate(DATA["spawns"] + extra + plan.get("extra", [])):
            self.events[i] = dict(e, id=i, name=DATA["enemies"][e["enemy"]]["name"])
            self.build(i, controls)
        self.cages = []
        for cage in sorted(plan.get("cages", []), key=lambda c: c["t"]):
            t = cage["t"]
            hits = sorted(hit for hit in cage.get("hits", []) if hit >= t)
            end = min(
                cage["skill_end"] + 30,
                cage.get("remove", float("inf")),
                hits[2] if len(hits) >= 3 else float("inf"),
            )
            if not t <= cage["skill_end"] or end < t:
                raise ValueError("invalid cage interval")
            caught = []
            for i, e in self.events.items():
                pos = self.at(i, t)
                if (
                    pos
                    and not self.invulnerable(i, t)
                    and cell(pos) == tuple(cage["pos"])
                    and self.mode(i) == "WALK"
                    and e["name"] not in ("操戈", "餉事")
                    and i not in cage.get("exclude", [])
                ):
                    caught.append(i)
                    if end > t:
                        controls.append(dict(id=i, t=t, end=end, factor=0))
                        self.build(i, controls)
            self.cages.append(
                dict(t=t, end=end if caught else t, pos=cage["pos"], caught=caught)
            )

    def mode(self, i):
        return DATA["routes"][self.events[i]["route"]]["mode"]

    def build(self, i, controls):
        e = self.events[i]
        r = DATA["routes"][e["route"]]
        speed = DATA["speed"] * DATA["enemies"][e["enemy"]]["base"]["move_speed"]
        effects = [c for c in controls if c["id"] == i]
        if any(c["end"] <= c["t"] or not 0 <= c["factor"] <= 1 for c in effects):
            raise ValueError("invalid control")
        edges = sorted({c[k] for c in effects for k in ("t", "end")})
        t, p = e["t"], tuple(r["start"])
        segments = self.paths[i] = []
        visible = True
        for kind, v in r["steps"] + [["MOVE", r["end"]]]:
            if kind == "DISAPPEAR":
                visible = False
            elif kind == "APPEAR_AT_POS":
                visible, p = True, tuple(v)
            elif kind == "WAIT_FOR_SECONDS":
                if visible:
                    segments.append((t, t + v, p, p))
                t += v
            elif kind == "MOVE":
                q = tuple(v)
                path = (
                    [p, q] if r["mode"] == "FLY" else self.board.route(p, q, self.walls)
                )
                if not path:
                    raise ValueError(f"route {e['route']} disconnected {p} -> {q}")
                for dest in path[1:]:
                    while dist(p, dest) > 1e-9:
                        factor = min(
                            [1]
                            + [c["factor"] for c in effects if c["t"] <= t < c["end"]]
                        )
                        edge = next((x for x in edges if x > t), float("inf"))
                        duration = (
                            dist(p, dest) / (speed * factor) if factor else float("inf")
                        )
                        stop = min(edge, t + duration)
                        u = min(1, (stop - t) / duration)
                        new = tuple(a + (b - a) * u for a, b in zip(p, dest))
                        segments.append((t, stop, p, new))
                        t, p = stop, new
                    p = dest
            else:
                raise ValueError(kind)
        self.ends[i] = t

        if i in self.swims:
            self.apply_swim(i, speed, effects)

    def apply_swim(self, i, speed, effects):
        spec = self.swims[i]
        e = self.events[i]
        route = DATA["routes"][e["route"]]
        if e["name"] != "浪裏玄跳" or route != DATA["routes"][20]:
            raise ValueError("swims requires a lower-entry fish")
        occupied = {tuple(p) for p in spec["occupied"]}
        delay = spec.get("seconds_per_cell", 4)
        if delay <= 0:
            raise ValueError("positive swim time required")
        self.hidden[i] = []
        entry = next(
            (
                (lo, p)
                for _, p, lo, _ in self.dwell(e["t"], self.ends[i], [i])
                if p in self.board.glyphs and p not in occupied
            ),
            None,
        )
        if entry is None:
            return
        when, pos = entry
        path = self.board.swim_window(
            when, pos, tuple(route["end"]), 0.5, speed, delay, occupied
        )
        kept = []
        for a, b, p, q in self.paths[i]:
            if a >= when:
                break
            kept.append((a, min(b, when), p, q if b <= when else self.at(i, when)))
        for (a, p), (b, _) in zip(path, path[1:]):
            self.hidden[i].append((a, b, p))
            kept.append((a, b, p, p))
        t, p = path[-1]
        # Start from the estimated surfacing tile centre. No repeated dives.
        tail = self.board.route(p, tuple(route["end"]), self.walls)
        if not tail:
            raise ValueError("no exit after swimming")
        for dest in tail[1:]:
            while dist(p, dest) > 1e-9:
                rate = min(
                    [1] + [c["factor"] for c in effects if c["t"] <= t < c["end"]]
                )
                edge = min(
                    (c[k] for c in effects for k in ("t", "end") if c[k] > t),
                    default=float("inf"),
                )
                duration = dist(p, dest) / (speed * rate) if rate else float("inf")
                stop = min(edge, t + duration)
                q = tuple(
                    x + (y - x) * min(1, (stop - t) / duration) for x, y in zip(p, dest)
                )
                kept.append((t, stop, p, q))
                p, t = q, stop
            p = dest
        self.paths[i] = kept
        self.ends[i] = t

    def invulnerable(self, i, t):
        return any(a <= t < b for a, b, _ in self.hidden.get(i, []))

    def at(self, i, t):
        for a, b, p, q in self.paths[i]:
            if a <= t < b:
                return tuple(x + (y - x) * (t - a) / (b - a) for x, y in zip(p, q))
        return None

    def dwell(self, start, end, ids):
        # Split at every tile boundary, including fractional slowed segments.
        for i in ids:
            for a, b, p, q in self.paths[i]:
                if b <= start or a >= end:
                    continue
                cuts = {max(a, start), min(b, end)}
                for x, y in zip(p, q):
                    for k in range(floor(min(x, y) + 0.5), floor(max(x, y) + 0.5)):
                        t = a + (b - a) * (k + 0.5 - x) / (y - x)
                        if start < t < end:
                            cuts.add(t)
                cuts = sorted(cuts)
                for lo, h in zip(cuts, cuts[1:]):
                    if h > lo and not self.invulnerable(i, (lo + h) / 2):
                        yield i, cell(self.at(i, (lo + h) / 2)), lo, h
