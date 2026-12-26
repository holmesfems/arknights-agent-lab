"""Deterministic combat for the observed loadout. No level or action coordinates embedded."""
from __future__ import annotations

from dataclasses import dataclass
from heapq import heappop, heappush
from math import ceil, floor
from random import Random
from typing import NamedTuple

from field import Defender, Flow, FPS, Tile, damage, footprint, frames


class Action(NamedTuple):
    f: int
    op: str
    name: str = ""
    pos: Tile | None = None
    facing: str | None = None

    def as_dict(self):
        return {k: v for k, v in self._asdict().items() if v is not None and v != ""}


def as_action(row):
    return Action(row["f"], row["op"], row.get("name", ""),
                  tuple(row["pos"]) if "pos" in row else None, row.get("facing"))


def price(unit, deployed):
    return floor(unit["cost"]*min(2, 1+deployed*.5))


def skill_delay(unit, initial=True):
    skill = unit["skill"]
    rate = 1+unit["talent"].get("sp_recovery_per_sec", 0)
    return ceil((skill["need"] - (skill["start"] if initial else 0))*FPS/rate - 1e-8)


@dataclass
class Unit(Defender):
    aim: int = 0
    facing: str = ""
    heal_area: set | None = None
    ready_at: int = 0
    sp_origin: int = 0
    sp_saved: float = 0
    ends: int = 0
    paid: int = 0

    def sp(self, f):
        s = self.spec["skill"]
        if not s:
            return 0
        rate = 1 + self.spec["talent"].get("sp_recovery_per_sec", 0)
        return min(s["need"]*s["charges"], self.sp_saved + max(0, f-self.sp_origin)*rate/FPS)

    def ready(self, f):
        s = self.spec["skill"]
        return bool(s) and f >= self.ends and f >= self.sp_origin and self.sp(f) >= s["need"] - 1e-8

    def cast(self, f, lock):
        s = self.spec["skill"]
        self.sp_saved = max(0., self.sp(f)-s["need"])
        self.ends = f + frames(max(0, s["duration"]))
        self.sp_origin = max(self.ends, f+frames(lock))


class Combat(Flow):
    def __init__(self, field, actions, *, detailed=True, samples=()):
        super().__init__(field, detailed=detailed)
        self.actions = tuple(actions)
        if any(a.f < 0 for a in self.actions) or any(a.f > b.f for a, b in zip(self.actions, self.actions[1:])):
            raise ValueError("input frames must be ordered and nonnegative")
        self.cursor = 0
        self.starts = self.case["start"]
        self.dp, self.dp_from = self.starts["cost"], 0
        self.respawns, self.n_placed = {}, {}
        self.impacts = []
        self.seq = 0
        self.caster_bonus = 0
        self.frames = []
        self.sample_at = set(samples)
        self.rng = Random(self.rules.crit_seed) if self.rules.crit_seed is not None else None
        self.box_hp = {tuple(b["pos"]): b["hp"] for b in self.case["boxes"]}
        self.static = {tuple(o["pos"]): (o, self.field.bits([tuple(o["pos"])]))
                       for o in [self.case["statue"], *self.case["boxes"]]}
        self.first_range = {}
        self.shots = {}
        self.postponed = {}

    def cost(self):
        return min(self.case["cap"], self.dp + (self.f-self.dp_from)/(self.case["dp_s"]*FPS))

    def fail(self, action, why):
        self.errors.append(dict(F=self.f, reason=why, action=action.as_dict()))

    def remove(self, defender, cause, enemy_id=None):
        if defender.name in self.units:
            self.respawns[defender.name] = self.f + frames(defender.spec["respawn"])
            if "atk" in defender.spec["talent"]:
                self.caster_bonus = 0
        super().remove(defender, cause, enemy_id)

    def apply(self, a):
        if a.op == "wait":
            self.log("wait_input")
            return
        name, p = a.name, a.pos
        u = self.units.get(name)
        if a.op == "deploy":
            if u or (name, p, a.facing) not in self.field.areas or p in self.defenders:
                return self.fail(a, "illegal position, name or direction")
            if len(self.units) >= self.starts["slots"] or self.respawns.get(name, 0) > self.f:
                return self.fail(a, "slots or redeploy cooldown")
            spec = self.case["units"][name]
            paid = price(spec, self.n_placed.get(name, 0))
            if self.cost() + 1e-8 < paid:
                return self.fail(a, "insufficient DP")
            self.dp, self.dp_from = self.cost()-paid, self.f
            self.n_placed[name] = self.n_placed.get(name, 0)+1
            skill = spec["skill"]
            u = Unit(name, p, spec, spec["hp"], aim=self.field.areas[name, p, a.facing],
                     facing=a.facing, heal_area=footprint(p, a.facing, skill.get("range", ())),
                     ready_at=self.f, sp_origin=self.f, sp_saved=skill.get("start", 0), paid=paid)
            self.units[name] = self.defenders[p] = u
            if self.rules.caster_buff:
                self.caster_bonus += u.spec["talent"].get("atk", 0)
            for e in self.live.values():
                self.contact(e)
            self.log("deploy", name=name, pos=p, facing=a.facing, dp=round(self.dp, 3))
        elif not u:
            return self.fail(a, "unit absent")
        elif a.op == "retreat":
            self.dp, self.dp_from = min(self.case["cap"], self.cost()+u.paid//2), self.f
            self.remove(u, "retreat")
            self.log("retreat", name=name, dp=round(self.dp, 3))
        elif a.op == "skill":
            if u.spec["skill"].get("mode") != "MANUAL" or not u.ready(self.f):
                return self.fail(a, "not ready or automatic")
            u.cast(self.f, 0)
            self.log("skill", name=name, ends=u.ends)
        else:
            self.fail(a, "unknown input")

    def fire(self, u, target, atk, kind, effect=None):
        self.seq += 1
        lag = max(1, frames(self.rules.hit_delay))
        heappush(self.impacts, (self.f+lag, self.seq, u, target, atk, kind, effect))
        if self.trace is not None:
            self.log("fire", name=u.name, target=target, kind=kind, effect=effect, atk=round(atk, 3))
        self.shots[u.name] = self.shots.get(u.name, 0)+1

    def heal_target(self, u):
        if u.spec["kind"] == "heal":
            candidates = (a for a in self.units.values() if a.hp < a.spec["hp"]
                          and self.field.bits([a.pos]) & u.aim)
        else:
            candidates = (a for a in self.units.values() if a.hp < a.spec["hp"] and a.pos in u.heal_area)
        return min(candidates, default=None, key=lambda a: a.hp/a.spec["hp"])

    def attacks(self, u):
        f, spec = self.f, u.spec
        if f < u.ready_at:
            return
        s = spec["skill"]
        params = s.get("params", {})
        kind = spec["kind"]
        atk = spec["atk"] * self.rules.player_atk_scale
        if kind == "arts":
            atk *= 1+self.caster_bonus
        interval = frames(spec["interval"])
        if kind == "heal" or ("heal_scale" in params and u.ready(f)):
            patient = self.heal_target(u)
            if patient:
                if s:
                    u.cast(f, self.rules.sp_lock)
                self.fire(u, patient.name, atk*params.get("heal_scale", 1), "heal")
                u.ready_at = f + interval
                return
            if kind == "heal":
                return
        # Blocked enemies first for their blocker, then nearest to the goal by route length.
        candidates = [e for e in self.live.values() if e.block is u or (u.aim & e.point.mask)]
        candidates.sort(key=lambda e: (e.block is not u, e.point.remaining, e.id))
        count = 1
        if f < u.ends:
            count = int(params["attack@max_target"])
            atk *= 1+params["atk"]
        targets = [e.id for e in candidates[:count]]
        if len(targets) < count and self.rules.target_statics:
            for pos, (_, mask) in self.static.items():
                if u.aim & mask and self.static_hp(pos) > 0:
                    targets.append(pos)
                    if len(targets) == count:
                        break
        if not targets:
            return
        u.ready_at = f + interval
        effect = None
        if "magic_resistance" in params and u.ready(f):
            u.cast(f, self.rules.sp_lock)
            effect = "ignition"
        elif self.rng and self.rng.random() < spec["talent"].get("prob", 0):
            atk *= spec["talent"]["atk_scale"]
            effect = "stun"
        for target in targets:
            self.fire(u, target, atk, kind, effect)

    def static_hp(self, pos):
        return self.statue_hp if pos == self.field.statue else self.box_hp[pos]

    def hostile_damage(self, e, u, atk, kind, effect):
        res = e.spec["res"] * (e.res_scale if self.f < e.debuff else 1)
        scale = 1.
        if self.rules.far_resist and self.statue_hp > 0 and e.point.zone and u.pos not in self.field.cross:
            scale -= self.field.aura["damage_resistance"]
        dealt = damage(atk, kind, e.spec["armor"], res) * scale
        e.hp -= dealt
        if effect == "stun":
            e.stun = self.f+frames(u.spec["talent"]["stun"])
            e.hit = max(e.hit, e.stun)
        if self.trace is not None:
            self.log("hit", id=e.id, name=u.name, scale=scale, amount=round(dealt, 2), hp=round(e.hp, 2))
        if e.hp <= 1e-7:
            self.resolve(e, "kill", u.name)

    def hit_object(self, pos, u, atk, kind):
        obj, _ = self.static[pos]
        amount = damage(atk, kind, obj["armor"], obj["res"])
        if pos == self.field.statue:
            if self.rules.self_protect and u.pos not in self.field.cross:
                amount *= 1-self.field.aura["damage_resistance"]
            self.statue_hp -= amount
        else:
            self.box_hp[pos] -= amount
            if self.rules.reflect and self.units.get(u.name) is u:
                u.hp -= amount*self.rules.reflect
                self.low[u.name] = min(self.low.get(u.name, u.hp), u.hp)
                if u.hp <= 0:
                    self.remove(u, "death")
        if self.static_hp(pos) <= 0:
            self.log("object_down", pos=pos, by=u.name)

    def land(self, u, target, atk, kind, effect):
        if kind == "heal":
            p = self.units.get(target)
            if p:
                p.hp = min(p.spec["hp"], p.hp+atk)
                self.log("heal", name=u.name, target=target, hp=round(p.hp, 2))
            return
        obj = isinstance(target, tuple)
        if (obj and self.static_hp(target) <= 0) or (not obj and target not in self.live):
            return
        if effect == "ignition":
            s = u.spec["skill"]["params"]
            if obj:
                x, y = target
            else:
                e = self.live[target]
                x, y = e.point.x, e.point.y
                e.debuff, e.res_scale = self.f+frames(s["duration"]), 1+s["magic_resistance"]
            for e in tuple(self.live.values()):
                if e.id != target and (e.point.x-x)**2+(e.point.y-y)**2 <= self.rules.splash**2:
                    self.hostile_damage(e, u, atk*s["atk_scale"], kind, effect)
            atk *= s["atk_scale"]+s["atk_scale_2"]
        if obj:
            self.hit_object(target, u, atk, kind)
        else:
            self.hostile_damage(self.live[target], u, atk, kind, effect)

    def player(self):
        while self.cursor < len(self.actions) and self.actions[self.cursor].f == self.f:
            self.apply(self.actions[self.cursor])
            self.cursor += 1
            if self.errors:
                return
        while self.impacts and self.impacts[0][0] <= self.f:
            self.land(*heappop(self.impacts)[2:])
        for u in self.units.values():
            self.attacks(u)

    def snapshot(self):
        if self.f in self.sample_at:
            units = {name: dict(hp=round(u.hp, 2), sp=u.sp(self.f), active=self.f < u.ends,
                                need=u.spec["skill"].get("need", 0), block=u.used)
                     for name, u in self.units.items()}
            self.frames.append(dict(t=self.f/FPS, dp=self.cost(), life=self.life, units=units,
                                    kills=self.kills, slots=self.starts["slots"]-len(units),
                                    enemies={e.id: (e.point.x, e.point.y, round(e.hp, 2)) for e in self.live.values()}))

    def run(self, until=240):
        result = super().run(until)
        result.update(frames=self.frames, executed=self.cursor, shots=self.shots, statue_hp=max(0, self.statue_hp))
        if result["win"] and self.cursor != len(self.actions):
            result.update(win=False, reason="unused_steps")
        return result
