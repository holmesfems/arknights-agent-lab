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
from battle_stage import Stage, FISH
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
    Camp=0,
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
    apk_motion = False
    trace_motion = False
    # Experimental heights in tile units. These are hypotheses, not prefab values.
    motion_3d = False
    range_3d = False
    writer_velocity = 0
    direct_trag_s3 = False
    retry_lost_aim = False
    impact_stats = guide_before_move = search_ticks = contact_ticks = False
    closure_normal_phase = None
    mag_center_motion = False
    ines_split_motion = False
    ines_period = None
    roster_trag = False
    profile_nerve_radius = False
    first_nerve_frames = None
    stone_route_priority = False
    active_impact_dp = False
    ines_expiry = False
    late_secondary = False
    scaled_hostile = False
    keep_secondary = False
    hostile_frames = False
    limit_slow_animation = False
    resource_attacks = None
    ally_clips = None
    finish_motion = False
    entry_motion = False
    stamp_lead = 0
    wave_clock = None
    wave_times = None  # Optional per-spawn frame schedule for the selected stage.
    entry_circle = False
    tangent_motion = False
    diagonal_exit = False
    open_leg = False
    inset_turn = False
    trimmed_leg = False
    local_turn = False
    fish_wait_frames = 0
    prisoner_heal = False
    water_clip = None
    water_guard = False
    water_change = False
    water_hidden = False
    catch_soldier = False
    block_widths = None
    aura_body = False
    stamp_frames = None
    tile_block = False
    actor_radii = None
    stable_stone_edge = False
    rejoin_motion = False
    write_windup = 0.
    write_recovery = 0.
    stone_tile_width = False
    soldier_start = None
    absorb_contact = False
    snapshot_nerve = False
    chain_policy = None
    chain_speeds = None
    mantra_phase = None
    mantra_start_only = False

    def stone_contains(self, offset):
        radius = self.cfg.get("line_radius", 0.8)
        # Subtraction after movement can turn a closed edge into a miss.
        return abs(offset) <= radius + (1e-12 if self.stable_stone_edge else 0.)

    def body_radius(self, name, drone=False):
        # APK root collider is fixed for the life of this unit. The selector
        # uses it in contact mode only. Flight still uses both mount points.
        if not self.actor_radii:
            return 0.
        if drone:
            key = "token_10005_mgllan_drone" + str(self.load.get(MAG, 0))
        elif name == CLONE or name.startswith("水影分身@"):
            key = "token_10030_mlyss_wtrman"
        elif name == CENTER:
            key = "token_10066_closur_ourbase"
        else:
            key = OPS.get(name, {}).get("id")
        return self.actor_radii.get(key, 0.)

    def hostile_in_range(self, e, u, radius):
        if self.actor_radii and radius > 0:
            if "_body_radius" not in u:
                u["_body_radius"] = self.body_radius(u["name"], u.get("drone", False))
            radius += u["_body_radius"]
        return self.hostile_distance(e, u) <= radius

    capture_motion = False
    project_pull = False
    speed_on_hit = False
    rescale_expiry = False
    entry_clips = None
    closure_entry = None
    deploy_clips = None
    deploy_mode = None
    mag_clip = None
    pulse_disk = False

    cached_rank = False
    trag_projectile = False
    highland_z = 0.4
    flying_z = 1.2
    flight_heights = None
    launch_z = 0.0
    contact_z = 0.0

    def point3(self, actor, launch=False):
        x, y = actor["pos"]
        if actor.get("air") or actor.get("drone"):
            floor_z = actor.get("flight_height", self.flying_z)
        elif "id" in actor:
            # Ground enemies passing a tile corner stay on the ground plane.
            floor_z = 0
        else:
            tile = cell((x, y))
            elevated = (TILES.get(tile, {}).get("heightType") == "HIGHLAND"
                        or tile in self.stage.walls)
            floor_z = self.highland_z if elevated else 0
        offset = actor.get("launch_z", self.launch_z) if launch else actor.get("contact_z", self.contact_z)
        return (x, y, floor_z + offset)

    def shot_point(self, actor, launch=False):
        return self.point3(actor, launch) if self.motion_3d else tuple(actor["pos"])

    def hostile_distance(self, e, u):
        if self.range_3d:
            return dist(self.point3(e, True), self.point3(u))
        return dist(u["pos"], e["pos"])


    def chain_leg(self, unit, power, origin, target, release, first, pair, leg):
        speed = self.chain_speeds[leg-1]
        profile = dict(type="element", _jump=(release, first, pair, leg))
        due = round((round(self.t*30)+1)/30, 7)
        shot = (self.t, unit, profile, power, [target])
        self.flights.append((due, origin, speed, shot))
        if self.trace_motion:
            self.record("chain_launch", name=unit["name"], id=first, target=target["id"],
                        release=release, leg=leg, pos=origin, velocity=speed,
                        destination=self.shot_point(target))
        return profile

    def flight_step(self):
        waiting, self.flights = self.flights, []
        for due, pos, speed, shot in waiting:
            _, u, p, atk, targets = shot
            target = targets[0]
            if self.enemies.get(target["id"]) is not target or target["hidden"]:
                if self.trace_motion:
                    if "_jump" in p:
                        release, first, pair, leg = p["_jump"]
                        self.record("chain_miss", name=u["name"], id=first, target=target["id"],
                                    release=release, pair=pair, leg=leg, pos=pos)
                    else:
                        self.record("miss", name=u["name"], target=target["id"])
                continue
            if due > self.t + 5e-8:
                self.flights.append((due, pos, speed, shot))
                continue
            if self.guide_before_move and target.get("_guide_time") == self.t:
                end = target["_guide_point"]
            else:
                end = self.shot_point(target)
            distance = dist(pos, end)
            if distance <= speed/30 + 1e-8:
                self.pending.append((self.t, u, p, atk, targets))
            else:
                pos = tuple(a+(b-a)*speed/(30*distance) for a,b in zip(pos,end))
                self.flights.append((round((round(due*30)+1)/30,7), pos, speed, shot))
                if self.trace_motion:
                    if "_jump" in p:
                        release, first, pair, leg = p["_jump"]
                        self.record("chain_flight", name=u["name"], id=first, target=target["id"],
                                    release=release, pair=pair, leg=leg, pos=pos)
                    else:
                        self.record("flight", name=u["name"], target=target["id"], pos=pos)

    def motion_speed(self, u):
        n = u["name"]
        skill = self.load.get(n, 0) if u["active"] else 0
        if n == TRAG and self.trag_projectile and not u["active"]:
            return 10  # projectile_chr_phatm2_logic
        if n == INES:
            return 10 if skill == 2 else 0
        if n == CLONE or n.startswith("水影分身@"):
            return (self.water_clip["speed"] if self.water_clip else 4) if u["p"].get("tile") == "RANGED" else 0
        if n == MANTRA:
            return {2:10, 3:18}.get(skill, 15)
        return {WANG:8, MAG:10, CLOSURE:10, MU:7, SUZU:10}.get(n, 0)

    def __init__(self, plan, diagnostic):
        self.plan = plan
        self.diagnostic = diagnostic
        self.errors, self.log, self.frames = [], [], []
        self.t = 0
        self.contract = plan.get("contract", "five")
        self.limit, self.dp = CONTRACTS[self.contract]
        self.cfg = dict(MODEL, **plan.get("model", {}))
        if self.catch_soldier and "block_soldier" not in plan.get("model", {}):
            self.cfg["block_soldier"] = True
        if self.roster_trag and "trago_potential" not in plan.get("model", {}):
            # R7 TRAGO.md records potential 2 for the fixed roster.
            self.cfg["trago_potential"] = 2
        if self.scaled_hostile and "swing_scaled" not in plan.get("model", {}):
            self.cfg["swing_scaled"] = True
        if self.mag_center_motion and "mag_center" not in plan.get("model", {}):
            self.cfg["mag_center"] = True
        if self.capture_motion and "cage_radius" not in plan.get("model", {}):
            # Hypothesis: the circumscribed circle of the tile can catch neighbours.
            self.cfg["cage_radius"] = 2 ** -.5
        if self.wave_clock in ("stamp", "periodic") and "spawn_interval" not in plan.get("model", {}):
            frames = 9 if self.wave_clock == "stamp" else 6
            self.cfg["spawn_interval"] = (self.stamp_frames or frames)/30
        if self.entry_motion:
            # Test the nominal 6F wait per stamp instead of at every ground gate.
            gate = 0 if self.wave_clock == "periodic" else 6/30
            for key,value in (("gate_delay",gate),("reach",.1)):
                if key not in plan.get("model",{}):
                    self.cfg[key] = value
        if self.stone_tile_width and "line_radius" not in plan.get("model", {}):
            # Hypothesis: one tile wide plus the same enemy radius used for blocking.
            self.cfg["line_radius"] = .5 + self.cfg["reach"]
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
        # Observed HP/counter change precedes the stamp graphic (STAMP_PHASE.md).
        # Keep the print/summon deadline fixed. Explicit stage timing wins.
        timing = {}
        if self.stamp_lead and "stamp_first" not in plan.get("stage", {}):
            timing["stamp_first"] = RULES["stamp_first"] - self.stamp_lead
        self.stage = Stage({**timing, "base_transfer":self.cfg["base_transfer"], "ground_shortcuts": self.cfg["ground_shortcuts"],
                            "dive_radius": self.cfg["dive_radius"],
                            **plan.get("stage", {})})
        if timing and "print_delay" not in plan.get("stage", {}):
            self.stage.cfg["print_delay"] += self.stamp_lead
        if self.entry_motion:
            self.stage.diagonal_entry = .4
            self.stage.diagonal_exit = self.diagonal_exit
            self.stage.open_leg = self.open_leg
            self.stage.inset_turn = self.inset_turn
            self.stage.trimmed_leg = self.trimmed_leg
            self.stage.local_turn = self.local_turn
            self.stage.continuous_turns = self.tangent_motion
            self.stage.rejoin_motion = self.rejoin_motion
            self.stage.write_windup = self.write_windup
            self.stage.write_recovery = self.write_recovery
        if self.absorb_contact:
            self.stage.absorb_radius = .8 + self.cfg["reach"]
        self.min_dp, self.min_slots = self.dp, self.limit
        self.kills, self.life = 0, RULES["life"]
        self.leaks, self.deaths, self.pending = [], [], []
        self.stats = defaultdict(Counter)
        self.windups = []
        self.flights = []
        self.writer_shots = []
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
        if self.deploy_clips and not token and n in OPS:
            clip = self.deploy_clips.get(OPS[n]["id"])
            if clip:
                marker = clip["events"].get("onstart", 0)
                frames = clip["length"] if self.deploy_mode in ("arrival", "motion") else marker
                # Chart timestamps are continuous. Snap only the animation clock.
                until = round((round(self.t * 30) + frames) / 30, 7) if frames else self.t
                if self.deploy_mode != "motion":
                    u["_protected_until"] = until
                if self.deploy_mode != "guard":
                    u["_enter_until"] = until
                if self.trace_motion and frames:
                    self.record("entry", name=n, until=until, frames=frames,
                                gate=self.deploy_mode != "guard", protected=self.deploy_mode != "motion")
        if self.water_clip and n == CLONE:
            self.water_entry(u, "start", self.water_guard)
        return u

    def water_entry(self, u, action, protected):
        # Start has no OnStart. Gating through the clip is a trial only.
        frames = self.water_clip[action]
        hz = self.water_clip["hz"]
        until = round((round(self.t * hz) + frames) / hz, 7)
        u["_enter_until"] = until
        u["_protected_until"] = until if protected else self.t
        if self.water_hidden:
            u["_exposed"] = until if action=="start" else self.t
        if self.trace_motion:
            self.record("entry", name=u["name"], until=until, frames=frames,
                        gate=True, protected=protected, phase=action)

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
        if self.deploy_clips and self.t < max(u.get("_enter_until", 0), u.get("_protected_until", 0)):
            # Skill animation takes priority. Its own Begin delay still applies.
            u["_enter_until"] = u["_protected_until"] = self.t
            if self.trace_motion:
                self.record("entry_cancel", name=n)
        self.stats[n]["casts"] += 1
        if n == CLOSURE and self.closure_normal_phase is not None and self.load[n] == 2:
            # Hypothesis: the Default attack's timer continues during S2.
            u["_normal_ready"] = u["next"]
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
        if self.closure_entry and n == CLOSURE and self.load[n] == 2:
            duration, nearest = self.closure_entry
            anchor = round(self.t * 30) / 30 if nearest else self.t
            u["next"] = max(u["next"], anchor + duration)
            if self.trace_motion:
                self.record("skill_ready_attack", name=n, ready=u["next"])
        if self.entry_clips and n == INES and self.load[n] == 2:
            duration = self.entry_clips.get(OPS[n]["id"], {}).get("Skill_2_Begin", 0)
            u["next"] = max(u["next"], self.t + duration)
            if self.trace_motion:
                self.record("skill_ready_attack", name=n, ready=u["next"])
        if n == MANTRA and self.load[n] == 3 and self.mantra_start_only:
            # Alternative hypothesis: the observed phase includes a skill intro.
            lock = max(0., self.mantra_phase - self.cfg["ally_windup"])
            u["next"] = max(u["next"], self.t + lock)
            if self.trace_motion:
                self.record("skill_ready_attack", name=n, ready=u["next"])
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
        self.mantra_trigger(u)

    def mantra_trigger(self, u):
        """An ally activated a skill, including charged attacks resolved outside cast()."""
        m = self.units.get(MANTRA)
        if (
            m
            and m["active"]
            and m["p"].get("chain")
            and u["pos"] in m["area"]
            and m["triggers"] < m["p"].get("chain_limit", 3)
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
                if q in occupied and self.stone_route_priority and self.cfg["stone_nearest"]:
                    # Alternative targeting rule for Wang's adjacent talent stone.
                    # Keep the existing tile order for equal progress.
                    return (0, min(e["remaining"] for e in self.visible() if cell(e["pos"]) == q))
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
            if self.water_clip:
                # Copy cancels Start. No assumption of immunity during Change.
                if self.t < u.get("_enter_until", 0) and self.trace_motion:
                    self.record("entry_cancel", name=CLONE, reason="copy")
                u["_enter_until"] = u["_protected_until"] = self.t
                if self.water_hidden:
                    u["_exposed"] = self.t
                if self.water_change:
                    self.water_entry(u, "change", False)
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
        if self.block_widths and key in self.block_widths:
            e["block_width"] = self.block_widths[key]
        if self.resource_attacks is not None:
            e["attack_clip"] = self.resource_attacks.get(key)
        if self.flight_heights and key in self.flight_heights:
            e["flight_height"] = self.flight_heights[key]
        self.stage.start(e)
        if not wave and self.soldier_start and key == self.soldier_start[0]:
            # The clip is known. Locking only route movement is a hypothesis.
            e["_wait"] = self.soldier_start[1]
            if self.trace_motion:
                self.record("soldier_entry", id=i, pos=e["pos"], until=self.t+e["_wait"])
        if wave and TILES.get(e["pos"], {}).get("tileKey") == "tile_start":
            e["_wait"] = self.cfg["gate_delay"]
        elif wave and TILES.get(e["pos"], {}).get("tileKey") == "tile_flystart":
            e["_wait"] = self.cfg["fly_gate"]
        if self.fish_wait_frames and e["name"] == FISH:
            # Sensitivity trial only. Movement lock, not an invulnerability period.
            e["_wait"] += self.fish_wait_frames / 30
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

    def pulse_contains(self, e, mag, z):
        if not self.cfg["mag_center"]:
            return self.affected(e, mag)
        if z not in mag["area"]:
            return False
        if not self.pulse_disk:
            return True
        # Hypothesis: the ground pulse must cover the full search circle.
        # Account for internal edges and missing diagonal neighbours.
        x, y = e["pos"]
        r = self.cfg["reach"]
        a, b = z
        span = ceil(r)
        for i in range(a-span,a+span+1):
            for j in range(b-span,b+span+1):
                if (i,j) in mag["area"]:
                    continue
                dx = max(abs(x-i)-.5, 0.)
                dy = max(abs(y-j)-.5, 0.)
                if dx*dx + dy*dy < r*r - 1e-12:
                    return False
        return True

    def overlaps(self, e, area):
        x, y = e["pos"]
        r = self.cfg.get("reach", 0.2)
        if e.get("range_key") != (x, y):
            e["range_key"] = (x, y)
            if self.entry_circle and r <= .5:
                a,b = cell((x,y))
                xs,ys = [a],[b]
                if abs(x-a) >= .5-r-1e-8:xs.append(a+1 if x>a else a-1)
                if abs(y-b) >= .5-r-1e-8:ys.append(b+1 if y>b else b-1)
                e["touch"] = {(i,j) for i in xs for j in ys if
                    max(0,abs(x-i)-.5)**2 + max(0,abs(y-j)-.5)**2 <= r*r+1e-8}
                return not area.isdisjoint(e["touch"])
            e["touch"] = {
                cell(p)
                for p in ((x, y), (x + r, y), (x - r, y), (x, y + r), (x, y - r))
            }
        return not area.isdisjoint(e["touch"])

    def aura_overlap(self, e, area):
        # Hypothesis: passive slow checks body overlap. Keep this out of
        # the attack cell cache, which uses a different collider.
        if not self.aura_body or "block_width" not in e:
            return self.overlaps(e, area)
        pos = e["pos"]
        r = e["block_width"]
        prior = e.get("_aura_disk")
        if prior is None or prior[0] != pos or prior[1] != r:
            x, y = pos
            a, b = cell(pos)
            dx, dy = .5-abs(x-a), .5-abs(y-b)
            if r > .5:
                return any(max(0.,abs(x-i)-.5)**2 + max(0.,abs(y-j)-.5)**2 <= r*r+1e-8
                           for i,j in area)
            touched = {(a,b)}
            i = a+1 if x>a else a-1
            j = b+1 if y>b else b-1
            limit = r*r+1e-8
            if dx*dx <= limit:
                touched.add((i,b))
            if dy*dy <= limit:
                touched.add((a,j))
            if dx*dx + dy*dy <= limit:
                touched.add((i,j))
            prior = e["_aura_disk"] = (tuple(pos),r,touched)
        return not area.isdisjoint(prior[2])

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
        burst_multiplier = 1
        if (kind == "element" or self.cfg["burst_all"]) and e["burst"] > 0 and n in self.units:
            burst_multiplier = self.units[n]["p"].get("burst_scale", 1)
            mult *= burst_multiplier
        amount = damage(atk, kind, e["defense"], max(0, e["res"] - ignore), mult)
        effective = min(e["hp"], amount)
        e["hp"] -= effective
        self.stats[n]["effective"] += effective
        self.stats[n]["overkill"] += amount - effective
        self.credit[i][n] += effective
        if n in self.units and self.units[n]["active"]:
            self.stats[n]["skill_damage"] += effective
        if self.trace_motion:
            # Preserve HP-limited amount for statistics. Compare the pre-cap
            # number with damage popups even when this hit kills the target.
            self.record("hit", source=n, target=i, hp=round(e["hp"],2),
                        amount=round(effective,2), nominal=round(amount,2), kind=kind,
                        burst_active=e["burst"]>0,
                        burst_multiplier=burst_multiplier)
        else:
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
        if self.deploy_clips and self.t < u.get("_protected_until", 0):
            if self.trace_motion:
                self.record("immune", source=i, target=n, until=u["_protected_until"])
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
            if self.chain_policy:
                # A reservation belongs to one cast. Never carry it across redeployment.
                if e.get("_chain_cast") != self.chain_cast(m):
                    e.update(_chain_cast=self.chain_cast(m), _chain_queue=[], jumps=0, jump_at=0)
                target = self.chain_target(e, m) if self.chain_policy == "lock" else None
                if self.chain_policy == "lock" and target is None:
                    if self.trace_motion:
                        self.record("chain_skip", id=e["id"], reason="no_pair", count=excess)
                    return
                e["_chain_queue"].extend([(self.t, target["id"] if target else None)] * excess)
            e["jumps"] = e.get("jumps", 0) + excess
            self.jump(e, m)
            if self.cfg["no_jump_queue"]:
                e.pop("jumps", None)
                e.pop("_chain_queue", None)
                e.pop("_chain_cast", None)

    @staticmethod
    def chain_cast(m):
        return m["order"], m["end"]

    def chain_target(self, e, m):
        others = [
            x for x in self.visible() if x is not e and dist(x["pos"], e["pos"]) <= self.cfg["jump_range"]
            and (not self.cfg["jump_in_area"] or self.affected(x,m))
        ]
        return min(others, key=lambda x: x['remaining'] if self.cfg["jump_priority"]
                   else dist(e["pos"], x["pos"]), default=None)

    def jump(self, e, m):
        if not e.get("jumps"):
            return
        if self.chain_policy and e.get("_chain_cast") != self.chain_cast(m):
            e.pop("_chain_queue", None)
            e.pop("jumps", None)
            return
        if self.t < e.get("jump_at", 0):
            return
        queued, locked = e["_chain_queue"].pop(0) if self.chain_policy else (None, None)
        if locked is None:
            other = self.chain_target(e, m)
        else:
            other = self.enemies.get(locked)
            if other and other["hidden"]:
                other = None
        # Diagnostic: apply the first leg even without a second recipient.
        # A later arrival cannot be hit by an already released single leg.
        if other is None and self.chain_policy != "primary":
            if self.chain_policy:
                e["jumps"] -= 1
                if self.trace_motion:
                    self.record("chain_skip", id=e["id"], target=locked, queued=queued,
                                reason="no_pair" if locked is None else "lost_pair")
            return
        if self.chain_speeds:
            # Experimental S3 secondary prefab. Lock both actors at release;
            # start the bounce only after the first leg actually arrives.
            e["jumps"] -= 1
            e["jump_at"] = self.t + m["p"]["chain_interval"]
            pair = other["id"] if other is not None else None
            if self.trace_motion:
                self.record("chain_primary" if other is None else "chain_release",
                            id=e["id"], target=e["id"] if other is None else pair,
                            queued=queued, pos=e["pos"], delay=0)
            shot = self.chain_leg(m, m["atk"]*m["p"]["chain"], self.shot_point(m,True),
                                  e, self.t, e["id"], pair, 1)
            if other is not None:
                shot["_bounce"] = other
            return
        if self.trace_motion and other is None:
            self.record("chain_primary", id=e["id"], target=e["id"], queued=queued,
                        pos=e["pos"], delay=self.cfg["jump_flight"])
        elif self.trace_motion:
            self.record("chain_release", id=e["id"], target=other["id"], queued=queued,
                        pos=e["pos"], destination=other["pos"], delay=self.cfg["jump_flight"])
        e["jumps"] -= 1
        e["jump_at"] = self.t + m["p"]["chain_interval"]
        for index,target in enumerate((e, other) if other is not None else (e,),1):
            if self.cfg["jump_flight"]:
                damage = dict(type="element", attack_phase="release")
                if self.trace_motion:
                    damage["_jump"] = (self.t, e["id"], other["id"] if other is not None else None, index)
                self.pending.append((self.t + index*self.cfg["jump_flight"],m,damage,m["atk"]*m["p"]["chain"],[target]))
            else:
                self.hit(MANTRA, target, m["atk"] * m["p"]["chain"], "element")

    @staticmethod
    def cage_name(pos):
        return f"{CAGE}@{pos[0]},{pos[1]}"

    def pull_to(self, enemy, position):
        # A pull changes the current segment, without consuming a checkpoint.
        old = enemy["pos"]
        if self.project_pull and old != position:
            for kind, node, _ in reversed(enemy["_path"]):
                if kind in ("APPEAR_AT_POS", "NO_PATH"):
                    break
                if kind == "MOVE":
                    delta = dist(position, node) - dist(old, node)
                    enemy["remaining"] = max(0., enemy["remaining"] + delta)
                    if self.trace_motion:
                        self.record("pull", id=enemy["id"], origin=old, pos=position,
                                    delta=delta, remaining=enemy["remaining"])
                    break
        enemy["pos"] = position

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
                # Test repeated burst of an existing prisoner. Keep the token
                # and hostile attack cycles intact. No heal on a mere pass.
                if (self.prisoner_heal and source is not None and source["id"] in old["caught"]
                        and old["hp"] < old["max_hp"]):
                    old["hp"] = old["max_hp"]
                    self.record("cage_heal", name=name, pos=pos, hp=old["hp"], source=source["id"])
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
                    self.pull_to(e, tuple(x+(y-x)*scale for x,y in zip(pos,e["pos"])))
                continue
            r = self.cfg["cage_spread"]
            self.pull_to(e, tuple(x + max(-r, min(r, y - x)) for x, y in zip(pos, e["pos"])))

    def nerve_targets(self, primary, radius):
        # A burst can pull the primary and neighbours while the same hit resolves.
        nearby = (x for x in self.visible() if dist(x["pos"], primary["pos"]) <= radius)
        if not self.snapshot_nerve:
            return nearby
        chosen = list(nearby)
        if self.trace_motion:
            self.record("nerve_area", id=primary["id"], pos=primary["pos"], radius=radius,
                        targets=[x["id"] for x in chosen])
        return chosen

    def nerve(self, e, value, u):
        if e["id"] not in self.enemies or e["burst"] > 0 or e["hidden"]:
            return
        p = u["p"]
        if e["name"] in ("抜山", "浪裏玄跳", "旺財") or (
            self.cfg["elite_traits"] and e["name"] in ("挟潮・来", "雲中墨賊・蝕")
        ):
            value *= p.get("element_elite", 1)
        # Preserve fractional buildup. Only presentation fields are rounded.
        e["nerve"] += value
        self.record("nerve", id=e["id"], delta=round(value,2), total=round(e["nerve"],2))
        if p.get("element_tick") and not e["mark"]:
            if self.first_nerve_frames is not None and u["name"] == TRAG and self.load[TRAG] == 3 and u["active"]:
                # Initial pulse phase from R7 TICK.md. Keep subsequent pulses at 1 s.
                e["mark"] = round((ceil(self.t*30-2e-6)+self.first_nerve_frames)/30,7)
            else:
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
                    if self.stone_contains(q[1 - d] - e["pos"][1 - d])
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

    def impact_attack(self, u, p, saved):
        # An already scaled chain payload must not be replaced by base ATK.
        if (self.impact_stats and "_jump" not in p and p.get("attack_phase","impact") == "impact"
                and self.units.get(u["name"]) is u):
            return u["atk"]
        return saved

    def attack(self, u):
        p, n = u["p"], u["name"]
        if self.deploy_clips and self.t < u.get("_enter_until", 0):
            return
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
            if self.search_ticks and u.get("_search_profile") is p and self.t+1e-8 < u["_search_due"]:
                return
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
                if self.search_ticks:
                    u.update(_search_profile=p, _search_due=self.t+3/30)
                return
            if self.search_ticks:
                u.pop("_search_profile", None)
            targets.sort(
                key=lambda e: (
                    e["block"] != n,
                    n == TRAG and u["active"] and e["burst"] > 0,
                    e.get("_rank_distance", e["remaining"]) if self.cached_rank else e["remaining"],
                    e["id"],
                )
            )
            picks = targets[: p.get("targets", 1)]
            if self.trace_motion and (
                (self.closure_entry and n == CLOSURE and u["active"])
                or (self.cached_rank and n == INES and len(targets)>1)
                or (self.roster_trag and n == TRAG and u["active"] and len(targets)>1)
            ):
                status = {}
                if n == TRAG:
                    status["nerve_state"] = {e["id"]: [round(e["nerve"],1),e["burst"]>0] for e in targets}
                self.record("ranking", name=n, targets=[e["id"] for e in picks], **status,
                            candidates=[[e["id"],round(e.get("_rank_distance", e["remaining"]),5),e["block"]==n]
                                        for e in targets])
            if p.get("splash"):
                picks.extend(
                    e
                    for e in targets[len(picks) :]
                    if dist(picks[0]["pos"], e["pos"]) <= p["splash"]
                )
            delay = p.get("delay", self.cfg["delay"])
            windup = self.cfg["ally_windup"]
            custom_windup = (n == INES and self.load[n] == 2 and (u["active"] or not self.apk_motion)
                             and getattr(self, "ines_s2_windup_f", None) is not None)
            if custom_windup:
                windup = self.ines_s2_windup_f / 30
            launch = self.t + min(delay, windup)
            travel = self.cfg["shot_travel"] if (n == TRAG or (
                self.cfg["shot_range"] and p.get("tile") == "RANGED")) else 0
            velocity = self.motion_speed(u) if self.apk_motion else 0
            ines_split = (self.ines_split_motion and n == INES and self.load[n] == 2)
            combat = ines_split and picks[0]["block"] == n
            if ines_split:
                # Attack references normal/S2 projectiles. Combat has no projectile key.
                velocity = 0 if combat else 10
            if self.retry_lost_aim:
                # All projectiles of this attack share the same cooldown.
                u["_aim"] = (p, picks, u["speed"])
            if self.direct_trag_s3 and n == TRAG and u["active"] and self.load[n] == 3:
                # Modes/S3/Body/Attack: preDelay .2s, no projectileKey or Spine wait.
                launch = round((ceil(self.t*30-2e-6) + 6)/30, 7)
                shot = (launch, u, p, u["atk"], picks)
                self.windups.append((launch, shot, 0))
                self.record("attack", name=n, targets=[e["id"] for e in picks],
                            launch=launch, impact=launch, direct=True)
            elif velocity or combat or (self.water_clip and n == CLONE):
                if n == WANG:
                    windup = (31 if u["active"] and self.load[n] == 3 else 9)/30
                elif n == CLONE or n.startswith("水影分身@"):
                    windup = 9/30
                elif n == MANTRA and u["active"] and self.load[n] == 2:
                    windup = .7
                elif (n == MANTRA and u["active"] and self.load[n] == 3
                      and self.mantra_phase is not None and not self.mantra_start_only):
                    windup = self.mantra_phase
                elif n == TRAG and self.trag_projectile and not u["active"]:
                    # Attack_1 waits for Spine. Provisional video estimate, see CAPTURE.md.
                    windup = 6 / 30
                elif (n == CLOSURE and not u["active"] and self.load[n] == 2
                      and self.closure_normal_phase is not None):
                    windup = self.closure_normal_phase
                elif n == INES and not custom_windup and (not ines_split or u["active"]):
                    windup = .5
                scale = 100/(p.get("speed",100)+u["speed"])
                if custom_windup:
                    scale = 1
                launch = round(ceil((self.t + windup*scale)*30-2e-6)/30, 7)
                if self.water_clip and (n == CLONE or n.startswith("水影分身@")):
                    data = self.water_clip
                    period = p["interval"] * p.get("speed", 100) / (p.get("speed", 100) + u["speed"])
                    launch, _ = self.clip_times(self.t, period,
                                                (data["event"]/data["hz"], data["length"]/data["hz"]))
                if self.mag_clip and n == MAG and self.load[n] == 1:
                    # Default, S1_Default and S1 use Attack, with maxAnimScale 1.
                    speed = p.get("speed", 100)
                    period = p["interval"] * speed / (speed + u["speed"])
                    launch, _ = self.clip_times(self.t, period, self.mag_clip)
                if self.ally_clips and ines_split and not custom_windup:
                    action = ("Skill_2_" if u["active"] else "") + ("Combat" if combat else "Attack")
                    clip = self.ally_clips.get(OPS[n]["id"], {}).get(action)
                    if clip:
                        speed = p.get("speed", 100)
                        period = p["interval"] * speed / (speed + u["speed"])
                        launch, _ = self.clip_times(self.t, period, clip)
                # Carry speed with the windup. Impact is resolved only after launch.
                shot = (launch, u, p, u["atk"], picks)
                self.windups.append((launch, shot, velocity))
                if ines_split:
                    self.record("attack", name=n, targets=[e["id"] for e in picks],
                                launch=launch, impact=launch if combat else None, velocity=velocity,
                                direct=combat, anim="Combat" if combat else "Attack")
                else:
                    self.record("attack", name=n, targets=[e["id"] for e in picks],
                                launch=launch, impact=None if velocity else launch, velocity=velocity)
            else:
                if travel:
                    delay = windup if custom_windup else self.cfg["shot_windup"]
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
            payment = 'start'
            if n == INES:
                if self.load[n] == 3:
                    payment = 'impact'
                elif self.load[n] == 2:
                    payment = getattr(self, 'ines_s2_dp', 'start')
            if payment == 'start' or (payment == 'launch' and launch <= self.t):
                self.dp += p.get("dp_hit", 0)
            if p.get("recovery") == "attack" and not u["active"]:
                u["sp"] = min(p["need"], u["sp"] + 1)
        self.stats[n]["attacks"] += 1
        speed = p.get("speed", 100)
        prior_speed = u["speed"]
        if p.get("steal_speed") and not (self.speed_on_hit and n == INES and self.load[n] == 2):
            u["speed"] = min(p["steal_cap"], u["speed"] + p["steal_speed"])
        start = u["next"] if self.cfg["attack_carry"] and self.t - u["next"] < 0.099999 else self.t
        if self.ines_period and n == INES and self.load[n] == 2:
            # Experimental: the current cycle uses ASPD before this attack's stack.
            period = 30 * p["interval"] * speed / (speed + prior_speed)
            if self.ines_period == "carry":
                u["next"] = start + period/30
            else:
                frames = ceil(period - 1e-7) if self.ines_period == "ceil" else int(period + .5)
                u["next"] = round((ceil(30*self.t - 2e-6) + max(1, frames))/30, 7)
        else:
            u["next"] = start + p["interval"] * speed / (speed + u["speed"])
        if self.trace_motion:
            self.record("cycle", name=n, ready=u["next"])

    def reinforced(self, e):
        v = self.units.get(e["block"])
        return v and self.center and near(self.center, v["pos"])

    def launch_writer(self, e, target, power):
        origin, end = self.shot_point(e, True), self.shot_point(target)
        speed = self.writer_velocity
        frames = ceil(30*dist(origin, end)/speed - 1e-8) if speed else 12
        due = round(self.t + frames/30, 7)
        self.writer_shots.append((due, e["id"], target, power, self.t, origin, 0, speed))
        self.record("writer", id=e["id"], target=target["name"], due=due, pos=origin,
                    destination=end, velocity=speed)

    def advance_writers(self):
        # Keep the impact deadline for stationary targets. Extra scheduler
        # updates between movement frames must not advance a projectile.
        queue, self.writer_shots = self.writer_shots, []
        for shot in queue:
            due, source, target, power, launch, pos, step, speed = shot
            if speed and not self.aim_present(target):
                if self.trace_motion:
                    self.record("miss", source=source, target=target["name"], bolt=launch, pos=pos)
                continue
            if speed:
                elapsed = int((self.t-launch)*30 + 2e-6)
                if elapsed <= step and due > self.t + 1e-8:
                    self.writer_shots.append(shot)
                    continue
                end = self.shot_point(target)
                distance = dist(pos, end)
                travel = (elapsed-step)*speed/30
                if distance > travel + 1e-8:
                    scale = travel/distance
                    pos = tuple(a+(b-a)*scale for a,b in zip(pos,end))
                    remaining = ceil((distance-travel)*30/speed - 1e-8)
                    due = round(launch+(elapsed+remaining)/30,7)
                    self.writer_shots.append((due,source,target,power,launch,pos,elapsed,speed))
                    if self.trace_motion:
                        self.record("writer_flight", source=source, target=target["name"], bolt=launch,
                                    pos=pos, destination=end, due=due)
                    continue
                pos = end
            elif due > self.t + 1e-8:
                self.writer_shots.append(shot)
                continue
            power = self.hostile_power(source, power)
            hit = self.hostile_hit(source, target, power, "arts")
            if self.trace_motion:
                self.record("impact" if hit else "miss", source=source, target=target["name"],
                            bolt=launch, pos=pos if speed else self.shot_point(target))

    def mantra_targets(self, unit, profile, original):
        # S3 has selectTargetTiming=1 and alwaysIncludeTarget=1. Keep a live
        # initial lock, then resolve the other slot using current positions.
        locked = [e for e in original if self.enemies.get(e["id"]) is e and not e["hidden"]]
        if not locked:
            return []
        if not self.keep_secondary:
            locked = locked[:1]
        slots = profile["targets"]-len(locked)
        if slots <= 0:
            return locked
        rest = [e for e in self.visible() if all(e is not x for x in locked)
                and (not e["air"] or profile.get("air"))
                and (e["block"] == MANTRA or self.in_range(e, unit))]
        rest.sort(key=lambda e: (e["block"] != MANTRA, e["remaining"], e["id"]))
        return locked + rest[:slots]

    def land(self):
        preparing, self.windups = self.windups, []
        if self.flights:
            self.flight_step()
        if self.writer_shots:
            self.advance_writers()
        for prep in preparing:
            launch, shot = prep[:2]
            _, unit, profile_at_start, _, _ = shot
            if (self.ines_expiry and unit["name"] == INES and self.load[INES] == 2
                    and not unit["active"] and unit["p"] is not profile_at_start):
                # Hypothesis: leaving S2 interrupts the windup, retaining its cooldown.
                # Shots already in self.flights do not pass through this branch.
                self.record("interrupted", name=unit["name"], reason="skill_end")
            elif (self.units.get(unit["name"]) is not unit or unit["stun"] > self.t
                    or (len(prep) == 3 and not prep[2] and unit["p"] is not profile_at_start)
                    or (unit["p"] is not profile_at_start and unit["active"]
                        and self.cfg["reset_on_skill"])):
                self.record("interrupted", name=unit["name"])
            elif (len(prep) == 3 or self.retry_lost_aim) and not any(
                    self.enemies.get(e["id"]) is e and not e["hidden"] for e in shot[-1]):
                group = unit.get("_aim")
                retry = self.retry_lost_aim and (group is None or (
                    group[0] is profile_at_start and not any(
                        self.enemies.get(x["id"]) is x and not x["hidden"] for x in group[1])))
                if retry:
                    unit["next"] = self.t
                    if (group and unit["p"] is profile_at_start
                            and not (self.speed_on_hit and unit["name"] == INES and self.load[INES] == 2)):
                        unit["speed"] = group[2]
                    self.record("launch_failed", name=unit["name"], reason="target_gone",
                                targets=[x["id"] for x in shot[-1]], ready=self.t)
                else:
                    self.record("interrupted", name=unit["name"])
            elif launch <= self.t + 1e-8:
                if self.impact_stats:
                    shot = (*shot[:3], unit["atk"], shot[-1])
                if (unit["name"] == INES and self.load[INES] == 2
                        and getattr(self, 'ines_s2_dp', 'start') == 'launch'):
                    gain = profile_at_start.get("dp_hit", 0)
                    self.dp += gain
                    if self.trace_motion and gain:
                        self.record("attack_dp", name=unit["name"], amount=gain)
                if len(prep) == 3:
                    selected = shot[-1]
                    if (self.late_secondary and unit["name"] == MANTRA and self.load[MANTRA] == 3
                            and profile_at_start.get("chain")):
                        selected = self.mantra_targets(unit, profile_at_start, selected)
                        if self.trace_motion:
                            self.record("lock", name=MANTRA, initial=[e["id"] for e in shot[-1]],
                                        targets=[e["id"] for e in selected])
                    for target in selected:
                        if self.enemies.get(target["id"]) is not target or target["hidden"]:
                            if self.trace_motion:
                                self.record("miss", name=unit["name"], target=target["id"])
                            continue
                        origin = self.shot_point(unit, True)
                        single = (*shot[:-1], [target])
                        if prep[2]:
                            self.flights.append((round((round(launch*30)+1)/30,7), origin, prep[2], single))
                        else:
                            self.pending.append(single)
                        if self.trace_motion:
                            self.record("launch", name=unit["name"], target=target["id"], pos=origin, destination=self.shot_point(target))
                else:
                    self.pending.append(shot)
            else:
                self.windups.append(prep)
                continue
            if self.retry_lost_aim and len(prep) == 3:
                unit.pop("_aim", None)
        queue, self.pending = self.pending, []
        for t, u, p, atk, targets in queue:
            if self.t + 1e-8 < t:
                self.pending.append((t, u, p, atk, targets))
                continue
            n = u["name"]
            for e in targets:
                i = e["id"]
                invalid = self.enemies.get(i) is not e or e["hidden"]
                if self.trace_motion and "_jump" in p:
                    start, first, second, leg = p["_jump"]
                    self.record("chain_miss" if invalid else "chain_impact", name=n, target=i,
                                id=first, pair=second, release=start, leg=leg, pos=e["pos"])
                elif self.trace_motion and not invalid:
                    self.record("impact", name=n, target=i, pos=self.shot_point(e))
                if invalid:
                    continue
                power = self.impact_attack(u, p, atk)
                if self.impact_stats and self.trace_motion:
                    self.record("power_sample", name=n, target=i, release_atk=atk, applied_atk=power,
                                phase="release" if "_jump" in p or p.get("attack_phase")=="release"
                                else "impact" if self.units.get(n) is u else "release_fallback")
                if n == INES:
                    if self.load[n] == 3 or (self.load[n] == 2 and
                            getattr(self, 'ines_s2_dp', 'start') == 'impact' and
                            (not self.active_impact_dp or
                             (self.units.get(n) is u and u["active"] and u["p"] is p))):
                        # The launched projectile still deals damage after S2 ends.
                        gain = p.get("dp_hit", 0)
                        self.dp += gain
                        if self.trace_motion and gain and self.load[n] == 2:
                            self.record("attack_dp", name=n, amount=gain, target=i, phase="impact")
                    power += p["steal"] * len(u["stolen"] & self.enemies.keys())
                    if self.units.get(n) is u:
                        if i not in u["stolen"]:
                            u["stolen"].add(i)
                            e.update(weaken=p["steal"], bind=self.t + p["bind"])
                            if self.trace_motion:
                                self.record("first_bind", name=n, target=i, pos=e["pos"], until=e["bind"])
                        if u["active"] and p.get("steal_speed"):
                            delta = min(p["steal_speed"], max(0, p["steal_cap"] - e["aspd_loss"]))
                            e["aspd_loss"] += delta
                            if self.speed_on_hit and self.load[n] == 2:
                                # Preserve the current cooldown. Only a successful S2 hit
                                # can change the speed sampled by the next attack.
                                u["speed"] = min(p["steal_cap"], u["speed"] + delta)
                                if self.trace_motion:
                                    self.record("steal_speed", name=n, target=i, gained=delta,
                                                speed=u["speed"], loss=e["aspd_loss"])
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
                    radius = p["element_radius"]
                    if n == TRAG and self.load[n] == 3 and (
                            not self.profile_nerve_radius or "nerve_splash" in self.plan.get("model", {})):
                        radius = self.cfg["nerve_splash"]
                    add = .03 if n == TRAG and self.cfg["trago_potential"] >= 3 else 0
                    # A normal projectile already in flight does not inherit S3 ticks or cage.
                    actor = u
                    if self.trag_projectile and n == TRAG and p is not u["p"]:
                        actor = dict(u, p=p, atk=power if self.impact_stats else atk)
                    for x in self.nerve_targets(e, radius):
                        self.nerve(x, power * (p["element" if x is e else "element_near"] + add), actor)
                for _ in range(p.get("hits", 1)):
                    self.hit(n, e, power, p["type"])
                if "_bounce" in p:
                    other = p["_bounce"]
                    release, first, pair, _ = p["_jump"]
                    if self.enemies.get(pair) is other and not other["hidden"]:
                        self.chain_leg(u, power, self.shot_point(e), other, release, first, pair, 2)
                    elif self.trace_motion:
                        self.record("chain_miss", name=n, target=pair, id=first, pair=pair,
                                    release=release, leg=2, pos=e["pos"], reason="lost_pair")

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

    @staticmethod
    def enemy_attack(e):
        return max(0, e["atk"] - e["weaken"]) * (2.5 if e["stolen"] else 1)

    def hostile_power(self, source, saved, coin=False):
        # Spawn IDs are unique for the lifetime of a run.
        e = self.enemies.get(source) if self.impact_stats else None
        if e is None:
            return saved
        return self.enemy_attack(e) * (self.cfg["coin_scale"] if coin else 1)

    def coin_impacts(self):
        pending, self.coins_in_flight = self.coins_in_flight, []
        for due, i, u, atk in pending:
            if due > self.t + 1e-8:
                self.coins_in_flight.append((due, i, u, atk))
            elif not self.hostile_hit(i, u, self.hostile_power(i, atk, coin=True), "physical"):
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

    def aim_present(self, u):
        if u.get("drone"):
            return self.drone_targets.get(u["pos"]) is u
        if u.get("ridge"):
            return self.stage.ridges.get(u["pos"]) is u
        return self.units.get(u["name"]) is u

    def cancel_aim(self, e, reason):
        locked = e.pop("swing", None)
        if not locked:
            return
        # A vanished target prevents release, including on the launch tick.
        # Interrupts and loss of range on a living target retain the cooldown.
        retry = (self.retry_lost_aim and reason == "lost"
                 and not any(self.aim_present(u) for u in locked))
        if retry:
            e["next"] = e["stop"] = self.t
        if self.trace_motion:
            self.record("aim_cancel", id=e["id"], target=locked[0]["name"],
                        reason="target_gone" if retry else reason, retry=retry, ready=e["next"])

    @staticmethod
    def animation_delay(base_delay, effective_speed, base_speed):
        # Hypothesis: no slow-motion playback below the base attack speed.
        # Preserve the source delay for each attack, independent of its period.
        return base_delay * min(1., base_speed / effective_speed)

    @staticmethod
    def clip_times(start, interval, clip):
        # Resource OnAttack and duration in seconds, max animation scale 1.
        # Shorten only clips which would exceed the available cycle.
        event, duration = clip
        scale = min(1., interval/duration)
        def frame(delta):
            return round(ceil(30*(start+delta*scale)-2e-6)/30, 7)
        return frame(event), frame(duration)

    def hostile(self, e):
        tr = self.units.get(TRAG)
        speed = max(20, e["speed"] - e["aspd_loss"]
                    + (tr["p"]["burst_aspd"] if tr and e["burst"] > 0 else 0))
        if self.cfg["dynamic_speed"] and self.t < e["next"]:
            e["next"] = self.t + (e["next"]-self.t) * e.get("last_speed",speed)/speed
            e["last_speed"] = speed
        if self.t < e["stun"] or e.get("stealing") or e.get("_writing") or e.get("_write_end", 0) > self.t + 1e-8:
            self.cancel_aim(e, "disabled")
            return
        if "swing" not in e and (self.t < e["next"] or
                self.contact_ticks and self.t+1e-8 < e.get("_contact_ready",0)):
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
                and (not self.water_hidden or self.t >= u.get("_exposed", 0))
                and self.hostile_in_range(e, u, r)
            )
        ]
        if r and self.drone_targets:
            targets.extend(u for u in self.drone_targets.values() if self.t >= u["exposed"]
                           and self.hostile_in_range(e, u, r))
        ridge = self.stage.ridges.get(e.get("ridge"))
        if ridge and e["block"] == ridge["name"]:
            targets = [ridge]
        if not targets:
            self.cancel_aim(e, "lost")
            return
        if (self.retry_lost_aim and "swing" in e
                and not any(self.aim_present(x) for x in e["swing"])):
            self.cancel_aim(e, "lost")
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
            if self.limit_slow_animation:
                windup = self.animation_delay(windup, speed, e["speed"])
            elif self.cfg["swing_scaled"]:
                windup *= 100/speed
            e["stop"] = self.t + windup
            clip = e.get("attack_clip") if self.resource_attacks is not None else None
            if clip:
                e["stop"], e["motion_end"] = self.clip_times(self.t, interval, clip)
            if self.hostile_frames:
                e["stop"] = round(ceil(30*e["stop"] - 2e-6)/30, 7)
                e["next"] = round(ceil(30*e["next"] - 2e-6)/30, 7)
            count = self.cfg["coin_targets"] if e["coins"] else (1 if self.cfg["lock_target"] else None)
            e["swing"] = targets[:count]
            if ridge or e["coins"] or self.trace_motion:
                self.record("aim", id=e["id"], target=targets[0]["name"], pos=e["pos"])
                if self.trace_motion and (self.scaled_hostile or self.limit_slow_animation):
                    self.record("hostile_cycle", id=e["id"], target=targets[0]["name"],
                                speed=speed, ready=e["next"], release=e["stop"],
                                animation_end=e.get("motion_end"))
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
            if self.trace_motion:
                self.record("cancel", id=e["id"], resume=e["stop"], left=e["para"],
                            pos=e["pos"], target=targets[0]["name"], next_attack=e["next"])
            else:
                self.record("cancel", id=e["id"], resume=e["stop"], left=e["para"])
            if m:
                self.hit(MANTRA, e, m["atk"] * m["p"]["paralyze"], "element")
            return
        if self.finish_motion and "motion_end" in e:
            e["stop"] = e["motion_end"]
        atk = self.enemy_attack(e)
        if ridge:
            self.stage.strike(ridge, e["id"], atk, self.t)
            if ridge["pos"] not in self.stage.walls:
                for other in self.enemies.values():
                    if other.get("ridge") == ridge["pos"]:
                        other.pop("ridge")
                        other["block"] = None
                        self.cancel_aim(other, "lost")
                        self.record("unblock", id=other["id"], name=ridge["name"])
            return
        if e["coins"]:
            atk *= self.cfg["coin_scale"]
            e["coins"] -= 1
            for u in targets:
                due = self.t + self.cfg["coin_projectile"]
                if self.trace_motion:
                    self.record("coin", id=e["id"], target=u["name"], due=due, left=e["coins"],
                                pos=self.shot_point(e, True), destination=self.shot_point(u))
                else:
                    self.record("coin", id=e["id"], target=u["name"], due=due, left=e["coins"])
                self.coins_in_flight.append((due, e["id"], u, atk))
            if not self.cfg["coin_projectile"]:
                self.coin_impacts()
        elif self.apk_motion and n == "挟潮・来":
            self.launch_writer(e, targets[0], atk)
        else:
            self.hostile_hit(e["id"], targets[0], atk, "arts" if n == "挟潮・来" else "physical")

    def advance(self, dt):
        t = self.t
        if self.guide_before_move:
            for _, _, _, shot in self.flights:
                target = shot[-1][0]
                if target.get("_guide_time") != t:
                    target.update(_guide_time=t, _guide_point=self.shot_point(target))
        if self.contact_ticks:
            for e in self.enemies.values():
                e["_before_move"] = tuple(e["pos"])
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
                    if "_normal_ready" in u:
                        ready = u.pop("_normal_ready")
                        # Keep cooldown for a disabled attacker or an outstanding windup.
                        if t >= u["stun"] and not any(w[1][1] is u for w in self.windups):
                            u["next"] = max(t, ready)
                            if self.trace_motion:
                                self.record("resume_normal", name=n, ready=u["next"])
                    if (self.rescale_expiry and n == INES and self.load[n] == 2
                            and u["next"] > t and u["speed"]):
                        # Preserve fractional cycle progress as the S2 bonus expires.
                        base_speed = u["base"].get("speed", 100)
                        old = u["next"]
                        u["next"] = t + (old-t)*(p.get("speed",100)+u["speed"])/base_speed
                        if self.trace_motion:
                            self.record("expiry_cycle", name=n, previous=old, ready=u["next"],
                                        lost=u["speed"])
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
                and (self.pulse_contains(e, mag, z)
                     or any(near(z, d) for d in self.drones))
            ):
                if self.trace_motion:
                    self.record("pulse_target", name=MAG, target=e["id"], pos=e["pos"],
                                binding=binding, center=z in mag["area"])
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
            if z in self.shadow or (self.shadow and touch and self.aura_overlap(e, self.shadow)):
                factor *= 0.7
            e["fragile"] = 0
            for n in (INES, SUZU, ASH):
                u = self.units.get(n)
                if u and (z in u["area"] or (touch and (self.aura_overlap(e, u["area"]) if self.aura_body else self.in_range(e, u)))):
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

    def can_block(self, enemy, unit):
        if self.tile_block and not unit.get("token") and not self.cfg["attack_block_radius"]:
            # Tile plus the enemy search collider. Keep explicit attack overrides.
            x,y = enemy["pos"]
            a,b = unit["pos"]
            return (max(0.,abs(x-a)-.5)**2 + max(0.,abs(y-b)-.5)**2
                    <= enemy.get("block_width",self.cfg["reach"])**2 + 1e-12)
        return dist(enemy["pos"],unit["pos"]) <= (
            self.cfg["attack_block_radius"] or self.cfg.get("block_radius",0.69))

    def contact_check(self, e, u, retained):
        if not self.contact_ticks or u.get("token"):
            return self.can_block(e, u)
        if retained:
            return self.can_block(e,u) or e.get("_held_at") == (u["order"],tuple(e["pos"]))
        if u.get("deployed") == self.t or dist(e["pos"],u["pos"]) <= .5:
            return self.can_block(e, u)
        tick = round(self.t*30)
        if abs(self.t*30-tick)>2e-6 or (tick-1)%3:
            return False
        if self.can_block(e,u):
            return True
        # Project only along the actual displacement, never across a teleport.
        pos = e["pos"]
        prev = e.get("_before_move",pos)
        if not 0 < dist(pos,prev) < .25:
            return False
        return self.can_block(dict(e,pos=tuple(x+2*(x-y) for x,y in zip(pos,prev))),u)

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
            if self.t < u["stun"] or (not u.get("air_block") and (
                TILES[u["pos"]]["heightType"] != "LOWLAND"
                or u["pos"] in self.stage.walls
            )):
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
                if free[n] >= need and self.contact_check(e, self.units[n], old == n):
                    e["block"] = n
                    free[n] -= need
                    if old != n:
                        if self.contact_ticks and not self.units[n].get("token"):
                            e["_held_at"] = (self.units[n]["order"],tuple(e["pos"]))
                            e["_contact_ready"] = self.t+1/30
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

    def skill_wait(self, a, actor):
        """A selected manual skill must stay on the same deployment until ready."""
        require(a.get("op") == "skill" and set(a) == {"op","name","slot","t","ready_timeout"},
                "invalid conditional skill")
        budget = a["ready_timeout"]
        require(type(budget) in (int,float) and isfinite(budget) and budget >= 0,
                "invalid skill wait timeout")
        n = a["name"]
        u = self.units.get(n)
        require(u is not None and (actor is None or actor is u)
                and a["slot"] == self.load[n] and a["slot"] > 0, "absent or wrong slot")
        b = u["base"]
        require(not b.get("auto") and b["need"] > 0, "automatic skill")
        if u["active"] or self.t < u["stun"] or u["sp"] + 1e-6 < b["need"]:
            return u
        return None

    def run(self, until, samples, hz, *, resume=False):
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
        prior = 0
        previous_time = None
        for i, s in enumerate(DATA["spawns"]):
            # Alternate clock: pause only the scheduler during stamp animation.
            delay = self.cfg["spawn_interval"]
            if self.cfg["fly_interval"] and TILES.get(tuple(DATA["routes"][s["route"]]["start"]),{}).get("tileKey")=="tile_flystart":
                delay = self.cfg["fly_interval"]
            stamps = max(0, ceil((s["t"]-RULES["stamp_first"])/(RULES["period"]-delay))) if delay else 0
            # Experimental scheduler cost per earlier wave enemy. Keep simultaneous
            # groups together. Summons from battle effects never enter this queue.
            if s["t"] != previous_time:
                prior, previous_time = i, s["t"]
            queued = prior/30 if self.wave_clock == "queue" else 0
            at = self.wave_times[i] if self.wave_times is not None else s["t"]+stamps*delay+queued
            spawns[round(at,7)].append((i, s))
        times = {round(i / hz, 7) for i in range(ceil(hz * until))} | {until}
        input_times = tuple(actions)
        times.update(t for t in actions.keys() | spawns.keys() if t <= until)
        wanted = sorted(set(samples) | {until}, reverse=True)
        require(wanted[-1] >= 0 and wanted[0] <= until, "sample bounds")
        # A branch starts after an already simulated regular tick. Avoid
        # spawning, engaging, or dispatching the actions of that tick twice.
        # The caller must keep the prefix, model, seed, and tick rate fixed.
        if resume:
            require(self.life and not self.victory() and not self.errors
                    and self.t < wanted[-1] and abs(self.t*hz-round(self.t*hz)) < 1e-5,
                    "invalid branch point")
            require(not any("ready_timeout" in a for a in self.plan["events"] if a["t"] <= self.t),
                    "cannot branch from a skill wait")
            times = {t for t in times if t > self.t}
            times.update(t for t in getattr(self, "_branch_due", ()) if self.t < t < until)
        # Retain all previously queued future transitions, even if an object
        # expires before the deadline. A full run still ticks at those times.
        self._branch_due = {t for t in getattr(self, "_branch_due", ()) if t > until} if resume else set()
        queue = list(times)
        executed = sum(len(a) for t,a in actions.items() if t <= self.t) if resume else 0
        waiting_actor = None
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
                    if "ready_timeout" in a:
                        waiting_actor = self.skill_wait(a, waiting_actor)
                        if waiting_actor is not None:
                            # Check on simulation frames only, not at observation times.
                            deadline = round(a["t"] + a["ready_timeout"], 7)
                            require(t < deadline, "skill wait timeout")
                            check = min(round((int(round(t*hz, 5)) + 1) / hz, 7), deadline)
                            require(check > t, "invalid skill wait tick")
                            require(len(actions[t]) == 1 or a is actions[t][-1],
                                    "skill wait overlaps next action")
                            require(not any(t < other < check for other in input_times),
                                    "skill wait overlaps next action")
                            actions[check].insert(0, a)
                            if check <= until and check not in times:
                                heappush(queue, check)
                                times.add(check)
                            continue
                        self.record("skill_ready",name=a["name"],requested=a["t"],
                                    waited=round(t-a["t"],7))
                        a = dict(a, t=t)
                        del a["ready_timeout"]
                    self.action(a)
                    executed += 1
                except (ValueError, KeyError, TypeError, IndexError) as err:
                    waiting_actor = None
                    self.error(err, a)
                    if not self.diagnostic:
                        break
            if self.errors and not self.diagnostic:
                break
            self.engagement()
            if self.cached_rank and abs(t*hz-round(t*hz)) < 2e-6:
                # Hypothesis: attack selectors read the distance from the last
                # completed tick. Visibility, block and range remain live.
                for enemy in self.enemies.values():
                    if enemy["hidden"]:
                        enemy.pop("_rank_distance", None)
                    else:
                        enemy["_rank_distance"] = enemy["remaining"]
            # Resolve timed transitions at their deadline, including between
            # movement ticks. Observations never add simulation steps.
            if self.cfg["deadlines"]:
                due = [self.stage.next_stamp, self.stage.pending_print]
                if self.apk_motion:
                    due.extend(item[0] for items in (self.flights, self.writer_shots, self.windups) for item in items)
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
                    if when > until and when > t + 1e-8:
                        self._branch_due.add(round(when,7))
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
