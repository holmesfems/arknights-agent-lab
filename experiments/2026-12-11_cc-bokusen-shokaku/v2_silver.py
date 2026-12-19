"""Reference 2, SilverAsh S3 (panels 2, 4 and 85 in tmp/cc/pv2).

The G28 S3 profile supplies the 48 s skill, +9 and 24 two-second
payments. Run50 consumes stock_sp on placement (+4 SP, next CD x0.8).
"""
from math import hypot

SILVER = "凛御シルバーアッシュ"
TEXAS = "テキサス"
EYE_COST = 19  # token_10057_svash2_eagle3, operator_profile
FORWARD = {"up": (0, -1), "down": (0, 1), "right": (1, 0), "left": (-1, 0)}


class SilverMixin:
    """Use the S3 Eye card's cost and swap the first deployment prices once."""

    def __init__(self, plan):
        super().__init__(plan)
        for profile in self.spec[SILVER]:
            profile.update(potential=5, hp=2498, defense=542, cd=70)
        active = self.spec[SILVER][1]
        self._silver_fragile = active["fragile"]
        self._silver_aim = self._silver_shot = None
        self._swapped_cards = ()
        # S3 applies fragility to enemies hit, not the entire targeting area.
        active.update(fragile=0, targets=1, air=True)

    def attack(self, u):
        if u["name"] != SILVER or not u["active"]:
            return super().attack(u)
        if self.t + 1e-8 < u["next"] or self.t < u["stun"]:
            return
        # Target a single enemy using G28's block and distance priority.
        target = min((e for e in self.visible()
                      if e["block"] == SILVER or self.in_range(e, u)),
                     key=lambda e: (e["block"] != SILVER,
                                    e.get("_rank_distance", e["remaining"]), e["id"]),
                     default=None)
        if target is None:
            return
        period = u["p"]["interval"] * 100 / (100 + u["speed"])
        clip = self.ally_clips[u["p"]["id"]]["Skill_3_Combat"]
        launch, _ = self.clip_times(self.t, period, clip)
        self._silver_aim = (launch, u, target)
        self.stats[SILVER]["attacks"] += 1
        self.record("attack", name=SILVER, targets=[target["id"]], launch=launch, impact=None)
        u["next"] = self.t + period

    def land(self):
        super().land()
        if self._silver_aim and self.t + 1e-8 >= self._silver_aim[0]:
            launch, u, target = self._silver_aim
            self._silver_aim = None
            if self.units.get(SILVER) is u and u["active"] and self.t >= u["stun"]:
                if self.enemies.get(target["id"]) is target and not target["hidden"]:
                    self._silver_launch(launch, u, target)
                else:
                    u["next"] = self.t
        if self._silver_shot:
            self._silver_flight()

    def _silver_launch(self, launch, u, target):
        # https://prts.wiki/w/凛御银灰 S3 notes. Aim at launch, approximating
        # "too close" by G28's contact radius. Model the main shot only.
        x, y = u["pos"]
        dx, dy = target["pos"][0] - x, target["pos"][1] - y
        length = hypot(dx, dy)
        direction = FORWARD[u["facing"]] if length <= self.cfg["reach"] else (dx/length, dy/length)
        self._silver_shot = (launch, u["pos"], direction, u["atk"], 0., set())

    def _silver_flight(self):
        # Sweep the segment travelled this tick at 10 tiles/s for 0.3 s.
        # The projectile radius is 0.8. Use the same enemy radius as in_range.
        launch, pos, direction, power, start, hit = self._silver_shot
        dx, dy = direction
        end = min(3., max(start, 10 * (self.t - launch)))
        for e in self.visible():
            if e["id"] in hit:
                continue
            x, y = e["pos"][0] - pos[0], e["pos"][1] - pos[1]
            at = max(start, min(end, x*dx + y*dy))
            if hypot(x - at*dx, y - at*dy) <= .8 + self.cfg["reach"]:
                hit.add(e["id"])
                e["silver_weak_until"] = self.t + 2
                self.hit(SILVER, e, power, "physical")
        self._silver_shot = None if end >= 3 - 1e-6 else (launch, pos, direction, power, end, hit)

    def hit(self, n, e, atk, kind, ignore=0):
        previous = e["fragile"]
        if self.t < e.get("silver_weak_until", 0):
            e["fragile"] = max(previous, self._silver_fragile)
        # VanguardsMixin supplies Saileach's fragility first. Battle.hit
        # already amplifies physical and arts damage, but omits true damage.
        if kind == "true":
            atk *= 1 + e["fragile"]
        try:
            return super().hit(n, e, atk, kind, ignore)
        finally:
            e["fragile"] = previous

    def wound(self, i, u, atk, kind):
        if (u["name"] != SILVER or not self.cfg["ash_trait"]
                or self.t - u["deployed"] < 15):
            return super().wound(i, u, atk, kind)
        # Potential 5: 462 + 80, then 462 + 160. G28 adds only 60 at 15 s.
        p = u["p"]
        p["defense"] += 20
        try:
            return super().wound(i, u, atk, kind)
        finally:
            p["defense"] -= 20

    def _silver_stock(self):
        # Operators to the left of the Eye keep their buff until deployment.
        self.stock_sp.update(n for n in self.load if n not in self.units
                             and self.price(n) < EYE_COST)

    def dispatch(self, a):
        if a["op"] != "deploy" or a.get("name") != SILVER:
            return super().dispatch(a)
        saved = self.stock_sp.copy()
        super().dispatch(a)
        if SILVER in self.units:
            # Replace Run50's estimate based on 1.5 times his current price.
            # This otherwise includes expensive cards on his second deployment.
            self.stock_sp = saved
            self._silver_stock()

    def remove(self, n, why):
        super().remove(n, why)
        if n in self.load and SILVER in self.units and self.price(n) < EYE_COST:
            self.stock_sp.add(n)

    def cast(self, u):
        if u["name"] == SILVER and not self.swapped:
            # Select using the displayed costs (Texas Y shows 7), but
            # exchange the bases (11 and 20) before applying her -4.
            bench = [n for n in self.load if not self.used[n]]
            if len(bench) >= 2:
                preferred = [n for n in bench
                             if self.spec[n][0]["job"] in ("前衛", "術師", "狙撃")]
                low = min(bench, key=self.price)
                high = max(preferred or bench, key=self.price)
                if high != low:
                    self._swapped_cards = (low, high)
                    self.prices[high] = self.roster_costs[low]
                    self.prices[low] = self.roster_costs[high] - (4 if low == TEXAS else 0)
                    self.record("silver_swap", low=low, high=high,
                                low_cost=self.prices[low], high_cost=self.prices[high])
            self.swapped = True  # suppress the other rosters' swap rules
            self._silver_stock()
        super().cast(u)

    def create(self, n, pos, facing, base, price=0, token=False):
        u = super().create(n, pos, facing, base, price, token)
        if n in self._swapped_cards and not self.used[n]:
            # Panels 54, 86 and 90 show Texas 16 then 22, Mantra 30.
            # The swap has been spent and redeployments use original bases.
            self.prices[n] = self.roster_costs[n]
        return u
