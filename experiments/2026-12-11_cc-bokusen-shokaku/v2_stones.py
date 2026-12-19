"""Wang S2 and Tragodia S3 for the second CC920 reference, offline only.

Use after the 920 bootstrap has loaded g28/replay. Keep the old roster, price
table and S2 clip unchanged so a V1 replay can run in the same interpreter.
"""
from math import ceil, dist

from battle import BANNED, TILES, TRAG, WANG, cell, position, require
from replay import POLL


def talent_target(pos, reserved, occupied, *, ground_first=True, gate_first=True):
    """R7's observed order. Equal ranks keep the up/right/down/left order."""
    x, y = pos
    neighbours = ((x, y-1), (x+1, y), (x, y+1), (x-1, y))

    def priority(q):
        tile = TILES[q]
        placeable = q not in BANNED and tile["buildableType"] != "NONE"
        # Video 139.45 s: (7,1) links up to (7,0), not the banned high tile.
        high = tile["heightType"] != "LOWLAND"
        if ground_first:
            # Intrinsically non-buildable terrain (e.g. the flying gate)
            # differs from high ground closed by the contract.
            return q not in occupied, gate_first and tile["buildableType"] != "NONE", high, placeable
        return q not in occupied, placeable, placeable and high

    return min((q for q in neighbours if q in TILES and 0 <= q[0] <= 9
                and q[1] >= 0 and q not in reserved), key=priority, default=None)


class StonesMixin:
    def __init__(self, plan):
        # The ally HP contract reduces the S3 cage to ceil(3 * 0.5) hits.
        model = dict(contract_cage=True, trago_potential=6)
        model.update(plan.get("model", {}))
        super().__init__(dict(plan, model=model))
        self._talent_due = None
        if self.load.get(WANG) == 2:
            # pv2/17.jpg and 18.jpg: 378 ATK, 815 HP, TRP-X, cost 11, seven
            # stones costing 2. The brief's P1 control uses modules[WANG]="".
            equipped = self.spec[WANG][0]["module"] == "X"
            for p in self.spec[WANG]:
                if equipped:
                    p.update(potential=5, cost=11, stone_spawn_max=10)
                else:
                    p.update(potential=1, cost=12, atk=669, stones=6, stone_max=7,
                             stone_spawn_max=9, stone_bonus=.10, stone_ignore=9)
            self.prices[WANG] = self.spec[WANG][0]["cost"]
        if self.load.get(TRAG) == 3:
            # resume920.Resume overwrites both profiles with the basic ATK
            # of the S2 support. Restore the active S3 multiplier.
            normal, active = self.spec[TRAG]
            active["atk"] = normal["atk"] * 2.25

    def dispatch(self, a):
        if a.get("value") == "Cat":
            require(self.load.get(TRAG) == 2, "Cat requires Tragodia S2")
        if a.get("value") == "Stone" and "cost" in a:
            # FrozenBattle.action checks the old global price before device().
            require(a["cost"] == self.spec[WANG][0]["stone_cost"], "device cost mismatch")
            a = {k: v for k, v in a.items() if k != "cost"}
        placing = a["op"] == "deploy" and a.get("name") == WANG and WANG not in self.units
        super().dispatch(a)
        if placing and WANG in self.units:
            self.stock = self.units[WANG]["base"]["stones"]

    def cast(self, u):
        super().cast(u)
        if u["name"] == WANG:
            self.stock = min(self.stock, u["base"]["stone_max"])

    def attack(self, u):
        if u["name"] != TRAG or not u["active"] or self.load[TRAG] != 3:
            return super().attack(u)
        before = len(self.windups)
        super().attack(u)
        # Resume.attack applies the 27F S2 loop even to the 6F direct S3
        # attack. Preserve G28's frame rounding and any other pending shots.
        if len(self.windups) > before:
            _, shot, velocity = self.windups[before]
            release = round((ceil(self.t * 30 - 2e-6) + 6) / 30, 7)
            self.windups[before] = (release, (release, *shot[1:]), velocity)
            if self.log[-1]["event"] == "attack":
                self.log[-1].update(launch=release, impact=release)

    def device(self, a):
        if a["value"] != "Stone":
            return super().device(a)
        q = position(a["pos"])
        require(self.load.get(WANG) == 2 and WANG in self.units and self.stock > 0
                and self.t - self.last_stone >= 3.9999, "stone unavailable")
        require(q not in self.reserved() and q not in BANNED
                and TILES[q]["buildableType"] != "NONE", "stone tile")
        # R6/REPORT.md: a full-tile exclusion rejects several filmed moves.
        # Keep G28's configurable ground contact radius. Flyers can trigger
        # traps, but do not prevent manual placement.
        require(not any(not e["air"] and dist(e["pos"], q) <= self.cfg["stone_occupancy"]
                        for e in self.visible()), "enemy on stone tile")
        self.dp = self.pay(self.spec[WANG][0]["stone_cost"], a)
        self.stock -= 1
        self.last_stone = self.t
        self._place_stone(q, self.t, manual=True)
        # r7/README.md: first airborne frame at +7F. At most one talent can
        # be pending because the next manual deployment is four seconds away.
        self._talent_due = (self.t + 7/30, q, self.t)

    def _place_stone(self, pos, start, *, manual):
        self.stones[pos] = {}
        self.placed[pos] = (self.t, manual)
        for q, axes in self.stones.items():
            # Remember linked directions even after a neighbour disappears.
            for axis in (0, 1):
                count = 1
                for sign in (-1, 1):
                    z = list(q)
                    while count < 3:
                        z[axis] += sign
                        if tuple(z) not in self.stones:
                            break
                        count += 1
                if count > 1:
                    axes[axis] = max(axes.get(axis, 0), count)
            if not axes or q in self.period:
                continue
            # R6 link clock starts at the manual input, including for the
            # delayed talent. G28 PeriodicBattle handles polling and hits.
            placed, hand = self.placed[q]
            link = start + POLL["adjacent_link" if manual and q == pos else "link"]/30
            first = link + POLL["wait"]/30
            step = POLL["manual_period" if hand else "auto_period"]
            if hand:
                delta = round((first - placed)*30)
                first = placed + (delta + (POLL["manual_phase"] - delta) % step)/30
            self.period[q] = step/30
            self.ready_at[q] = round(first, 7)
            if q != pos:
                self.record("stone_link", pos=q, manual=hand, ready=self.ready_at[q], link=link)
        self.record("stone_placed", pos=pos, manual=manual, ready=self.ready_at.get(pos))

    def cage(self, pos, u, source=None):
        # PRTS 望: a talent projectile vanishes on subsequent deployment.
        # Test whether cage creation counts. Keep G28's other placement checks.
        if not self.cage_over_auto or pos not in self.stones or self.placed.get(pos, (0, True))[1]:
            return super().cage(pos, u, source)
        stones = self.stones
        self.stones = stones.copy()
        del self.stones[pos]
        try:
            super().cage(pos, u, source)
        finally:
            self.stones = stones
        if self.cage_name(pos) in self.units:
            del self.stones[pos]
            self.forget(pos)
            self.record("cage_replaced_auto", pos=pos)

    def engagement(self):
        if self._talent_due and self.t + 1e-7 >= self._talent_due[0]:
            _, origin, start = self._talent_due
            self._talent_due = None
            if self.placed.get(origin) == (start, True):
                count = sum(not manual for _, manual in self.placed.values())
                if count < self.spec[WANG][0]["stone_spawn_max"]:
                    target = talent_target(origin, self.reserved(),
                                           {cell(e["pos"]) for e in self.visible()},
                                           ground_first=self.ground_first, gate_first=self.gate_first)
                    if target is not None:
                        self._place_stone(target, start, manual=False)
        super().engagement()
