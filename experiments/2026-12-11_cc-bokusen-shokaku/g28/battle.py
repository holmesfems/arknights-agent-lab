"""Offline event/tick combat model. See BATTLE.md for assumptions and schema."""

import json
import random
import os
from heapq import heapify, heappop, heappush
from collections import Counter, defaultdict
from math import ceil, dist as _dist, isfinite
from pathlib import Path
import sys
sys.path.append(str(Path(__file__).resolve().parents[1]))

from battle_ops import OPS, cost, profile
from battle_stage import Stage
from lab_routes import CONTRACTS, DATA, RULES, TILES, adjusted, cell
from lab_team import BANNED
from seven_sim import Recovery
from seven_stage import cells

MODEL = json.loads(Path(__file__).with_suffix(".json").read_text(encoding="utf8"))

def dist(a,b):
    value=_dist(a,b)
    return .2 if abs(value-.2)<1e-12 else value

CENTER, CLONE, CAGE = "指揮センター", "水影", "彷徨の檻"
CLOSURE, INES, WANG = "クロージャ", "イネス", "ウァン"
MAG, TRAG, MANTRA = "マゼラン", "トラゴーディア", "マントラ"
ASH, MU, SUZU = "凛御シルバーアッシュ", "ミュルジス", "スズラン"
PRICES = dict(
    Stone=2,
    Drone=3,
    Knife=20,
    Center=0,
    Fortune=0,
    Highland=0,
    Copy=0,
    ResetCenter=0,
    ReleaseCage=0,
    RemoveStone=0,
    Clone=0,
)
DIRECTIONS = ("right", "down", "left", "up")


def damage(atk, kind, defense=0, res=0, scale=1):
    if kind == "physical":
        return max(atk * 0.05, atk - defense) * scale
    if kind == "arts":
        return max(atk * 0.05, atk * (1 - res / 100)) * scale
    if kind in ("true", "element"):
        return atk * scale
    raise ValueError("damage type")


def require(test, reason):
    if not test:
        raise ValueError(reason)


def position(p):
    require(
        len(p) == 2 and all(type(x) is int for x in p) and tuple(p) in TILES,
        "invalid coordinate",
    )
    return tuple(p)


def near(a, b, r=1):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1])) <= r


class Battle:
    def __init__(self, plan, diagnostic):
        self.plan = plan
        self.diagnostic = diagnostic
        self.errors, self.log, self.frames = [], [], []
        self.t = 0
        self.contract = plan.get("contract", "five")
        self.limit, self.dp = CONTRACTS[self.contract]
        self.cfg = dict(MODEL, **plan.get("model", {}))
        require(
            self.cfg.keys() == MODEL.keys()
            and all(isfinite(x) and x >= 0 for x in self.cfg.values()),
            "model",
        )
        require(type(self.cfg["cage_limit"]) is int and self.cfg["cage_hp"] > 0
                and type(self.cfg["cage_block"]) is int and self.cfg["cage_block"] > 0
                and type(self.cfg["coin_targets"]) is int and self.cfg["coin_targets"] >= 1,
                "cage or coin count")
        self.income = []
        require(all(type(self.cfg[k]) is int and 0 <= self.cfg[k] <= 8
                    for k in ("ground_layers","slow_cap")), "stone caps")
        require(max(self.cfg["spawn_interval"], self.cfg["fly_interval"]) < RULES["period"],
                "scheduler pause")
        require(type(self.cfg["stone_layers"]) is int and 1 <= self.cfg["stone_layers"] <= 4,
                "stone_layers")
        self.prices = {}
        self.loadout_keys = plan.get("modules", {})
        self.rec = Recovery(0, plan.get("phase", 0))
        require(0 <= self.rec.phase < 800, "phase")
        self.rng = random.Random(plan.get("seed", 0))
        self.pull_rng = random.Random("pull:"+str(plan.get("seed", 0)))
        self.load = dict(plan.get("loadout", {}))
        self.extra = plan.get("operators", {})
        for a in plan.get("events", []):
            if a["op"] in ("deploy", "skill"):
                self.load.setdefault(
                    a["name"],
                    next(
                        (
                            s["slot"]
                            for s in plan["events"]
                            if s["op"] == "skill" and s["name"] == a["name"]
                        ),
                        0,
                    ),
                )
        require(len(self.load) <= (7 if self.limit == 9 else 13), "squad limit")
        require(
            not self.extra.keys() & OPS.keys(), "cannot override built-in operators"
        )
        require(
            not self.loadout_keys.keys() - self.load.keys(),
            "module for unknown operator",
        )
        self.spec = {}
        for n, s in self.load.items():
            require(type(s) is int and s >= 0, "skill slot")
            if n in self.extra:
                data = self.extra[n]
                require(
                    isinstance(n, str) and n and not n.startswith(CAGE), "invalid name"
                )
                require(
                    n not in (CENTER, CAGE, CLONE)
                    and type(data["cost"]) is int
                    and data["cost"] >= 0
                    and data["defense"] >= 0
                    and data["block"] >= 0
                    and data["atk"] >= 0
                    and data["type"] in ("physical", "arts", "true", "heal", "none")
                    and data["tile"] in ("MELEE", "RANGED")
                    and data["cd"] >= 0
                    and data["interval"] > 0
                    and data["hp"] > 0
                    and s == data.get("slot", 0),
                    "custom operator",
                )
                self.spec[n] = (data, {**data, **data.get("skill", {})})
            else:
                module = plan.get("modules", {}).get(n)
                self.spec[n] = (
                    profile(n, s, module=module),
                    profile(n, s, True, module),
                )
        self.units, self.enemies = {}, {}
        self.used, self.ready = Counter(), Counter()
        self.shadow_end = 0
        self.stage = Stage({"base_transfer":self.cfg["base_transfer"], "ground_shortcuts": self.cfg["ground_shortcuts"],
                            "dive_radius": self.cfg["dive_radius"],
                            **plan.get("stage", {})})
        self.min_dp, self.min_slots = self.dp, self.limit
        self.kills, self.life = 0, RULES["life"]
        self.leaks, self.deaths, self.pending = [], [], []
        self.stats = defaultdict(Counter)
        self.windups = []
        self.credit = defaultdict(Counter)
        self.serial = 0
        self.center, self.back, self.shadow = None, None, set()
        self.beacon = None
        self.swapped = False
        self.stones, self.stock, self.last_stone = {}, 0, -100
        self.stone_due = {}
        self.drones = {}
        self.stage.drone_tiles = self.drones
        self.drone_targets = {}
        self.coins_in_flight = []
        require(type(self.cfg["coin_targets"]) is int and self.cfg["coin_targets"] >= 1,
                "coin_targets")
        self.born = len(DATA["spawns"])

    def record(self, event, **kw):
        self.log.append(dict(t=self.t, event=event, **kw))

    def error(self, reason, action):
        self.errors.append(dict(t=self.t, reason=str(reason), action=action))

    def slots(self):
        return (
            self.limit
            - int(self.t < self.shadow_end)
            - max(0, len(self.drones) - 1)
            - sum(u["slot_cost"] for u in self.units.values())
        )

    def price(self, n):
        if n == INES and self.load.get(n) == 3 and not self.used[n] and self.beacon is None:
            return 0
        if n in self.extra:
            return int(self.extra[n]["cost"] * min(2, 1 + self.used[n] * 0.5))
        if n in self.prices and not self.used[n]:
            return self.prices[n]
        price = cost(n, self.used[n], self.contract)
        if (
            self.contract == "five"
            and not self.used[n]
            and n in (MAG, MU)
            and (self.used[MAG] or self.used[MU])
        ):
            price += 2
        return price

    def pay(self, price, a):
        require(type(price) is int and price >= 0, "invalid price")
        require(a.get("cost", price) == price, "cost mismatch: expected " + str(price))
        left = self.dp - price
        if left < (
            self.spec[CLOSURE][0].get("floor", -3) if CLOSURE in self.load else 0
        ):
            if not self.diagnostic:
                raise ValueError("insufficient DP")
            self.error("insufficient DP (diagnostic overdraft)", a)
        return min(0, left) + max(0, left - RULES["extra_dp_max"])

    def create(self, n, pos, facing, base, price=0, token=False):
        self.serial += 1
        # A cage counts attacks by its prisoners, not ordinary HP damage.
        hp = base["hp"] if n.startswith(CAGE) else base["hp"] * RULES["ally_hp_factor"]
        initial = base.get("initial", 0)
        if base.get("job") == "先鋒" and "バグパイプ" in self.load:
            initial += 8
        u = dict(
            name=n,
            pos=pos,
            facing=facing,
            hp=hp,
            max_hp=hp,
            base=base,
            p=base,
            sp=min(initial, base.get("need", 0)),
            active=False,
            end=0,
            start=self.t, deployed=self.t,
            next=self.t,
            order=self.serial,
            cost=price,
            stun=0,
            speed=0,
            token=token,
            slot_cost=int(not token and n != "Lancet-2"),
            stolen=set(),
            pulse=self.t + 3 - self.cfg["mag_phase"],
        )
        self.units[n] = u
        self.refresh(u, base)
        self.record("deploy", name=n, pos=pos, dp=self.dp)
        return u

    def refresh(self, u, p):
        u["p"] = p
        u["area"] = cells(p.get("grid", "◎"), u["pos"], u["facing"])
        u["atk"] = p["atk"] * RULES["ally_atk_factor"]
        if (self.cfg["rhodes"] and CLOSURE in self.load
                and u["name"] in (CLOSURE, MANTRA, "Lancet-2")):
            bonus = .08 if self.spec[CLOSURE][0]["module"] == "X" else .04
            u["atk"] += bonus * u["base"]["atk"] * RULES["ally_atk_factor"]
        if (
            u["active"]
            and self.cfg.get("additive", True)
            and (p.get("job") != "先鋒" or self.cfg["vanguard_additive"])
            and (u["name"] != MANTRA or self.cfg.get("mantra_additive", False))
        ):
            u["atk"] += (p["atk"] - u["base"]["atk"]) * (1 - RULES["ally_atk_factor"])

    def remove(self, n, why):
        u = self.units.pop(n)
        if "caught" in u:
            self.stage.sealed.discard(u["pos"])
            for i in sorted(u["caught"]):
                e = self.enemies.get(i)
                if e and e["block"] == n:
                    self.record("unblock", id=i, name=n, reason=why)
                    e["block"] = None
        if n == CLONE:
            for child, other in list(self.units.items()):
                if other.get("duplicate"):
                    self.remove(child, "expire")
        if why == "death":
            self.deaths.append(dict(t=self.t, name=n))
        self.record(why, name=n, pos=u["pos"])
        if n == CENTER and self.center:
            self.back = self.t + 15
        if u["token"]:
            return
        # Actions and cooldown observations use the same centisecond clock.
        self.ready[n] = round(self.t + (
            u["base"]["cd"]
            * RULES["redeploy_factor"]
            * (u["base"].get("first_cd_factor", 1) if self.used[n] == 1 else 1)
        ), 2)
        if n == INES:
            self.beacon = u["pos"]
            self.shadow = cells(u["base"]["grid"], u["pos"], u["facing"])
            for e in self.enemies.values():
                e["weaken"] = e["aspd_loss"] = 0
        if n == CLOSURE:
            self.center = self.back = None
        if n == TRAG:
            for k in list(self.units):
                if k.startswith(CAGE):
                    self.remove(k, "expire")
        if n == WANG:
            self.stones.clear()
            self.stone_due.clear()
        if n == MAG:
            self.drones.clear()
            self.drone_targets.clear()
        for owner, child in [(CLOSURE, CENTER), (MU, CLONE)]:
            if n == owner and child in self.units:
                self.remove(child, "expire")

    def reserved(self):
        return (
            {u["pos"] for u in self.units.values()}
            | {self.center}
            | self.drones.keys()
            | self.stones.keys()
        )

    def action(self, a):
        n, op = a.get("name"), a["op"]
        allowed = {
            "deploy": {"name", "facing", "pos", "cost"},
            "retreat": {"name"},
            "skill": {"name", "slot"},
            "device": {"pos", "value", "cost", "facing"},
        }
        require(
            op in allowed and not (a.keys() - {"t", "op"} - allowed[op]),
            "invalid operation or fields",
        )
        if op == "device":
            require(
                a.get("cost", PRICES[a["value"]]) == PRICES[a["value"]],
                "device cost mismatch",
            )
            self.device(a)
            self.record("device", value=a["value"], pos=a["pos"], dp=self.dp)
        elif op == "deploy":
            pos = position(a["pos"])
            b = self.spec[n][0]
            require(
                n not in self.units and pos not in self.reserved(),
                "occupied or duplicate",
            )
            require(a["facing"] in DIRECTIONS, "facing")
            require(
                pos not in BANNED
                and (
                    "RANGED" if pos in self.stage.walls else TILES[pos]["buildableType"]
                )
                in ("ALL", b["tile"]),
                "illegal tile",
            )
            require(self.ready[n] <= self.t + 1e-7, "redeploy cooldown")
            price = self.price(n)
            if n == INES and self.load[n] == 3 and self.beacon is None and not self.used[n]:
                require(a.get("cost", 0) == 0, "shadow cost mismatch")
                require(self.slots() > 0 or not self.cfg["shadow_seconds"], "slots")
                self.shadow_end = self.t + self.cfg["shadow_seconds"]
                self.beacon = pos
                self.shadow = cells(b["grid"], pos, a["facing"])
                self.record("beacon", name=n, pos=pos)
                return
            require(self.slots() > 0 or n == "Lancet-2", "slots")
            self.dp = self.pay(price, a)
            self.min_dp = min(self.dp, self.min_dp)
            self.create(n, pos, a["facing"], b, price)
            self.stats[n]["deployments"] += 1
            self.used[n] += 1
            if n == INES and self.load[n] == 3:
                self.recall(self.units[n])
            if b.get("deploy_heal"):
                for ally in self.units.values():
                    if not ally["token"]:
                        ally["hp"] = min(ally["max_hp"], ally["hp"] + b["deploy_heal"])
            if n == WANG:
                self.stock = 7
            if b.get("job") == "重装":
                self.units[n]["stun"] = self.t + 10
            if self.center and near(self.center, pos):
                refund = ceil(price * self.units[CLOSURE]["p"].get("refund", 0))
                self.income.append((self.t + self.cfg["income_delay"], n, refund))
        elif op == "retreat":
            require(n in self.units and not self.units[n]["token"], "absent")
            price = self.units[n]["cost"]
            self.dp += price if n == "バグパイプ" else price // 2
            self.remove(n, "retreat")
        elif op == "skill":
            require(
                n in self.units and a["slot"] == self.load[n] and a["slot"] > 0,
                "absent or wrong slot",
            )
            u = self.units[n]
            b = u["base"]
            require(
                not b.get("auto")
                and b["need"] > 0
                and not u["active"]
                and self.t >= u["stun"],
                "locked or automatic",
            )
            if u["sp"] + 1e-6 < b["need"]:
                missing=b["need"]-u["sp"]
                rate=1.4 if b.get("job")=="補助" and SUZU in self.units else 1
                self.record("sp_shortfall",name=n,missing=round(missing,6),
                            earliest=round(self.t+missing/rate,6) if b.get("recovery")=="natural" else None)
                if not self.diagnostic:
                    raise ValueError("insufficient SP")
                self.error("insufficient SP (diagnostic cast)", a)
            self.cast(u)
        else:
            raise ValueError("unsupported operation")
        self.dp = min(self.dp, 99)
        self.min_dp = min(self.dp, self.min_dp)
        self.min_slots = min(self.slots(), self.min_slots)

    def recall(self, u):
        """S3. Approximate recall by a swept segment, without flight time."""
        a, b = self.beacon, u["pos"]
        self.shadow = set()
        self.beacon = None
        self.cast(u)
        dx, dy = b[0]-a[0], b[1]-a[1]
        def distance(p):
            t = max(0, min(1, ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/max(1, dx*dx+dy*dy)))
            return dist(p, (a[0]+dx*t, a[1]+dy*t))
        candidates = (e for e in self.visible() if distance(e["pos"]) <= 1.4+self.cfg["reach"])
        for e in sorted(candidates, key=lambda e: dist(a, e["pos"]))[:6]:
            self.hit(INES, e, 2*u["atk"], "physical")
            u["stolen"].add(e["id"])
            e.update(weaken=u["p"]["steal"], bind=max(e["bind"], self.t+u["p"]["bind"]))
            self.dp += u["p"]["dp_hit"]

    def cast(self, u):
        n = u["name"]
        p = self.spec[n][1]
        self.record("skill", name=n, sp=round(u["sp"], 2))
        self.stats[n]["casts"] += 1
        u.update(
            active=True,
            sp=0,
            next=self.t if self.cfg["reset_on_skill"] else u["next"],
            start=self.t,
            end=self.t + max(0, p["duration"]),
            paid=0,
            triggers=0,
        )
        self.refresh(u, p)
        if n == MAG and self.cfg["mag_reset"]:
            u["pulse"] = self.t + 3 - self.cfg["mag_phase"]
        if p.get("dp_cast"):
            self.income.append((self.t + self.cfg["income_delay"], n, p["dp_cast"]))
        if n == ASH and self.load[n] == 3:
            if not self.swapped:
                bench = [k for k in self.load if not self.used[k]]
                if self.contract == "five" and "Lancet-2" not in self.load:
                    bench.append("Lancet-2")
                if len(bench) >= 2:
                    lo, hi = min(bench, key=self.price), max(bench, key=self.price)
                    self.prices[hi], self.prices[lo] = self.price(lo), self.price(hi)
            self.swapped = True
        if n == WANG:
            self.stock = min(8, self.stock + 2)
        elif n == MU and self.load[n] == 3:
            self.split_clone()
        elif p["duration"] < 0 and p.get("recovery") == "natural":
            u["end"] = float("inf")
        if p.get("cage"):
            for e in self.targets(u):
                if e["burst"] > 0:
                    self.cage(cell(e["pos"]), u, e)
        m = self.units.get(MANTRA)
        if (
            m
            and m["active"]
            and m["p"].get("chain")
            and u["pos"] in m["area"]
            and m["triggers"] < 3
            and self.targets(m)
        ):
            m["triggers"] += 1
            for e in self.targets(m):
                self.paralyze(e, 2)

    def center_spawn(self):
        self.back = None
        self.create(
            CENTER,
            self.center,
            "up",
            dict(hp=3275, defense=432, res=0, atk=0, block=2, type="none"),
            token=True,
        )

    def device(self, a):
        v = a["value"]
        pos = position(a["pos"])
        price = PRICES[v]
        free = pos not in self.reserved()
        new = (
            self.dp
            if v in ("ResetCenter", "ReleaseCage", "RemoveStone", "Clone", "Copy")
            else self.pay(price, a)
        )
        if v in ("Clone", "Copy"):
            require(a.get("facing") in DIRECTIONS, "facing")
        if v == "Center":
            require(
                not self.center
                and CLOSURE in self.units
                and pos in self.units[CLOSURE]["area"]
                and free
                and pos not in BANNED
                and TILES[pos]["buildableType"] == "MELEE",
                "center tile",
            )
            self.center = pos
            self.center_spawn()
        elif v in ("ReleaseCage", "ResetCenter"):
            n = self.cage_name(pos) if v == "ReleaseCage" else CENTER
            require(n in self.units and self.units[n]["pos"] == pos, "missing " + n)
            self.remove(n, "retreat")
        elif v == "Stone":
            require(
                self.load.get(WANG) == 2
                and WANG in self.units
                and self.stock > 0
                and self.t - self.last_stone >= 3.9999,
                "stone unavailable",
            )
            require(
                free and pos not in BANNED and TILES[pos]["buildableType"] != "NONE",
                "stone tile",
            )
            occupied = {cell(e["pos"]) for e in self.visible()}
            require(
                not any(
                    not e["air"]
                    and dist(e["pos"], pos) <= self.cfg.get("stone_occupancy", 0.4)
                    for e in self.visible()
                ),
                "enemy on stone tile",
            )
            self.last_stone = self.t
            self.stock -= 1
            self.stones[pos] = {}
            x, y = pos
            options = [
                q
                for q in [(x, y - 1), (x + 1, y), (x, y + 1), (x - 1, y)]
                if q in TILES
                and 0 <= q[0] <= 9
                and q[1] >= 0
                and q not in self.reserved()
            ]

            def priority(q):
                if q in occupied:
                    return (0, min(dist(e["pos"], q) for e in self.visible())
                            if self.cfg["stone_nearest"] else 0)
                if q in BANNED or TILES[q]["buildableType"] == "NONE":
                    return (1, 0)
                return (2 if TILES[q]["heightType"] == "LOWLAND" else 3, 0)

            if options:
                self.stones[min(options, key=priority)] = {}
            for q, axes in self.stones.items():
                for axis in (0, 1):
                    line = {q}
                    for sign in (-1, 1):
                        z = list(q)
                        for _ in range(3):
                            z[axis] += sign
                            if tuple(z) not in self.stones:
                                break
                            line.add(tuple(z))
                    if len(line) > 1:
                        axes[axis] = max(axes.get(axis, 0), min(3, len(line)))
        elif v == "RemoveStone":
            require(pos in self.stones, "no stone")
            del self.stones[pos]
            self.stone_due.pop(pos, None)
        elif v == "Drone":
            require(
                self.load.get(MAG) == 1
                and MAG in self.units
                and len(self.drones) < 3
                and free
                and pos not in BANNED
                and (pos in self.stage.walls or TILES[pos]["buildableType"] != "NONE")
                and (not self.drones or self.slots() > 0),
                "drone unavailable",
            )
            self.drones[pos] = self.t
            if self.cfg["drone_pulse"] and self.load[MAG]==1:
                for enemy in self.visible():
                    if near(cell(enemy["pos"]),pos):
                        if self.units[MAG]["active"]:
                            enemy["bind"] = max(enemy["bind"], self.t + 2.5)
                        else:
                            enemy.update(slow=.2,slow_end=max(enemy["slow_end"],self.t+1))
            if self.cfg["coin_decoys"]:
                self.serial += 1
                self.drone_targets[pos] = dict(
                    name="ドローン@%d,%d" % pos, pos=pos, order=self.serial, drone=True,
                    exposed=self.t + self.units[MAG]["p"]["drone_stealth"],
                    p=dict(defense=200), hp=1000,
                )
        elif v == "Clone":
            require(
                MU in self.units
                and CLONE not in self.units
                and free
                and pos not in BANNED
                and pos in self.units[MU]["area"]
                and TILES[pos]["buildableType"] != "NONE",
                "clone tile or occupied",
            )
            self.create(
                CLONE,
                pos,
                a["facing"],
                dict(
                    hp=2000,
                    defense=257,
                    res=0,
                    atk=302,
                    block=1,
                    type="physical",
                    interval=1.5,
                    grid="◎",
                    air=False,
                ),
                token=True,
            )
        elif v == "Copy":
            require(
                CLONE in self.units
                and pos == self.units[CLONE]["pos"]
                and not self.units[CLONE].get("copy"),
                "no free clone",
            )
            u = self.units[CLONE]
            p = profile(MAG, 1).copy()
            p.update(atk=p["atk"] * 0.9, block=0)
            u.update(copy=True, facing=a["facing"])
            self.refresh(u, p)
        else:
            require(
                (free or v == "Knife") and self.stage.device(pos, v, self.t),
                "glyph unavailable",
            )
        self.dp = new

    def spawn(self, i, key, route, *, wave=False):
        a = adjusted(key)
        b, m, s = a["base"], a["local"], a["estimate"]
        e = dict(
            id=i,
            name=a["name"],
            t=self.t,
            route=route,
            hp=s["hp"],
            max_hp=s["hp"],
            atk=s["atk"],
            defense=s["def"],
            res=s["res"],
            need=1 + m.get("block_extra", 0),
            speed=b["attack_speed"],
            interval=b["base_attack_time"],
            life=b["life_point_reduce"],
            radius=b["range_radius"],
            coins=m.get("coins", 0),
            next=self.t+self.cfg["first_interval"]*b["base_attack_time"],
            block=None,
            bind=0,
            stun=0,
            slow=1,
            slow_end=0,
            nerve=0,
            burst=0,
            para=0,
            mark=0,
            aspd_loss=0,
            weaken=0,
            fragile=0,
            remaining=100,
            hidden=False,
            air=False,
            stolen=False,
        )
        self.stage.start(e)
        if wave and TILES.get(e["pos"], {}).get("tileKey") == "tile_start":
            e["_wait"] = self.cfg["gate_delay"]
        elif wave and TILES.get(e["pos"], {}).get("tileKey") == "tile_flystart":
            e["_wait"] = self.cfg["fly_gate"]
        self.enemies[i] = e
        self.record(
            "spawn",
            id=i,
            name=e["name"],
            pos=e["pos"],
            route=route if isinstance(route, int) else None,
        )
        mantra = self.units.get(MANTRA)
        if mantra and isinstance(route, int):
            starts = [tuple(DATA["routes"][x["route"]]["start"]) for x in DATA["spawns"]]
            if self.cfg["red_gate"]:
                starts = [p for p,tile in TILES.items() if tile["tileKey"]=="tile_start"]
            x, y = mantra["pos"]
            closest = min(starts, key=lambda p: abs(p[0] - x) + abs(p[1] - y))
            if tuple(DATA["routes"][route]["start"]) == closest:
                e["para_due"] = self.t + 0.1

    def effects(self, ops):
        for a in ops:
            op = a["op"]
            if op == "spawn":
                self.spawn(self.born, a["enemy"], a["route"])
                self.born += 1
            elif op == "dp":
                self.dp += a["amount"]
                self.record("income", amount=a["amount"])
            elif op == "absorb":
                self.record('absorb',id=a['id'], target=a['target'])
                self.enemies.pop(a["id"], None)
            elif "id" in a:
                e = self.enemies.get(a["id"])
                if not e:
                    continue
                if op == "damage":
                    self.hit("印字", e, a["amount"], "true")
                elif op == "stun":
                    e["stun"] = max(e["stun"], self.t + a["amount"])
            elif u := self.units.get(a["name"]):
                if op == "damage":
                    self.wound("印字", u, a["amount"], "true")
                elif op == "stun":
                    u["stun"] = self.t + a["amount"]
                elif op == "retreat":
                    self.remove(a["name"], "forced")

    def visible(self):
        return [
            e
            for e in self.enemies.values()
            if not e["hidden"] and e["pos"] is not None and e["life"]
        ]

    def overlaps(self, e, area):
        x, y = e["pos"]
        r = self.cfg.get("reach", 0.2)
        if e.get("range_key") != (x, y):
            e["range_key"] = (x, y)
            e["touch"] = {
                cell(p)
                for p in ((x, y), (x + r, y), (x - r, y), (x, y + r), (x, y - r))
            }
        return not area.isdisjoint(e["touch"])

    def in_range(self, e, u):
        return self.overlaps(e, u["area"])

    def affected(self, e, u):
        return self.in_range(e, u) if self.cfg["effect_touch"] else cell(e["pos"]) in u["area"]

    def targets(self, u):
        return [e for e in self.visible() if self.affected(e, u)]

    def hit(self, n, e, atk, kind, ignore=0):
        i = e["id"]
        if i not in self.enemies or e["hidden"]:
            return
        mult = RULES.get(kind + "_taken", 1) * (
            1 + e["fragile"] if kind in ("physical", "arts") else 1
        )
        if (kind == "element" or self.cfg["burst_all"]) and e["burst"] > 0 and n in self.units:
            mult *= self.units[n]["p"].get("burst_scale", 1)
        amount = damage(atk, kind, e["defense"], max(0, e["res"] - ignore), mult)
        effective = min(e["hp"], amount)
        e["hp"] -= effective
        self.stats[n]["effective"] += effective
        self.stats[n]["overkill"] += amount - effective
        self.credit[i][n] += effective
        if n in self.units and self.units[n]["active"]:
            self.stats[n]["skill_damage"] += effective
        self.record("hit", source=n, target=i, hp=round(e["hp"],2), amount=round(effective, 2), kind=kind)
        if e["hp"] <= 0:
            del self.enemies[i]
            self.record("kill", source=n, id=i, name=e["name"], pos=e["pos"])
            if i < len(DATA["spawns"]):
                self.kills += 1
            self.stats[n]["kills"] += 1
            if n in self.units:
                self.dp += self.units[n]["p"].get("dp_kill", 0)

    def wound(self, i, u, atk, kind):
        n = u["name"]
        if self.units.get(n) is not u:
            return
        p = u["p"]
        defense = p["defense"]
        if n == ASH and self.cfg["ash_trait"] and self.t-u["deployed"] >= 15:
            defense += 60
        if self.center and near(self.center, u["pos"]):
            defense *= self.units[CLOSURE]["p"].get("center_def", 1)
        if n.startswith(CAGE) and i not in u["caught"]:
            return
        amount = (
            1 if n.startswith(CAGE) else damage(atk, kind, defense, p.get("res", 0))
        )
        amount = min(amount, u["hp"])
        u["hp"] -= amount
        self.stats[n]["received"] += amount
        self.record("hit", source=i, target=n, hp=round(u["hp"],2), armor=defense, amount=round(amount, 2), kind=kind)
        if p.get("recovery") == "defense" and not u["active"]:
            u["sp"] = min(u["sp"] + 1, p["need"])
        if u["hp"] <= 0:
            self.remove(n, "death")

    def paralyze(self, e, count):
        if e["hidden"]:
            return
        m = self.units.get(MANTRA)
        chain = m and m["p"].get("chain") and self.affected(e, m)
        limit = 2 if chain else 3
        excess = max(0, e["para"] + count - limit)
        e["para"] = min(limit, e["para"] + count)
        self.record("paralyze", id=e["id"], count=count, left=e["para"], excess=excess)
        if chain and excess:
            e["jumps"] = e.get("jumps", 0) + excess
            self.jump(e, m)
            if self.cfg["no_jump_queue"]:
                e.pop("jumps", None)

    def jump(self, e, m):
        if self.t < e.get("jump_at", 0) or not e.get("jumps"):
            return
        others = [
            x for x in self.visible() if x is not e and dist(x["pos"], e["pos"]) <= self.cfg["jump_range"]
            and (not self.cfg["jump_in_area"] or self.affected(x,m))
        ]
        if not others:
            return
        other = min(others, key=lambda x: x['remaining'] if self.cfg["jump_priority"] else dist(e["pos"], x["pos"]))
        e["jumps"] -= 1
        e["jump_at"] = self.t + m["p"]["chain_interval"]
        for index,target in enumerate((e, other),1):
            if self.cfg["jump_flight"]:
                self.pending.append((self.t + index*self.cfg["jump_flight"],m,dict(type="element"),m["atk"]*m["p"]["chain"],[target]))
            else:
                self.hit(MANTRA, target, m["atk"] * m["p"]["chain"], "element")

    @staticmethod
    def cage_name(pos):
        return f"{CAGE}@{pos[0]},{pos[1]}"

    def cage(self, pos, u, source=None):
        name = self.cage_name(pos)
        if (
            pos not in TILES
            or pos in self.stage.walls
            or TILES[pos]["heightType"] != "LOWLAND"
        ):
            return
        if name not in self.units and pos in self.reserved():
            return
        caught = [
            e
            for e in self.visible()
            if ((cell(e["pos"]) == pos and (dist(e["pos"], pos) <= self.cfg["cage_center"]
                 or (self.cfg["cage_target"] and e is source)))
                or dist(e["pos"], pos) <= self.cfg["cage_radius"])
            and (e["name"] != "操戈" or self.cfg["block_soldier"])
            and (e["block"] in (None, name) or (
                self.cfg["takeover"] and e["block"] in self.units
                and not self.units[e["block"]]["token"]
            ))
        ]
        if not self.cfg["unlimited"]:
            caught = sorted(caught, key=lambda e: dist(e["pos"], pos))[:self.cfg["cage_block"]]
        if not caught and not self.cfg["cage_on_burst"]:
            return
        # Creation on a burst and a successful capture are separate hypotheses.
        old = self.units.get(name)
        if old and self.cfg["unlimited"]:
            new_ids = {e["id"] for e in caught} - old["caught"]
            if not new_ids:
                return
        if old:
            self.remove(name, "refresh")
        existing = [k for k in self.units if k.startswith(CAGE)]
        if self.cfg["cage_limit"] and len(existing) >= self.cfg["cage_limit"]:
            if self.cfg["cage_first"]:
                return
            self.remove(existing[0], "expire")
        # The skill describes a three-hit token. D02 f6300 shows 2/2 under
        # the HP contract. Convert its template to an integral hit budget
        # here; create() accepts an already resolved budget for tokens.
        budget = self.cfg["cage_hp"]
        if self.cfg["contract_cage"]:
            budget = ceil(budget * RULES["ally_hp_factor"])
        c = self.create(
            name,
            pos,
            "up",
            dict(hp=budget, defense=0, atk=0, block=sum(e["need"] for e in caught) if self.cfg["unlimited"] else self.cfg["cage_block"], type="none"),
            token=True,
        )
        c.update(
            expire=u["end"] + 30, caught={e["id"] for e in caught}, suppresses=self.cfg["cage_print"]
        )
        self.record("capture", pos=pos, ids=sorted(c["caught"]), capacity=c["p"]["block"])
        if self.stage.cfg["cage_seals"]:
            self.stage.sealed.add(pos)
        for e in caught:
            # A DOT can create a cage inside advance(), before movement.
            # Acquire its block immediately so a captured walker cannot dive.
            if e["block"] != name:
                self.record("block", id=e["id"], name=name)
            e["block"] = name
            if self.cfg["radial"]:
                d = dist(e["pos"], pos)
                if d > .2:
                    scale = self.pull_rng.uniform(0, .2) / d
                    e["pos"] = tuple(x+(y-x)*scale for x,y in zip(pos,e["pos"]))
                continue
            r = self.cfg["cage_spread"]
            e["pos"] = tuple(x + max(-r, min(r, y - x)) for x, y in zip(pos, e["pos"]))

    def nerve(self, e, value, u):
        if e["id"] not in self.enemies or e["burst"] > 0 or e["hidden"]:
            return
        p = u["p"]
        if e["name"] in ("抜山", "浪裏玄跳", "旺財") or (
            self.cfg["elite_traits"] and e["name"] in ("挟潮・来", "雲中墨賊・蝕")
        ):
            value *= p.get("element_elite", 1)
        e["nerve"] += value
        self.record("nerve", id=e["id"], delta=round(value,2), total=round(e["nerve"],2))
        if p.get("element_tick") and not e["mark"]:
            e["mark"] = self.t + 1
            e["dot"] = u["atk"] * p["element_tick"]
        if e["nerve"] >= 1000:
            self.record("burst", id=e["id"], pos=e["pos"])
            e.update(nerve=0, burst=10, mark=0)
            pos = cell(e["pos"])
            if p.get("cage"):
                self.cage(pos, u, e)
            self.hit(TRAG, e, 6000, "element")
            if e["hp"] > 0:
                self.paralyze(e, 3)

    def stones_fire(self):
        if WANG not in self.units or not self.stones:
            return
        w = self.units[WANG]
        p = w["p"]
        linked = Counter()
        for q, axes in list(self.stones.items()):
            if q not in self.stone_due:
                if not axes or not any(
                    dist(q, e["pos"])
                    <= (0.85 if e["air"] else self.cfg.get("trap_radius", 0.5))
                    for e in self.visible()
                ):
                    continue
                self.stone_due[q] = self.t + self.cfg["stone_delay"]
                self.record("stone_trigger", pos=q, due=self.stone_due[q])
            if self.t + 1e-8 < self.stone_due[q]:
                continue
            del self.stone_due[q]
            del self.stones[q]
            self.record("stone", pos=q)
            for e in self.visible():
                z = cell(e["pos"])
                levels = [
                    k
                    for d, k in axes.items()
                    if abs(q[1 - d] - e["pos"][1 - d])
                    <= self.cfg.get("line_radius", 0.8)
                    and abs(q[d] - z[d]) <= 3
                ]
                if levels:
                    k = max(levels)
                    self.hit(
                        WANG,
                        e,
                        w["atk"]
                        * p.get("stone_scale", 5.8)
                        * (1 + k * p.get("stone_bonus", 0)),
                        "arts",
                        k * p.get("stone_ignore", 0),
                    )
                    layers = self.cfg["stone_layers"]
                    if not e["air"] and self.cfg["ground_layers"]:
                        layers = self.cfg["ground_layers"]
                    if self.cfg["simultaneous_layers"] and layers > 1:
                        linked[e["id"]] += 1
                        if linked[e["id"]] == 1:
                            layers = 1
                        elif linked[e["id"]] == 2:
                            layers += layers - 1
                    self.record("slow", id=e["id"], pos=q, layers=layers, until=self.t+p["stone_time"])
                    e.setdefault("stone_slows", []).extend([self.t + p["stone_time"]] * layers)

    def attack(self, u):
        p, n = u["p"], u["name"]
        if p["type"] == "none" or self.t < u["stun"] or self.t + 1e-8 < u["next"]:
            return
        if p["type"] == "heal":
            allies = [
                v
                for v in self.units.values()
                if v["pos"] in u["area"] and v["hp"] < v["max_hp"] and not v["token"]
            ]
            if not allies:
                return
            v = min(allies, key=lambda v: v["hp"] / v["max_hp"])
            v["hp"] = min(v["max_hp"], v["hp"] + u["atk"])
            self.record("heal", source=n, target=v["name"])
        else:
            targets = [
                e
                for e in self.visible()
                if (not e["air"] or p.get("air"))
                and (
                    e["block"] == n
                    or self.in_range(e, u)
                    or n == CLOSURE
                    and u["active"]
                    and self.reinforced(e)
                )
            ]
            if not targets:
                return
            targets.sort(
                key=lambda e: (
                    e["block"] != n,
                    n == TRAG and u["active"] and e["burst"] > 0,
                    e["remaining"],
                    e["id"],
                )
            )
            picks = targets[: p.get("targets", 1)]
            if p.get("splash"):
                picks.extend(
                    e
                    for e in targets[len(picks) :]
                    if dist(picks[0]["pos"], e["pos"]) <= p["splash"]
                )
            delay = p.get("delay", self.cfg["delay"])
            launch = self.t + min(delay, self.cfg["ally_windup"])
            travel = self.cfg["shot_travel"] if (n == TRAG or (
                self.cfg["shot_range"] and p.get("tile") == "RANGED")) else 0
            if travel:
                delay = self.cfg["shot_windup"]
                launch = self.t + delay
            for group in ([[e] for e in picks] if travel else [picks]):
                impact = self.t + delay + travel * dist(group[0]["pos"], u["pos"])
                shot = (impact, u, p, u["atk"], group)
                self.record("attack", name=n, targets=[e["id"] for e in group],
                            launch=launch, impact=impact)
                if launch > self.t:
                    self.windups.append((launch, shot))
                else:
                    self.pending.append(shot)
            if n != INES or self.load[n] != 3:
                self.dp += p.get("dp_hit", 0)
            if p.get("recovery") == "attack" and not u["active"]:
                u["sp"] = min(p["need"], u["sp"] + 1)
        self.stats[n]["attacks"] += 1
        speed = p.get("speed", 100)
        if p.get("steal_speed"):
            u["speed"] = min(p["steal_cap"], u["speed"] + p["steal_speed"])
        start = u["next"] if self.cfg["attack_carry"] and self.t - u["next"] < 0.099999 else self.t
        u["next"] = start + p["interval"] * speed / (speed + u["speed"])

    def reinforced(self, e):
        v = self.units.get(e["block"])
        return v and self.center and near(self.center, v["pos"])

    def land(self):
        preparing, self.windups = self.windups, []
        for launch, shot in preparing:
            _, unit, profile_at_start, _, _ = shot
            if (self.units.get(unit["name"]) is not unit or unit["stun"] > self.t
                    or (unit["p"] is not profile_at_start and unit["active"]
                        and self.cfg["reset_on_skill"])):
                self.record("interrupted", name=unit["name"])
            elif launch <= self.t + 1e-8:
                self.pending.append(shot)
            else:
                self.windups.append((launch, shot))
        queue, self.pending = self.pending, []
        for t, u, p, atk, targets in queue:
            if self.t + 1e-8 < t:
                self.pending.append((t, u, p, atk, targets))
                continue
            n = u["name"]
            for e in targets:
                i = e["id"]
                if i not in self.enemies or e["hidden"]:
                    continue
                power = atk
                if n == INES:
                    if self.load[n] == 3:
                        self.dp += p.get("dp_hit", 0)
                    power += p["steal"] * len(u["stolen"] & self.enemies.keys())
                    if self.units.get(n) is u:
                        if i not in u["stolen"]:
                            u["stolen"].add(i)
                            e.update(weaken=p["steal"], bind=self.t + p["bind"])
                        if u["active"]:
                            delta = min(
                                p["steal_speed"], p["steal_cap"] - e["aspd_loss"]
                            )
                            e["aspd_loss"] += delta
                elif n == CLOSURE and self.reinforced(e):
                    power *= 1.5
                elif n == CLONE and self.units.get(MU, {}).get("active"):
                    e["bind"] = self.t + 1.5
                    power *= 1.5
                elif p.get("bind"):
                    e["bind"] = max(e["bind"], self.t + p["bind"])
                if p.get("slow_time"):
                    if p["slow"] == 0.2:
                        e.update(slow=0.2, slow_end=max(e["slow_end"], self.t + p["slow_time"]))
                    else:
                        e.setdefault("percent_slows", {})[n] = (p["slow"], self.t + p["slow_time"])
                if p.get("stun") and e["name"] != "抜山":
                    e["stun"] = self.t + p["stun"]
                if p.get("element"):
                    for x in self.visible():
                        if dist(x["pos"], e["pos"]) <= (self.cfg["nerve_splash"] if n==TRAG and self.load[n]==3 else p["element_radius"]):
                            add = .03 if n == TRAG and self.cfg["trago_potential"] >= 3 else 0
                            self.nerve(x, power * (p["element" if x is e else "element_near"] + add), u)
                for _ in range(p.get("hits", 1)):
                    self.hit(n, e, power, p["type"])

    def split_clone(self):
        # Approximate S3 ranged copies on adjacent free high tiles.
        origin = self.units.get(CLONE)
        if not self.cfg["coin_decoys"] or not origin or not origin.get("copy"):
            return
        x, y = origin["pos"]
        for q in [(x+1,y), (x-1,y), (x,y+1), (x,y-1)]:
            if q in BANNED or q in self.reserved() or TILES.get(q, {}).get("buildableType") != "RANGED":
                continue
            copy = self.create("水影分身@%d,%d" % q, q, origin["facing"], origin["p"], token=True)
            copy.update(duplicate=True, expire=self.t + 25)

    def coin_impacts(self):
        pending, self.coins_in_flight = self.coins_in_flight, []
        for due, i, u, atk in pending:
            if due > self.t + 1e-8:
                self.coins_in_flight.append((due, i, u, atk))
            elif not self.hostile_hit(i, u, atk, "physical"):
                self.record("coin_miss", id=i, target=u["name"])

    def hostile_hit(self, i, u, atk, kind):
        if u.get("drone"):
            pos = u["pos"]
            if self.drone_targets.get(pos) is not u:
                return False
            amount = damage(atk, kind, u["p"]["defense"])
            u["hp"] -= amount
            self.record("hit", source=i, target=u["name"], amount=amount, kind=kind)
            if u["hp"] <= 0:
                del self.drone_targets[pos], self.drones[pos]
                self.record("death", name=u["name"], pos=pos)
        elif self.units.get(u["name"]) is u:
            self.wound(i, u, atk, kind)
        else:
            return False
        return True

    def hostile(self, e):
        tr = self.units.get(TRAG)
        speed = max(20, e["speed"] - e["aspd_loss"]
                    + (tr["p"]["burst_aspd"] if tr and e["burst"] > 0 else 0))
        if self.cfg["dynamic_speed"] and self.t < e["next"]:
            e["next"] = self.t + (e["next"]-self.t) * e.get("last_speed",speed)/speed
            e["last_speed"] = speed
        if self.t < e["stun"] or e.get("stealing"):
            e.pop("swing", None)
            return
        if "swing" not in e and self.t < e["next"]:
            return
        n = e["name"]
        r = e["radius"]
        if n == "旺財":
            r = self.cfg.get("coin_radius", 3.75) if e["coins"] else 0
        if e["stolen"]:
            r += 1
        targets = [
            u
            for u in self.units.values()
            if u["name"] == e["block"]
            or (
                r > 0
                and "caught" not in u
                and not u["p"].get("stealth")
                and dist(u["pos"], e["pos"]) <= r
            )
        ]
        if r and self.drone_targets:
            targets.extend(u for u in self.drone_targets.values() if self.t >= u["exposed"]
                           and dist(u["pos"], e["pos"]) <= r)
        ridge = self.stage.ridges.get(e.get("ridge"))
        if ridge and e["block"] == ridge["name"]:
            targets = [ridge]
        if not targets:
            e.pop("swing", None)
            return
        if not ridge:
            targets.sort(
                key=lambda u: (u["name"] == e["block"], u["p"].get("taunt", 0), u["order"]),
                reverse=True,
            )
        if "swing" not in e:
            if (self.cfg["retaliate_aim"] and tr and self.in_range(e,tr)
                    and (not e["para"] or self.cfg["retaliate_cancel"])):
                self.nerve(e, tr["p"]["element_retaliate"], tr)
                if e["hp"] <= 0:
                    return
            e["last_speed"] = speed
            interval = e["interval"] * 100 / speed
            if e["coins"] and self.cfg["coin_interval"]:
                interval = self.cfg["coin_interval"] * 100 / speed
            if self.cfg["speed_round"]:
                interval = round(interval*30)/30
            e["next"] = self.t + interval
            windup = self.cfg["coin_windup" if e["coins"] else "windup"]
            e["stop"] = self.t + windup * (100/speed if self.cfg["swing_scaled"] else 1)
            count = self.cfg["coin_targets"] if e["coins"] else (1 if self.cfg["lock_target"] else None)
            e["swing"] = targets[:count]
            if ridge or e["coins"]:
                self.record("aim", id=e["id"], target=targets[0]["name"], pos=e["pos"])
        if e["stop"] > self.t + 1e-8:
            return
        targets = [x for x in e.pop("swing") if any(x is current for current in targets)]
        if not targets:
            return
        if not self.cfg["retaliate_aim"] and tr and self.in_range(e, tr) and (self.cfg["retaliate_cancel"] or not e["para"]):
            self.nerve(e, tr["p"]["element_retaliate"], tr)
            if e["hp"] <= 0:
                return
        if e["para"]:
            m = self.units.get(MANTRA)
            if not m or self.rng.random() >= m["p"]["retain"]:
                e["para"] -= 1
            e["stop"] = self.t + self.cfg["cancel_pause"]
            self.record("cancel", id=e["id"], resume=e["stop"], left=e["para"])
            if m:
                self.hit(MANTRA, e, m["atk"] * m["p"]["paralyze"], "element")
            return
        atk = max(0, e["atk"] - e["weaken"]) * (2.5 if e["stolen"] else 1)
        if ridge:
            self.stage.strike(ridge, e["id"], atk, self.t)
            if ridge["pos"] not in self.stage.walls:
                for other in self.enemies.values():
                    if other.get("ridge") == ridge["pos"]:
                        other.pop("ridge")
                        other["block"] = None
                        other.pop("swing", None)
                        self.record("unblock", id=other["id"], name=ridge["name"])
            return
        if e["coins"]:
            atk *= self.cfg["coin_scale"]
            e["coins"] -= 1
            for u in targets:
                due = self.t + self.cfg["coin_projectile"]
                self.record("coin", id=e["id"], target=u["name"], due=due, left=e["coins"])
                self.coins_in_flight.append((due, e["id"], u, atk))
            if not self.cfg["coin_projectile"]:
                self.coin_impacts()
        else:
            self.hostile_hit(e["id"], targets[0], atk, "arts" if n == "挟潮・来" else "physical")

    def advance(self, dt):
        t = self.t
        self.dp = min(99, self.rec.advance(self.dp, round(t * 100)))
        while self.income and t + 1e-8 >= self.income[0][0]:
            _, source, amount = self.income.pop(0)
            self.dp = min(99, self.dp + amount)
            if amount:
                self.record("income", name=source, amount=amount)
        if self.back and t >= self.back:
            self.center_spawn()
        for n, u in list(self.units.items()):
            if t >= u.get("expire", float("inf")):
                self.remove(n, "expire")
                continue
            p = u["p"]
            elapsed = dt
            if n == ASH and self.cfg["ash_trait"]:
                # Integrate each side of the 15 s boundary separately.
                late = min(dt, max(0, t-u["deployed"]-15))
                u["hp"] = min(u["max_hp"], u["hp"]+.015*u["max_hp"]*(dt+late))
            if u["active"]:
                if p.get("dp_total"):
                    paid = min(
                        p["dp_total"],
                        int((t - u["start"] + 1e-7) * p["dp_total"] / p["duration"]),
                    )
                    self.dp += paid - u["paid"]
                    u["paid"] = paid
                if t + 1e-8 >= u["end"]:
                    elapsed = max(0, t - u["end"])
                    u.update(active=False, speed=0)
                    self.refresh(u, u["base"])
                    if n == MAG:
                        self.drones.clear()
                        self.drone_targets.clear()
                    if n == INES:
                        for e in self.enemies.values():
                            e["aspd_loss"] = 0
                    self.record("end", name=n)
            if not u["active"] and u["base"].get("recovery") == "natural":
                p = u["base"]
                rate = 1.4 if p.get("job") == "補助" and SUZU in self.units else 1
                u["sp"] = min(p["need"], u["sp"] + elapsed * rate)
                if p.get("auto") and u["sp"] >= p["need"] and t >= u["stun"]:
                    self.cast(u)
            elif (
                not u["active"]
                and p.get("auto")
                and p.get("need")
                and u["sp"] >= p["need"]
                and t >= u["stun"]
            ):
                self.cast(u)
            if u["p"].get("regen"):
                for v in self.units.values():
                    if not v["token"] and v["pos"] in u["area"]:
                        v["hp"] = min(
                            v["max_hp"], v["hp"] + u["atk"] * u["p"]["regen"] * dt
                        )
        tr = self.units.get(TRAG)
        mag = self.units.get(MAG)
        pulse = mag and self.load[MAG] == 1 and t >= mag["pulse"]
        if pulse:
            binding = mag["active"] or (self.cfg["mag_last"] and mag["end"]>0
                                       and mag["pulse"] <= mag["end"]+1e-7)
            if self.cfg["mag_passive_reset"] and binding and not mag["active"]:
                mag["pulse"] = t
            self.record("pulse", name=MAG, binding=binding)
            mag["pulse"] += 3
        for i, e in list(self.enemies.items()):
            if i not in self.enemies:
                continue
            z = cell(e["pos"])
            m = self.units.get(MANTRA)
            if "para_due" in e and t + 1e-8 >= e["para_due"]:
                e.pop("para_due")
                self.paralyze(e, 1)
            if (
                e.get("jumps")
                and m
                and m["active"]
                and self.affected(e, m)
                and not e["hidden"]
            ):
                self.jump(e, m)
                if i not in self.enemies:
                    continue
            rate = tr["p"]["burst_rate"] if tr and self.affected(e, tr) else 1
            e["burst"] = max(0, e["burst"] - dt * rate)
            if tr and e["mark"] and t >= e["mark"]:
                e["mark"] += 1
                self.nerve(e, e["dot"], tr)
                if i not in self.enemies:
                    continue
            if (
                pulse
                and not e["hidden"]
                and ((z in mag["area"] if self.cfg["mag_center"] else self.affected(e, mag))
                     or any(near(z, d) for d in self.drones))
            ):
                start = mag["pulse"] - 3 if self.cfg["mag_retro"] else t
                if binding:
                    e["bind"] = max(e["bind"], start + 2.5)
                    if self.cfg["mag_ends_slow"] and not mag["active"]:
                        e.update(slow=0.2, slow_end=max(e["slow_end"], start + 1))
                else:
                    e.update(slow=0.2, slow_end=max(e["slow_end"], start + 1))
            factor = e["slow"] if t <= e["slow_end"] else 1
            if "percent_slows" in e:
                for multiplier, end in e["percent_slows"].values():
                    if t <= end:
                        factor *= multiplier
            if e.get("stone_slows"):
                # Effects active on [impact, expiry) govern movement over [t-dt,t).
                at = t-dt+1e-8 if self.cfg["interval_slow"] else t
                e["stone_slows"] = [v for v in e["stone_slows"] if v > at]
                factor *= 0.5 ** min(len(e["stone_slows"]), self.cfg["slow_cap"] or len(e["stone_slows"]))
                if len(e["stone_slows"]) >= 2:
                    factor = (
                        min(factor, self.cfg.get("paired_slow", 0.10))
                        if e["air"]
                        else min(factor,self.cfg["ground_pair"])
                    )
            touch = self.cfg["aura_touch"] and not e["hidden"]
            if z in self.shadow or (self.shadow and touch and self.overlaps(e, self.shadow)):
                factor *= 0.7
            e["fragile"] = 0
            for n in (INES, SUZU, ASH):
                u = self.units.get(n)
                if u and (z in u["area"] or (touch and self.in_range(e, u))):
                    factor *= u["p"]["aura"]
                    if factor < 1 or n == ASH:
                        e["fragile"] = max(e["fragile"], u["p"]["fragile"])
            if self.cfg["interval_slow"] and e["stolen"] and e["_speed"] > 0:
                speed = e["_speed"] * self.stage.cfg["thief_speed"]
                if speed:
                    factor = max(.05/speed, factor)
            if factor < 1 and e["_speed"] > 0:
                factor = max(0.05 / e["_speed"], factor)
            if e["block"] in self.units or e.get("ridge") in self.stage.walls or t <= max(
                e["stun"], e["bind"], e.get("stop", 0)
            ):
                factor = 0
            if not e["life"]:
                factor = 1
            if self.stage.move(e, t, dt, factor):
                del self.enemies[i]
                if e["life"]:
                    self.life = max(0, self.life - e["life"])
                    entry = dict(
                        t=t, id=i, name=e["name"], hp=round(e["hp"], 1), pos=e["pos"]
                    )
                    self.leaks.append(entry)
                    self.record("leak", **{k: v for k, v in entry.items() if k != "t"})
                self.effects(self.stage.exit(e))

    def engagement(self):
        self.effects(
            self.stage.tick(self.t, self.enemies.values(), self.units.values())
        )
        for pos in self.drones.keys() & self.stage.unsupported:
            del self.drones[pos]
            self.drone_targets.pop(pos, None)
            self.record("forced", name="ドローン@%d,%d" % pos, pos=pos)
        if self.coins_in_flight:
            self.coin_impacts()
        self.stones_fire()
        self.land()
        free = {}
        for n, u in list(self.units.items()):
            if "caught" in u:
                if not u["caught"] & self.enemies.keys():
                    self.remove(n, "expire")
                continue
            if self.t < u["stun"] or (
                TILES[u["pos"]]["heightType"] != "LOWLAND"
                or u["pos"] in self.stage.walls
            ):
                continue
            free[n] = u["p"]["block"]
            if self.center and near(self.center, u["pos"]):
                free[n] += self.units[CLOSURE]["p"].get("center_block", 0)
        visible = self.visible()
        capacity = dict.fromkeys(self.stage.walls, self.stage.cfg["wall_block"])
        for e in sorted(visible, key=lambda x: x["block"] is None):
            old = e["block"]
            e.pop("ridge", None)
            e["block"] = None
            cage = self.cage_name(cell(e["pos"]))
            unblocked = e["air"] or (e["name"] == "操戈" and not self.cfg["block_soldier"])
            if (cage in self.units and (self.cfg["cage_entry"] or
                    self.cfg["entry_window"] and self.t <= self.units[cage]["start"]+self.cfg["entry_window"])
                    and dist(e["pos"],self.units[cage]["pos"]) <= self.cfg["entry_radius"] and
                    not unblocked and old in (None, cage)):
                held = self.units[cage]["caught"]
                held.intersection_update(self.enemies)
                if len(held) < self.cfg["cage_block"]:
                    held.add(e["id"])
            if e["id"] in self.units.get(cage, {}).get("caught", ()):
                e["block"] = cage
                if old != cage:
                    self.record("block", id=e["id"], name=cage)
                continue
            if unblocked:
                continue
            if capacity and e["_path"] and (self.stage.cfg["wall_hits"] or self.stage.cfg["wall_hp"]):
                kind, q, _ = e["_path"][-1]
                if (kind == "MOVE" and q in capacity and capacity[q] >= e["need"]
                        and dist(e["pos"], q) <= self.cfg["block_radius"]):
                    capacity[q] -= e["need"]
                    e["ridge"] = q
                    e["block"] = self.stage.ridges[q]["name"]
                    if old != e["block"]:
                        self.record("block", id=e["id"], name=e["block"])
                    continue
            for n in sorted(free, key=lambda n: (n != old, n != CAGE)):
                need = e["need"]
                if free[n] >= need and dist(
                    e["pos"], self.units[n]["pos"]
                ) <= (self.cfg["attack_block_radius"] or self.cfg.get("block_radius", 0.69)):
                    e["block"] = n
                    free[n] -= need
                    if old != n:
                        self.record("block", id=e["id"], name=n)
                    break
        for u in self.units.values():
            self.attack(u)
        for e in visible:
            if e["hp"] > 0:
                self.hostile(e)
        self.dp = min(99, self.dp)

    def frame(self, t):
        def basic(v):
            return dict(
                hp=round(v["hp"], 2),
                max_hp=v["max_hp"],
                pos=[round(z, 3) for z in v["pos"]],
            )

        return dict(
            t=t,
            as_of=self.t,
            kills=self.kills,
            life=self.life,
            dp=self.dp,
            slots=self.slots(),
            redeploy={
                n: round(when - self.t, 3)
                for n, when in self.ready.items()
                if when > self.t
            },
            stone_stock=self.stock if WANG in self.units else 0,
            units={
                n: dict(
                    **basic(u),
                    active=u["active"],
                    sp=round(u["sp"], 3),
                    need=u["p"].get("need", 0),
                    facing=u["facing"],
                )
                for n, u in self.units.items()
            },
            enemies={
                str(i): dict(
                    **basic(e),
                    name=e["name"],
                    hidden=e["hidden"],
                    swimming=e["_swim"],
                    coins=e["coins"],
                    block=e["block"],
                    nerve=round(e["nerve"], 1),
                    paralysis=e["para"],
                )
                for i, e in self.enemies.items()
            },
            stage=self.stage.state(),
            drones=list(self.drones),
            stones=sorted(self.stones),
        )

    def victory(self):
        # Only scheduled enemies contribute to the denominator. Stamp summons
        # can still leak before the last scheduled kill, including on this tick.
        return self.life > 0 and self.kills == len(DATA["spawns"]) and all(
            i >= len(DATA["spawns"]) and (e["name"] in ("操戈", "餉事")
                or (not self.cfg["require_extra_fish"] and e["name"] == "浪裏玄跳"))
            for i, e in self.enemies.items()
        )

    def run(self, until, samples, hz):
        actions = defaultdict(list)
        last = 0
        for a in self.plan.get("events", []):
            t = a["t"]
            require(
                type(t) in (int, float) and isfinite(t) and t >= last, "event order"
            )
            actions[t].append(a)
            last = t
        spawns = defaultdict(list)
        for i, s in enumerate(DATA["spawns"]):
            # Alternate clock: pause only the scheduler during stamp animation.
            delay = self.cfg["spawn_interval"]
            if self.cfg["fly_interval"] and TILES.get(tuple(DATA["routes"][s["route"]]["start"]),{}).get("tileKey")=="tile_flystart":
                delay = self.cfg["fly_interval"]
            stamps = max(0, ceil((s["t"]-RULES["stamp_first"])/(RULES["period"]-delay))) if delay else 0
            spawns[round(s["t"]+stamps*delay,7)].append((i, s))
        times = {round(i / hz, 7) for i in range(ceil(hz * until))} | {until}
        times.update(t for t in actions.keys() | spawns.keys() if t <= until)
        wanted = sorted(set(samples) | {until}, reverse=True)
        require(wanted[-1] >= 0 and wanted[0] <= until, "sample bounds")
        queue = list(times)
        executed = 0
        heapify(queue)
        while queue:
            t = heappop(queue)
            while wanted and wanted[-1] < t:
                self.frames.append(self.frame(wanted.pop()))
            dt = t - self.t
            self.t = t
            self.advance(dt)
            if (not self.life or self.victory()) and not self.diagnostic:
                break
            for i, s in spawns.get(t, []):
                self.spawn(i, s["enemy"], s["route"], wave=True)
            for a in actions.get(t, []):
                try:
                    self.action(a)
                    executed += 1
                except (ValueError, KeyError, TypeError, IndexError) as err:
                    self.error(err, a)
                    if not self.diagnostic:
                        break
            if self.errors and not self.diagnostic:
                break
            self.engagement()
            # Resolve timed transitions at their deadline, including between
            # movement ticks. Observations never add simulation steps.
            if self.cfg["deadlines"]:
                due = [self.stage.next_stamp, self.stage.pending_print]
                if self.cfg["precise_impacts"]:
                    due.extend(self.stone_due.values())
                    due.extend(a[0] for a in self.windups + self.pending + self.coins_in_flight)
                due.extend(impact[0] for impact in self.coins_in_flight)
                for enemy in self.enemies.values():
                    if enemy["name"] == "餉事" and enemy["_speed"] > 0:
                        due.append(t + enemy["remaining"] / enemy["_speed"])
                    if "swing" in enemy and self.cfg["enemy_deadlines"]:
                        due.extend((enemy["stop"], enemy["next"]))
                due.extend(e["_hop"] for e in self.stage.swimmers.values())
                for when in due:
                    if t + 1e-8 < when < until:
                        when = round(when, 7)
                        if when > t and when not in times:
                            heappush(queue, when)
                            times.add(when)
            if wanted and t == wanted[-1]:
                self.frames.append(self.frame(wanted.pop()))
            if (not self.life or self.victory()) and not self.diagnostic:
                break
        if not self.frames or self.frames[-1]["t"] != self.t:
            self.frames.append(self.frame(self.t))
        complete = executed == len(self.plan["events"])
        valid = not self.errors and not self.diagnostic and complete
        first = self.leaks[0] if self.leaks else None
        metrics = dict(
            kills=self.kills,
            defense=first["t"] if first else self.t,
            leaks=self.leaks,
            deaths=self.deaths,
            alive=list(self.units),
            min_dp=self.min_dp,
            min_slots=self.min_slots,
            operators={
                n: {k: round(v, 2) for k, v in c.items()} for n, c in self.stats.items()
            },
            credit={
                i: {n: round(v, 2) for n, v in c.items()}
                for i, c in self.credit.items()
            },
            cause=first,
            life=self.life,
        )
        status = (
            "invalid"
            if self.errors
            else "defeat"
            if first
            else "clear"
            if self.victory()
            else "ongoing"
        )
        outcome = {"invalid": "INVALID", "defeat": "DEFEAT",
                   "clear": "VICTORY", "ongoing": "TIMEOUT"}[status]
        unresolved = any(e["_path"] and e["_path"][-1][0] == "NO_PATH"
                         for e in self.enemies.values())
        if self.diagnostic or ((not complete or (unresolved and not self.victory())) and not first and not self.errors):
            outcome = "UNKNOWN"
        valid = valid and outcome != "UNKNOWN"
        metrics["censored"] = outcome == "TIMEOUT"
        return dict(
            valid=valid,
            outcome=outcome,
            diagnostic=self.diagnostic,
            complete=complete,
            status=status,
            errors=self.errors,
            metrics=metrics if valid or self.diagnostic else None,
            partial_metrics=metrics if not valid and not self.diagnostic else None,
            frames=self.frames,
            log=self.log,
            stage_events=self.stage.events,
            choices=self.stage.choices,
        )


def simulate(plan, until=165, diagnostic=False, samples=(), hz=10):
    """Run from zero. Invalid or incomplete strict trials have no metrics."""
    try:
        require(
            isfinite(until) and 0 <= until <= 3600 and hz in (5, 10, 15, 20, 30, 60),
            "time or rate",
        )
        require(
            isinstance(plan, dict) and isinstance(plan.get("events"), list),
            "events array required",
        )
        require(
            type(plan.get("seed", 0)) is int and type(plan.get("phase", 0)) is int,
            "integer seed and phase required",
        )
        require(
            not (
                set(plan)
                - {
                    "events",
                    "model",
                    "seed",
                    "loadout",
                    "contract",
                    "stage",
                    "phase",
                    "operators",
                    "modules",
                }
            ),
            "unknown plan field or observation input",
        )
        return Battle(plan, diagnostic).run(until, samples, hz)
    except (
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        AttributeError,
        ArithmeticError,
    ) as err:
        return dict(
            valid=False,
            diagnostic=diagnostic,
            status="invalid",
            outcome="INVALID",
            complete=False,
            errors=[dict(t=0, reason=str(err))],
            metrics=None,
            frames=[],
            log=[],
            stage_events=[],
        )


def brief(result):
    """Small comparison record. Diagnostic metrics deliberately use a separate key."""
    out = {k: result[k] for k in ("valid", "diagnostic", "status", "complete", "outcome")}
    out.update(
        error_count=len(result["errors"]),
        first_error=next(iter(result["errors"]), None),
    )
    if result["frames"]:
        out["through"] = result["frames"][-1]["as_of"]
    m = result["metrics"]
    if m:
        out["diagnosis" if result["diagnostic"] else "score"] = {
            k: m[k]
            for k in (
                "kills",
                "defense",
                "censored",
                "life",
                "cause",
                "min_dp",
                "min_slots",
                "alive",
            )
        }
    return out


def load(label):
    from pathlib import Path

    from battle_history import LABELS, plan
    from seven_stage import read

    return plan(label) if label in LABELS else read(Path(label))


def main():
    import argparse
    import json
    from pathlib import Path
    from time import perf_counter

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plans", nargs="+")
    parser.add_argument("--until", type=float, default=165)
    parser.add_argument("--at", type=float, nargs="+", default=[])
    parser.add_argument("--hz", type=int, default=10)
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--diagnostic", action="store_true")
    parser.add_argument("--viewer", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--edit", action="append", default=[], metavar="JSON")
    args = parser.parse_args()
    if not 0 <= args.until <= 3600:
        parser.error("until must be 0..3600")
    if args.viewer and len(args.plans) != 1:
        parser.error("one plan per viewer")
    if args.repeat < 1:
        parser.error("positive repeat required")
    out = {}
    for label in args.plans:
        try:
            p = load(label)
            for patch in args.edit:
                edit = json.loads(patch)
                if "index" in edit:
                    index = edit.pop("index")
                    p["events"][index].update(edit)
                else:
                    p.update(edit)
            samples = set(args.at)
            if args.viewer:
                samples.update(i / 10 for i in range(int(10 * args.until) + 1))
            start = perf_counter()
            for _ in range(args.repeat):
                r = simulate(p, args.until, args.diagnostic, samples, args.hz)
            elapsed = perf_counter() - start
            value = r if args.full else brief(r)
            if args.at and not args.full:
                value["frames"] = r["frames"]
            if args.repeat > 1:
                value["seconds_per_trial"] = round(elapsed / args.repeat, 5)
            if args.viewer and r["frames"]:
                from battle_view import write

                write(r, args.viewer)
            out[label] = value
        except (KeyError, ValueError, IndexError, TypeError, OSError) as exc:
            out[label] = dict(valid=False, error=str(exc))
    payload = json.dumps(out, ensure_ascii=False, allow_nan=False, indent=2)
    if args.out:
        args.out.write_text(payload, encoding="utf8")
    else:
        print(payload)
    return (
        2
        if any(
            not v["valid"]
            and not (v.get("diagnostic") and v.get("frames", v.get("diagnosis")))
            for v in out.values()
        )
        else 0
    )


if __name__ == "__main__":
    raise SystemExit(main())
