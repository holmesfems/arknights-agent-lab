"""Opt-in PRTS mechanics on top of the hash-frozen R5 engine."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import replay
import shoal
from battle import CAGE, CLOSURE, MAG, TRAG, TILES, cell, near, dist

GROUND_SQUARED = 0.49999037
EPS = 1e-7


def tile(pos):
    return tuple(round(x) for x in pos)


def touched(pos, radius):
    """Intersect a disk with closed unit squares, including diagonal corners."""
    x, y = pos
    cells = set()
    for i in range(math.ceil(x-radius-.5-EPS), math.floor(x+radius+.5+EPS)+1):
        for j in range(math.ceil(y-radius-.5-EPS), math.floor(y+radius+.5+EPS)+1):
            if max(0, abs(x-i)-.5)**2 + max(0, abs(y-j)-.5)**2 <= radius**2 + 1e-12:
                cells.add((i, j))
    return cells


class Mechanics(replay.PeriodicBattle):
    regular = coins = outgoing = True
    pulse = splash = True
    blocking = True

    def __init__(self, plan, diagnostic):
        super().__init__(plan, diagnostic)
        overrides = plan.get("model", {})
        if self.outgoing and "reach" not in overrides:
            self.cfg["reach"] = .1
        if self.splash and "nerve_splash" not in overrides:
            self.cfg["nerve_splash"] = 1.3
        if self.pulse:
            # Dispatch the pulse through affected(), separately from normal attacks.
            if "mag_center" not in overrides:
                self.cfg["mag_center"] = False
        r = self.cfg["attack_block_radius"]
        self.block_squared = r*r if r else GROUND_SQUARED
        self.nearest = math.inf

    def overlaps(self, e, area):
        if not self.outgoing:
            return super().overlaps(e, area)
        key = (*e["pos"], self.cfg["reach"])
        if e.get("range_key") != key:
            e["range_key"] = key
            e["touch"] = touched(e["pos"], key[-1])
        return not area.isdisjoint(e["touch"])

    def affected(self, e, u):
        if self.pulse and u["name"] == MAG and self.load[MAG] == 1:
            return tile(e["pos"]) in u["area"]
        return super().affected(e, u)

    def hostile(self, e):
        if e["name"] == "挟潮・来" and TRAG in self.units:
            self.nearest = min(self.nearest, dist(e["pos"], self.units[TRAG]["pos"]))
        # R5 owns the target ordering and launch checks. Expand the query only,
        # never turn a melee-only attack into a ranged attack.
        radius, coin = e["radius"], self.cfg["coin_radius"]
        prior = "swing" in e
        try:
            if e["name"] == "旺財":
                if self.coins and e["coins"] and coin > 0:
                    self.cfg["coin_radius"] += .25
            elif self.regular and (radius > 0 or e["stolen"]):
                e["radius"] += .25
            super().hostile(e)
            if not prior and e.get("swing") and e["name"] == "挟潮・来":
                self.record("writer_aim", id=e["id"], target=e["swing"][0]["name"],
                            pos=e["pos"], launch=e["stop"])
        finally:
            e["radius"], self.cfg["coin_radius"] = radius, coin

    def scan_due(self, u):
        # Deadlines between movement ticks must not cause extra searches.
        slot = math.floor((self.t - u["deployed"] + EPS) * 10)
        if slot <= u.get("_block_slot", -1):
            return False
        u["_block_slot"] = slot
        return True

    def assign(self, free, candidates):
        for n, count in free.items():
            u = self.units[n]
            if not self.scan_due(u) or not count:
                continue
            x, y = u["pos"]
            nearby = []
            for e in candidates:
                if e["block"] is not None or e["need"] > count:
                    continue
                d2 = (e["pos"][0]-x)**2 + (e["pos"][1]-y)**2
                if d2 <= self.block_squared:
                    nearby.append((d2, e["id"], e))
            for _, _, e in sorted(nearby):
                if count >= e["need"]:
                    e["block"] = n
                    count -= e["need"]
                    self.record("block", id=e["id"], name=n)
            free[n] = count


    def engagement(self):
        # Keep the frozen stage/cage/wall order. Only ordinary blocks poll.
        if not self.blocking:
            return super().engagement()
        candidates = []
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
            if (old in free and free[old] >= e["need"]
                    and math.dist(e["pos"], self.units[old]["pos"])**2 <= self.block_squared):
                free[old] -= e["need"]
                e["block"] = old
            else:
                candidates.append(e)
        self.assign(free, candidates)
        for u in self.units.values():
            self.attack(u)
        for e in visible:
            if e["hp"] > 0:
                self.hostile(e)
        self.dp = min(99, self.dp)


def install(mode="field"):
    replay.install()
    if mode == "r5":
        return shoal.Battle
    groups = {"geometry": {"outgoing", "regular", "coins"}, "skills": {"pulse", "splash"}}
    keys = groups["geometry"] | groups["skills"] | {"blocking"}
    groups["full"] = keys
    groups["field"] = {"outgoing", "pulse", "blocking"}
    groups["inbound"] = {"regular", "coins"}
    groups["standard"] = {"outgoing", "regular", "pulse", "blocking", "splash"}
    if mode not in groups and mode not in keys:
        raise ValueError(mode)
    enabled = groups.get(mode, {mode})
    flags = {k: k in enabled for k in keys}
    cls = type("R6Battle", (Mechanics,), flags)
    shoal.engine.Battle = shoal.Battle = cls
    return cls


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument("--profile", default="field")
    if "-h" in sys.argv or "--help" in sys.argv:
        print("R6 --profile field (default), full, r5, outgoing, regular, coins, "
              "pulse, splash, blocking, geometry, inbound, skills or standard")
    args, rest = parser.parse_known_args()
    sys.argv[1:] = rest
    install(args.profile)
    if not any(a == "--hz" or a.startswith("--hz=") for a in sys.argv):
        sys.argv.extend(["--hz", "30"])
    raise SystemExit(shoal.engine.main())
