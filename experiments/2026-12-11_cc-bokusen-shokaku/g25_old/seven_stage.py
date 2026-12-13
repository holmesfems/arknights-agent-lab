"""Offline stage-specific rules for JP CC v2 05-01. No emulator access.
Coordinates use x=col-1, y=6-row, so the upper exit is (4,-1).
"""
from collections import Counter, deque
from dataclasses import dataclass
from math import sqrt
import json
from pathlib import Path

CACHE = Path(__file__).resolve().parents[2] / "tmp" / "cc"
GROUPS = {"bashan", "thief1", "thief2", "frog", "fish"}
ROSTER = {
    "イネス": ((3, 0), "down", 2),
    "ウァン": ((1, 1), "right", 2),
    "マントラ": ((2, 1), "right", 3),
    "トラゴーディア": ((4, 1), "right", 3),
    "マゼラン": ((2, 2), "up", 1),
    "クロージャ": ((2, 3), "up", 2),
}
FISH = "enemy_10168_tjgly"
HEAVY = "enemy_10166_tjgdlb"
COURIER = "enemy_3012_tjgcb"
# The live contract overrides the base map directly below the upper exit.
NO_MANUAL_STONE = frozenset({(4, 0),(5,1),(8,1),(9,1),(9,2),(5,3)})
# In this opening the command center keeps its tile while respawning.
CENTER_TILE = (2, 0)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def xy(point):
    return point["col"] - 1, 6 - point["row"]


def adjacent(p):
    x, y = p
    return ((x-1,y), (x+1,y), (x,y-1), (x,y+1))


@dataclass(frozen=True, order=True)
class Spawn:
    t: float
    route: int
    enemy: str
    origin: str


def scheduler(level, groups=GROUPS, *, use_last=True):
    # This stage has one wave, without blockFragment or random spawn groups.
    wave, = level["waves"]
    start = wave["preDelay"]
    for f in wave["fragments"]:
        start += f["preDelay"]
        duration = 0
        for a in f["actions"]:
            if a["hiddenGroup"] and a["hiddenGroup"] not in groups:
                continue
            if a["blockFragment"] or a["randomSpawnGroupKey"] or a["actionType"] != "SPAWN":
                raise ValueError("unsupported scheduler action")
            for i in range(a["count"]):
                delay = a["preDelay"] + i * a["interval"]
                yield Spawn(start+delay, a["routeIndex"], a["key"], a["hiddenGroup"] or "base")
                duration = max(duration, delay if use_last else a["preDelay"])
        start += duration


def cells(grid, origin, facing):
    rows = grid.splitlines()
    ox, oy = next((r.index("◎"), i) for i,r in enumerate(rows) if "◎" in r)
    fx, fy = {"right":(1,0), "down":(0,1), "up":(0,-1), "left":(-1,0)}[facing]
    return {(origin[0]+(j-ox)*fx-(i-oy)*fy, origin[1]+(j-ox)*fy+(i-oy)*fx)
            for i,row in enumerate(rows) for j,c in enumerate(row) if c in "◎■"}


def bird_window(level, event, hits=(), speed=1.3):
    """First transfer. Input actual S2 hit times, not card placement times.
    Assume a refreshed 6s half-speed effect, no other debuffs or terrain theft.
    """
    if event.route not in (17,18,19):
        raise ValueError("expected second flock route")
    route = level["routes"][event.route]
    base = speed * level["options"]["moveMultiplier"]
    effects = sorted({x for t in hits if t >= event.t for x in (t,t+6)})
    pos, now = xy(route["startPosition"]), event.t
    for cp in route["checkpoints"]:
        kind = cp["type"]
        if kind == "MOVE":
            dest = xy(cp["position"])
            distance = abs(pos[0]-dest[0])+abs(pos[1]-dest[1])
            for end in [x for x in effects if x > now]+[float("inf")]:
                slowed = any(event.t <= t <= now < t+6 for t in hits)
                velocity = base * (.5 if slowed else 1)
                if distance <= (end-now)*velocity:
                    now += distance/velocity
                    break
                distance -= (end-now)*velocity
                now = end
            pos = dest
        elif kind == "WAIT_FOR_SECONDS":
            now += cp["time"]
        elif kind == "DISAPPEAR":
            leave = now
        elif kind == "APPEAR_AT_POS":
            return leave, now
        else:
            raise ValueError(kind)
    raise ValueError("missing transfer")


def frog_window(level, speed=.7, radius=2.5):
    """Route 24 before the first turn, assuming no slows or attack animation.
    Return times for right-side arrival, departure and first range on Trago.
    The second shot can be expended on a decoy before that range is reached.
    """
    event, = (e for e in scheduler(level) if e.route == 24)
    route = level["routes"][24]
    move, wait = route["checkpoints"]
    x,y = xy(move["position"])
    sx,sy = xy(route["startPosition"])
    if y != sy or move["type"] != "MOVE" or wait["type"] != "WAIT_FOR_SECONDS":
        raise ValueError("unexpected frog path")
    v = speed*level["options"]["moveMultiplier"]
    arrival = event.t+(sx-x)/v
    departure = arrival + wait["time"]
    tx,ty = ROSTER["トラゴーディア"][0]
    first_x = tx+sqrt((radius*1.5)**2-(ty-y)**2)
    return arrival,departure,departure+(x-first_x)/v


def coverage(cache=CACHE):
    for name,(origin,facing,slot) in ROSTER.items():
        profile = read(cache / f"p1_{name}.json")
        skill = profile["skills"][slot-1]["levels"][0]
        for active, spec in [(False,profile["range"]),(True,skill.get("range") or profile["range"])]:
            yield (name,active), cells(spec["grid"], origin, facing)


class Board:
    def __init__(self, level):
        self.level = level
        data = level["mapData"]
        self.tiles = {(j-1,i-1): data["tiles"][index]
                      for i,row in enumerate(data["map"]) for j,index in enumerate(row)}
        self.glyphs = {p: t["blackboard"][0]["valueStr"] for p,t in self.tiles.items()
                       if t["tileKey"] == "tile_character"}
        self._connect_glyphs()

    @classmethod
    def from_tiles(cls, tiles):
        """Build geometry only, for compact offline snapshots."""
        board = cls.__new__(cls)
        board.tiles = tiles
        board.glyphs = {p:t["glyph"] for p,t in tiles.items() if t.get("glyph")}
        board._connect_glyphs()
        return board

    def _connect_glyphs(self):
        self.components = {}
        for p in self.glyphs:
            if p in self.components:
                continue
            area, fringe = {p}, [p]
            while fringe:
                for n in adjacent(fringe.pop()):
                    if n in self.glyphs and n not in area:
                        area.add(n)
                        fringe.append(n)
            for n in area:
                self.components[n] = frozenset(area)

    def suppressed(self, heavies):
        return {p for h in heavies for p in self.components.get(h,())}

    def upper_waits(self, speed=0.7):
        """Nominal wait at the upper glyph, assuming no mountain or crowd control.
        Only accounts for the stationary portion, before considering kills.
        """
        for event in scheduler(self.level):
            if event.enemy != HEAVY or event.route not in (10, 23):
                continue
            route = self.level["routes"][event.route]
            move, wait, _ = route["checkpoints"]
            if move["type"] != "MOVE" or wait["type"] != "WAIT_FOR_SECONDS":
                raise ValueError("unexpected upper route")
            start, cell = xy(route["startPosition"]), xy(move["position"])
            if start[1] != cell[1]:
                raise ValueError("upper route is no longer straight")
            arrival = event.t + abs(start[0]-cell[0])/(speed*self.level["options"]["moveMultiplier"])
            yield event, cell, arrival, arrival+wait["time"]

    def print_at(self, glyphs, heavies, allies, *, surviving_blockers=()):
        # Occupancy must be sampled at the stamp, NOT at placement.
        blocked_by_heavy = self.suppressed(heavies)
        blocked_by_ally = self.suppressed(surviving_blockers)
        targets = self.glyphs.keys() - blocked_by_heavy - blocked_by_ally
        return {"mountains": {p for p in targets if glyphs.get(p) == "Highland"},
                "stun_seconds": {p:10 for p in allies if p in self.glyphs},
                "blocked_by_heavy": blocked_by_heavy,
                "blocked_by_ally": blocked_by_ally,
                "fortune": {p for p in targets if glyphs.get(p) == "Fortune"},
                "soldiers": {p:2 for p in targets if glyphs.get(p) == "Camp"}}

    def knife(self, target, allies, fish=()):
        if target not in self.glyphs:
            raise ValueError("not a glyph cell")
        return {"retreat": set(adjacent(target)) & set(allies),
                "removed": target not in fish}

    def route(self, start, end, walls=()):
        """Four-neighbour connectivity only. Not an exact steering trajectory."""
        q = deque([[start]])
        seen = {start}
        while q:
            path = q.popleft()
            if path[-1] == end:
                return path
            for n in adjacent(path[-1]):
                tile = self.tiles.get(n)
                if not tile or n in seen or n in walls or tile["passableMask"] != "ALL":
                    continue
                if tile["tileKey"] in ("tile_hole","tile_forbidden"):
                    continue
                seen.add(n)
                q.append(path+[n])
        return None

    def center_timeline(self, withdraw=None, cache=CACHE, *, heavies_at=None, center_blocks=True,
                        stamps=3):
        """Model only the command center and the *upper* Fortune tile.
        Stamps at gauge-full times, damage resolved before the glyph.
        """
        profile = read(cache / "p1_クロージャ.json")
        hp = full = int(profile["tokens"][0]["stats"]["max_hp"]*.5+.5)
        rules = {x["key"]:x["value"] for x in self.level["runes"][0]["blackboard"]}
        damage = int(rules["print_dmg_to_ally"])
        first = rules["print_sp"]-rules["print_initial_sp"]
        next_ready = 0
        events = [(first+40*i,"stamp") for i in range(stamps)]
        if withdraw is not None:
            times = [withdraw] if isinstance(withdraw,(int,float)) else withdraw
            events.extend((t,"withdraw") for t in times)
        for t,kind in sorted(events):
            if hp == 0 and t >= next_ready:
                hp = full
            if kind == "withdraw":
                if not hp:
                    raise ValueError("center absent")
                hp = 0
                next_ready = t+15
                continue
            if hp:
                hp = max(0, hp-damage)
                if not hp:
                    next_ready = t+15
            heavies = (heavies_at or {}).get(t, ())
            center = [(2,0)] if hp else []
            state = self.print_at(self.glyphs, heavies, center,
                                  surviving_blockers=center if center_blocks else ())
            yield t, hp, (0,0) in state["fortune"]

    def courier_exit(self, t):
        ref = next(e for e in self.level["enemyDbRefs"] if e["id"] == COURIER)
        gain = next(x["value"] for x in ref["overwrittenData"]["talentBlackboard"]
                    if x["key"]=="1.cost")
        a, = self.level["branches"]["cai_fish"]["phases"][0]["actions"]
        return int(gain), Spawn(t+a["preDelay"],a["routeIndex"],a["key"],"cai_fish")

    def stone_clear(self, cell, enemies, allies=()):
        """Manual stone occupancy only. Supply (spawn, current cell) pairs."""
        if cell == CENTER_TILE or cell in NO_MANUAL_STONE or cell in allies:
            return False
        for event, pos in enemies:
            if pos != cell:
                continue
            routes = "extraRoutes" if event.origin == "cai_fish" else "routes"
            if self.level[routes][event.route]["motionMode"] != "FLY":
                return False
        return True

    def stone_targets(self, cell, enemies, allies=(), unavailable=()):
        """Return a singleton automatic target or the empty set.

        User-observed priority for this stage. Supply additional contract
        restrictions in unavailable, and existing stones in allies.
        """
        unavailable = NO_MANUAL_STONE.union(unavailable, (
            p for p, tile in self.tiles.items() if tile["buildableType"] == "NONE"))
        enemies = list(enemies)
        allies = set(allies)
        def inside(p):
            return 0 <= p[0] <= 9 and 0 <= p[1] <= 5
        if not inside(cell) or cell in unavailable or not self.stone_clear(cell, enemies, allies):
            return set()
        occupied = {pos for _, pos in enemies}
        x, y = cell
        ordered = [(x,y-1), (x+1,y), (x,y+1), (x-1,y)]
        def rank(p):
            if p in occupied:
                return 0
            if p in unavailable:
                return 1
            return 2 if self.tiles[p]["heightType"] == "LOWLAND" else 3
        choices = [p for p in ordered if inside(p) and p != CENTER_TILE and p not in allies]
        return {min(choices, key=rank)} if choices else set()

    def fish_window(self, event, speed=1.2, seconds_per_cell=4, occupied=((5,3),)):
        """Estimated glyph arrival times, ending with the first exposed cell.
        Occupied glyphs interrupt swimming but do not block normal walking.
        """
        if event.enemy != FISH:
            raise ValueError("expected a fish spawn")
        routes = "extraRoutes" if event.origin == "cai_fish" else "routes"
        route = self.level[routes][event.route]
        if route != self.level["routes"][20]:
            raise ValueError("only the lower entry route is modeled")
        p = xy(route["startPosition"])
        distance = 0
        for cp in route["checkpoints"]:
            if cp["type"] != "MOVE":
                raise ValueError(cp["type"])
            n = xy(cp["position"])
            distance += abs(p[0]-n[0])+abs(p[1]-n[1])
            p = n
        return self.swim_window(event.t, p, xy(route["endPosition"]), distance,
                                speed * self.level["options"]["moveMultiplier"],
                                seconds_per_cell, occupied)

    def swim_window(self, spawn, p, end, distance, velocity, seconds_per_cell, occupied):
        # The extra route first passes a pre-written soldier glyph.
        # Walk past unavailable entry cells, then follow the connected
        # empty glyph chain while it leads toward the exit.
        while p in occupied:
            p = self.route(p, end)[1]
            distance += 1
        path = [p]
        while path[-1] in self.glyphs:
            options = [n for n in adjacent(path[-1])
                       if n in self.glyphs and n not in occupied and n not in path]
            if not options:
                break
            path.append(min(options, key=lambda n:len(self.route(n,end))))
        path.extend(self.route(path[-1],end)[1:])
        chain = []
        for cell in path:
            if cell not in self.glyphs or cell in occupied:
                break
            chain.append(cell)
        enter = spawn + (distance-.5)/velocity
        return [(enter+i*seconds_per_cell, cell) for i,cell in enumerate(path[:len(chain)+1])]

    def fortune_race(self, event, placed, target=(3,1), *, occupied=((5,3),)):
        """Hypothesis for a single fish. No simultaneous overwriting modeled.
        Times are game seconds. Do not extrapolate past the first exposed cell.
        """
        path = self.fish_window(event, occupied=occupied)
        if target in occupied or target not in self.glyphs:
            raise ValueError("not a blank glyph")
        for (start, cell), (end, _) in zip(path, path[1:]):
            if cell != target:
                continue
            if placed < start:
                status = "fortune_first"
                path = self.fish_window(event, occupied=(*occupied, target))
            elif placed < end:
                status = "fish_present"
            else:
                status = "fish_passed"
            return status, (start, end), path[-1]
        raise ValueError("target outside the swimming segment")


def stats(level, cache=CACHE):
    names = dict(maxHp="max_hp",atk="atk",moveSpeed="move_speed",magicResistance="magic_resistance", **{"def":"def"})
    for e in level["enemyDbRefs"]:
        db = read(cache / (e["id"]+".json"))["enemy"]
        s = dict(next(x for x in db["levels"] if x["level"]==e["level"])["stats"])
        overrides = (e.get("overwrittenData") or {}).get("attributes") or {}
        for key, label in names.items():
            v = overrides.get(key)
            if v and v["m_defined"]:
                s[label] = v["m_value"]
        yield e["id"], (db["name"],s)


if __name__ == "__main__":
    stage = read(CACHE/"jp-stage.json")
    board = Board(stage)
    enemies = dict(stats(stage))
    roster = dict(coverage())
    for event, cell, a, b in board.upper_waits(enemies[HEAVY][1]["move_speed"]):
        print("upper route",event.route,cell,round(a,2),round(b,2),
              "unimpeded wait overlaps", [t for t in range(20,300,40) if a <= t < b])
    for mode in (True, False):
        events = sorted(scheduler(stage,use_last=mode))
        print("last action" if mode else "first spawn only", len(events),
              [(n,next(e.t for e in events if e.route==n)) for n in (20,22,17,18,19)])
    print(Counter(enemies[e.enemy][0] for e in scheduler(stage)))
    gain, fish = board.courier_exit(70.73)
    print("DP",gain, "branch",fish)
    for time, pos in board.fish_window(fish, enemies[FISH][1]["move_speed"]):
        print(round(time,2),pos)
    for pos in [(6,0),(3,0),(3,1),(3,2),(4,2),(5,3)]:
        print(pos, sorted(board.components.get(pos,())),
              [name for name in ROSTER if pos in roster[name,True]])
