"""Map and enemy-only simulation, no strategy and no device I/O."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from math import ceil, floor, hypot
from typing import NamedTuple

from extract import HERE, load

FPS = 30
DIRECTIONS = ("right", "down", "left", "up")
STEPS = ((1, 0), (0, 1), (-1, 0), (0, -1))
Tile = tuple[int, int]


def frames(seconds):
    return round(seconds * FPS)


def damage(atk, kind, armor, res):
    reduced = atk - armor if kind == "physical" else atk * (1 - res / 100)
    return max(atk * .05, reduced)


def path(grid, start, end):
    """Shortest connected road between required waypoints. No squeezing through corners."""
    start, end = tuple(start), tuple(end)
    q = deque([start])
    parent = {start: None}
    while q:
        x, y = p = q.popleft()
        if p == end:
            walk = []
            while p != start:
                walk.append(p)
                p = parent[p]
            return walk[::-1]
        for dx, dy in STEPS:
            a, b = v = x+dx, y+dy
            if (0 <= b < len(grid) and 0 <= a < len(grid[b])
                    and grid[b][a] in ".G" and v not in parent):
                parent[v] = p
                q.append(v)
    raise ValueError(f"unreachable waypoint {start}->{end}")


def rotate(x, y, facing):
    for _ in range(DIRECTIONS.index(facing)):
        x, y = -y, x
    return x, y


def footprint(pos, facing, offsets):
    """Input range rows increase upward, chart rows downward."""
    return {(pos[0]+dx, pos[1]+dy) for x, y in offsets for dx, dy in [rotate(x, -y, facing)]}


@dataclass(frozen=True)
class Rules:
    fences: bool = True
    statue: bool = True
    speed_scale: float = 1.0
    enemy_hp_scale: float = 1.0
    enemy_atk_scale: float = 1.0
    player_atk_scale: float = 1.0
    aura_speed_scale: float = 1.0
    summon_period: float | None = None     # 0 disables, None uses level override
    contact: float = .55
    reach: float = .12
    first_enemy_hit: float = .45          # seconds after first contact
    hit_delay: float = .35                # wind-up plus projectile approximation
    splash: float = 1.0
    crit_seed: int | None = None          # default: no favorable stun procs
    far_resist: bool = True
    self_protect: bool = False
    reflect: float = 0
    caster_buff: bool = True
    sp_lock: float = .8
    target_statics: bool = True


class Point(NamedTuple):
    x: float
    y: float
    remaining: float
    tile: Tile
    moving: bool
    zone: bool
    contact: tuple[Tile, ...]
    mask: int


class Spawn(NamedTuple):
    at: int
    serial: int
    key: str
    route: int


def pulses(wave, first):
    """Frames relative to a wave's activation. Ties preserve the raw action order."""
    items = []
    for a in wave["spawns"]:
        for i in range(a["count"]):
            delay = wave["pre"] + a["delay"] + i * a["interval"]
            items.append((frames(delay), a["key"], a["route"]))
    items.sort(key=lambda p: p[0])
    return tuple(Spawn(f, first+i, key, r) for i, (f, key, r) in enumerate(items))


class Field:
    def __init__(self, case=None, rules=Rules()):
        self.case = case if case is not None else load(HERE / "case.json")
        c, self.rules = self.case, rules
        self.grid = c["grid"]
        self.width = len(self.grid[0])
        self.goal = tuple(c["goals"][0])
        self.statue = tuple(c["statue"]["pos"])
        self.cross = footprint(self.statue, "right", [(0, 0), *STEPS])
        self.aura = c["statue"]["aura"]
        self.spawns, self.schedule = [], []
        for wave in c["waves"]:
            part = pulses(wave, len(self.spawns))
            self.schedule.append(part)
            self.spawns.extend(part)
        if not self.spawns or len(self.spawns) != c["start"]["total"]:
            raise ValueError("enemy count disagrees with the initial observation")
        self.rail = {}
        for sp in self.spawns:
            route = c["routes"][str(sp.route)]
            if tuple(route["end"]) != self.goal:
                raise ValueError("only one defense point is supported")
            if sp.route not in self.rail:
                self.rail[sp.route] = self._track(route, sp.key)
        # Conditional. The additional unit's precise launch point is not in the route table.
        self.rail[-1] = self._track(dict(start=self.statue, end=self.goal, points=[]), c["statue"]["summon"])
        reserved = {tuple(b["pos"]) for b in c["boxes"]} | {self.statue}
        self.legal = {kind: tuple((x, y) for y, row in enumerate(self.grid) for x, v in enumerate(row)
                                  if v == symbol and (x, y) not in reserved)
                      for kind, symbol in (("MELEE", "G"), ("RANGED", "H"))}
        self.areas = {}
        for name, unit in c["units"].items():
            for p in self.legal[unit["position"]]:
                for face in DIRECTIONS:
                    self.areas[name, p, face] = self.bits(footprint(p, face, unit["range"]))

    def bits(self, cells):
        return sum(1 << (y*self.width+x) for x, y in cells
                   if 0 <= x < self.width and 0 <= y < len(self.grid))

    def _point(self, x, y, remaining, moving):
        a, b = tile = floor(x+.5), floor(y+.5)
        nearby = sorted(((x-u)**2+(y-v)**2, (u, v))
                        for u in range(a-1, a+2) for v in range(b-1, b+2))
        contact = tuple(p for dist, p in nearby if dist <= self.rules.contact**2 + 1e-8)
        hit = self.bits((u, v) for _, (u, v) in nearby
                        if max(0, abs(x-u)-.5)**2 + max(0, abs(y-v)-.5)**2 <= self.rules.reach**2)
        return Point(x, y, remaining, tile, moving, tile in self.cross, contact, hit)

    def _track(self, route, key):
        """Compile an unblocked path once. Pauses during a block are applied by the engine."""
        speed = self.case["enemies"][key]["speed"] * self.case["movement"] * self.rules.speed_scale
        current = tuple(route["start"])
        x, y = current
        parts = []
        for cp in [*route["points"], dict(move=route["end"], offset=(0, 0))]:
            if "wait" in cp:
                parts.append((x, y, x, y, 0, frames(cp["wait"])))
                continue
            dest = tuple(cp["move"])
            for p in path(self.grid, current, dest) or [dest]:
                dx, dy = cp["offset"] if p == dest else (0, 0)
                xx, yy = p[0]+dx, p[1]+dy
                distance = hypot(xx-x, yy-y)
                if distance:
                    parts.append((x, y, xx, yy, distance, ceil(FPS*distance/speed - 1e-8)))
                x, y = xx, yy
            current = dest
        remaining = sum(part[4] for part in parts)
        out = []
        for x, y, u, v, distance, n in parts:
            if distance == 0:
                out.extend([self._point(x, y, remaining, False)] * n)
            else:
                for i in range(n):
                    f = i/n
                    out.append(self._point(x+(u-x)*f, y+(v-y)*f, remaining-distance*f, True))
                remaining -= distance
        if not out:
            raise ValueError("empty route")
        return tuple(out)


@dataclass
class Defender:
    name: str
    pos: Tile
    spec: dict
    hp: float
    used: int = 0


@dataclass
class Enemy:
    id: int
    route: int
    spec: dict
    track: tuple
    hp: float
    point: Point
    credit: float = 0.0
    block: Defender | None = None
    hit: int = 0
    fast_until: int = 0
    stun: int = 0
    debuff: int = 0
    res_scale: float = 1.0
    spawn: int = 0
    contact_F: int | None = None


class Flow:
    """A 30 Hz reference clock. Wave scheduler only handles this fixture's single fragments."""
    def __init__(self, field, *, detailed=True):
        self.field = field
        self.case, self.rules = field.case, field.rules
        self.life = self.original = self.case["start"]["hud_life"]
        self.f = 0
        self.wave = self.start = self.index = self.spawned = self.extra = self.kills = 0
        self.closed = None
        self.trace = [] if detailed else None
        self.errors, self.leaks, self.deaths = [], [], []
        self.live, self.resolved, self.defenders, self.units = {}, {}, {}, {}
        if self.rules.fences:
            for j, trap in enumerate(self.case["fences"]):
                p = tuple(trap["pos"])
                self.defenders[p] = Defender(f"fence{j+1}", p, trap, trap["hp"])
        self.statue_hp = self.case["statue"]["hp"] if self.rules.statue else 0
        period = self.rules.summon_period
        self.period = frames(self.case["statue"]["interval"] if period is None else period)
        self.next_add = self.period
        self.end = None
        self.peak, self.low = {}, {}
        self.log("wave", index=0)

    def log(self, event, **details):
        if self.trace is not None:
            self.trace.append({"F":self.f, "event":event, **details})

    def spawn(self, serial, key, route):
        spec = self.case["enemies"][key]
        track = self.field.rail[route]
        hp = spec["hp"] * self.case["enemy_hp_factor"] * self.rules.enemy_hp_scale
        e = Enemy(serial, route, spec, track, hp, track[0], spawn=self.f)
        self.live[serial] = e
        self.log("spawn", id=serial, route=route, code=spec["code"], hp=hp, pos=e.point.tile)

    def scheduler(self):
        """Run zero-duration transitions in the same tick. No speculative future spawns."""
        while self.wave < len(self.field.schedule):
            events = self.field.schedule[self.wave]
            w = self.case["waves"][self.wave]
            elapsed = self.f - self.start
            while self.index < len(events) and events[self.index].at <= elapsed:
                a = events[self.index]
                self.spawn(a.serial, a.key, a.route)
                self.spawned += 1
                self.index += 1
            last = events[-1].at if events else frames(w["pre"])
            if self.index < len(events) or elapsed < last:
                break
            if self.closed is None:
                if self.live and (w["cap"] < 0 or elapsed-last < frames(w["cap"])):
                    break
                self.closed = self.f + frames(w["post"])
            if self.f < self.closed:
                break
            self.wave += 1
            self.start, self.index, self.closed = self.f, 0, None
            self.log("wave", index=self.wave)
        if self.wave == len(self.field.schedule) and not self.live:
            if self.spawned == len(self.field.spawns):
                self.end = "cleared"
            return
        if self.period and self.statue_hp > 0 and self.f >= self.next_add:
            self.next_add += self.period
            self.spawn(len(self.field.spawns)+self.extra, self.case["statue"]["summon"], -1)
            self.extra += 1

    def resolve(self, e, event, by=None):
        if e.block:
            e.block.used -= 1
        del self.live[e.id]
        record = dict(F=self.f, id=e.id, route=e.route, code=e.spec["code"], event=event,
                      hp=round(max(0, e.hp), 2), pos=self.field.goal if event == "leak" else e.point.tile,
                      by=by, contact_F=e.contact_F)
        if event == "leak":
            self.life = max(0, self.life - e.spec["loss"])
            self.leaks.append(record)
        else:
            self.kills += 1
        self.resolved[e.id] = record
        if self.trace is not None:
            self.trace.append(record)

    def remove(self, defender, cause, enemy_id=None):
        del self.defenders[defender.pos]
        for other in self.live.values():
            if other.block is defender:
                other.block = None
        obj = dict(F=self.f, name=defender.name, pos=defender.pos, enemy=enemy_id, cause=cause)
        if defender.name in self.units:
            del self.units[defender.name]
            if cause == "death":
                self.deaths.append(obj)
        self.log("remove", **obj)

    def contact(self, e):
        if self.statue_hp > 0 and e.point.zone:
            e.fast_until = self.f + frames(self.field.aura["attri_duration"])
        if e.block or e.stun > self.f:
            return
        for pos in e.point.contact:
            u = self.defenders.get(pos)
            if u and u.used < u.spec["block"]:
                e.block = u
                e.hit = self.f + frames(self.rules.first_enemy_hit)
                u.used += 1
                self.peak[u.name] = max(self.peak.get(u.name, 0), u.used)
                if e.contact_F is None:
                    e.contact_F = self.f
                self.log("block", id=e.id, name=u.name, used=u.used, pos=pos)
                return

    def advance(self, e):
        if e.stun > self.f:
            return
        boosted = e.fast_until > self.f
        if e.block:
            if self.f >= e.hit:
                u = e.block
                boost = self.field.aura["attack_speed"] if boosted else 0
                e.hit = self.f + round(FPS*e.spec["interval"]*100/(e.spec["aspd"]+boost))
                u.hp -= damage(e.spec["atk"] * self.rules.enemy_atk_scale, "physical", u.spec["armor"], u.spec["res"])
                self.low[u.name] = min(self.low.get(u.name, u.hp), u.hp)
                self.log("wound", id=e.id, name=u.name, hp=round(u.hp, 2))
                if u.hp <= 0:
                    self.remove(u, "death", e.id)
            return
        if not e.point.moving and int(e.credit) and e.track[int(e.credit)-1].moving:
            self.log("wait", id=e.id, pos=e.point.tile)
        ratio = self.field.aura["move_speed"] * self.rules.aura_speed_scale if boosted and e.point.moving else 0
        e.credit += 1 + ratio
        if int(e.credit) >= len(e.track):
            self.resolve(e, "leak")
        else:
            e.point = e.track[int(e.credit)]

    def player(self):
        pass

    def snapshot(self):
        pass

    def run(self, until=240):
        for f in range(frames(until)+1):
            self.f = f
            # Movement over [f-1, f) precedes new arrivals and inputs at f.
            for e in tuple(self.live.values()):
                self.advance(e)
                if not self.life:
                    self.end = "lost"
                    break
            if self.end:
                break
            self.scheduler()
            if self.end:
                break
            for e in self.live.values():
                self.contact(e)
            self.player()
            if self.errors:
                self.end = "invalid"
                break
            self.snapshot()
        pending = [s.serial for s in self.field.spawns if s.serial not in self.resolved and s.serial not in self.live]
        left = [dict(id=e.id, route=e.route, code=e.spec["code"], pos=e.point.tile, hp=round(e.hp, 2),
                     remaining=round(e.point.remaining, 3)) for e in self.live.values()]
        loss = self.original - self.life
        return dict(win=self.end == "cleared" and self.life > 0 and not pending and not left and not self.errors,
                    reason=self.end or "timeout", F=self.f, life=self.life, loss=loss,
                    hp_loss=max(0, loss-self.case["shield"]), kills=self.kills, spawned=self.spawned, extra=self.extra,
                    waves=self.wave, leaks=self.leaks, deaths=self.deaths, left=left, pending=pending,
                    resolved=list(self.resolved.values()), peaks=self.peak, min_hp=self.low,
                    trace=self.trace, errors=self.errors)
