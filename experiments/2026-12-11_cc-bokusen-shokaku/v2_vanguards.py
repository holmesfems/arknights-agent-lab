"""Video 2 vanguards, for the 920 Sweep / Run50 simulation only."""
from math import dist

from lab_routes import cell


CHIL = "チルチャック"
SAIL = "サイラッハ"
FLAG_RANGE = "■・・\n■■・\n◎■■\n■■・\n■・・"


def register_vanguards(s):
    """Populate the caller's roster. Video assumptions follow CHIL7.md.

    AstesiaBot operator_profile, E2M3 P6, Chilchuck Lv80 X3 and Saileach Lv84 Y3.
    Costs and cooldowns before potentials are respectively 10/35s and 12/70s.
    """
    from battle_ops import DEFAULTS

    common = dict(DEFAULTS, job="先鋒", block=1, tile="MELEE", res=0, type="physical")
    s.EXTRA[CHIL] = dict(
        common, hp=2280, atk=560, defense=342, cost=8, cd=31, taunt=-1,
        interval=100/112, speed=112, grid="◎■■", air=True,
        slot=1, auto=True, recovery="attack", initial=10, need=10, duration=3,
        skill=dict(type="none"),
    )
    s.EXTRA[SAIL] = dict(
        common, module="Y", hp=2002, atk=605, defense=473, cost=10, cd=66,
        interval=1.3, grid="◎■", air=False,
        slot=3, recovery="natural", initial=7, need=20, duration=10,
        skill=dict(type="none", block=0, grid=FLAG_RANGE, stealth=True),
    )
    for n in (CHIL, SAIL):
        s.COST[n] = s.EXTRA[n]["cost"]


def pick_cost(rng):
    # https://prts.wiki/w/齐尔查克 and odds7.py. Roll minus only after
    # plus fails: 40% gain, 24% loss, 36% unchanged on each of three steps.
    return 7 + sum(1 if rng.random() < .4 else -1 if rng.random() < .4 else 0
                   for _ in range(3))


def _near(a, b):
    return max(abs(a[0]-b[0]), abs(a[1]-b[1])) <= 1


class VanguardsMixin:
    """Use Run50's one-shot rebate state with Sweep's undiscounted price."""

    # char_4144_chilc Skill_1 OnAttack = 60F at 30 Hz in both directions.
    # In 39790707508-1-192.mp4, frames 1915 and 2247 both show +8 DP
    # while about one third of the yellow 3 s skill bar is still visible.
    # Set to 3.0 for the literal skill-end model in DELEGATE_V2_SIM.md.
    pick_delay = 60/30
    # AstesiaBot FK, 光輝の御旗. Manual command, auto-deploy uses 32F.
    flag_impact_frames = 33

    def price(self, n):
        return max(0, super().price(n) - self.rebate)

    def create(self, n, pos, facing, base, price=0, token=False):
        u = super().create(n, pos, facing, base, price, token)
        # create is reached only after successful payment. A queued deployment,
        # a device or Ines's first shadow must not grant the module refund.
        if not token and self.rebate and base["tile"] == "MELEE":
            self.dp = min(99, self.dp + 2)
            self.record("income", name=SAIL, amount=2, target=n)
        if n == CHIL and u["sp"] >= base["need"]:
            self.cast(u)
        return u

    def flag_target(self, u):
        x, y = u["pos"]
        dx, dy = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}[u["facing"]]

        def eligible(e):
            a, b = cell(e["pos"])
            return (not e["air"] and abs(a-x) + abs(b-y) <= 2
                    and (a-x)*dx + (b-y)*dy >= 0)

        target = min(filter(eligible, self.visible()),
                     key=lambda e: (e["remaining"], e["id"]), default=None)
        return cell(target["pos"]) if target else u["pos"]

    def cast(self, u):
        super().cast(u)
        if u["name"] == CHIL:
            u["pick_at"] = self.t + self.pick_delay
        elif u["name"] == SAIL:
            frame = round(self.t * 30)
            self.income.append((round((frame + 1)/30, 7), SAIL, 10))
            self.income.sort(key=lambda event: event[0])
            u.update(flag=self.flag_target(u), aura_at=(frame+3)/30,
                     impact=(frame+self.flag_impact_frames)/30)
            self.record("flag_throw", pos=u["flag"], due=u["impact"])

    def flag_aura(self, u):
        return (u and u["active"] and self.t + 1e-7 >= u["aura_at"]
                and self.t < u["end"])

    def contact_check(self, e, u, retained):
        if u["name"] == SAIL and u["active"]:
            return False  # even with bonus block from the command center
        return super().contact_check(e, u, retained)

    def advance(self, dt):
        c = self.units.get(CHIL)
        if c and c["active"] and "pick_at" in c and self.t + 1e-7 >= c["pick_at"]:
            del c["pick_at"]
            amount = pick_cost(self.rng)
            self.dp = min(99, self.dp + amount)
            self.record("pick", name=CHIL, amount=amount, dp=self.dp)
        u = self.units.get(SAIL)
        if self.flag_aura(u):
            for e in self.visible():
                if _near(u["flag"], cell(e["pos"])):
                    # Same status as the medic's slow. Do not stack or extend it.
                    e.update(slow=.2, slow_end=max(e["slow_end"], self.t))
        super().advance(dt)

    def engagement(self):
        u = self.units.get(SAIL)
        if u and u["active"] and self.t + 1e-7 >= u.get("impact", float("inf")):
            del u["impact"]
            # Approximate the impact disk by 1.5 tiles. Splash can hit air.
            foes = [e for e in self.visible() if dist(u["flag"], e["pos"]) <= 1.5]
            self.record("flag_impact", pos=u["flag"], targets=[e["id"] for e in foes])
            for e in foes:
                e["stun"] = max(e["stun"], self.t + 3.5)
                self.hit(SAIL, e, 3*u["atk"], "physical")
        super().engagement()

    def hit(self, n, e, atk, kind, ignore=0):
        if n == CHIL and CHIL in self.units and not e["hidden"] and e["id"] in self.enemies:
            c = self.units[CHIL]
            if not c["active"]:
                c["sp"] = min(c["base"]["need"], c["sp"] + 1)
        # The shared engine resets fragile during movement. Apply it at damage
        # time so a cast, expiry, retreat or move is reflected on the same tick.
        u = self.units.get(SAIL)
        if not self.flag_aura(u) or e["hidden"] or not _near(u["flag"], cell(e["pos"])):
            return super().hit(n, e, atk, kind, ignore)
        old = e["fragile"]
        e["fragile"] = max(old, .30)
        # SilverMixin also consumes e["fragile"] for true damage.
        try:
            return super().hit(n, e, atk, kind, ignore)
        finally:
            e["fragile"] = old

    def attack(self, u):
        n, flag = u["name"], self.units.get(SAIL)
        if not flag and n != CHIL:
            return super().attack(u)
        before = self.stats[n]["attacks"]
        if n == CHIL:
            sp = u["sp"]
        super().attack(u)
        if before == self.stats[n]["attacks"]:
            return
        # Run50 assumes a fixed flag and X3 (+15). Replace that adjustment
        # with the moving Y3 flag (+12), additive with Chilchuck's own ASPD.
        pos = flag["flag"] if flag and flag["active"] else flag and flag["pos"]
        bonus = 12 if pos and _near(pos, u["pos"]) else 0
        if n == CHIL:
            # The shared engine credits SP at attack start. Here the SP bar
            # rises at 9.87, 10.67, 11.47...s (frames 2005, 2017, 2029),
            # matching the hits. Early SP would cancel shot 10 during windup.
            u["sp"] = sp
            frames = round(3000/(u["p"]["speed"] + bonus))
            u["next"] = round((round(30*self.t) + frames)/30, 7)
        elif flag:
            inherited = n != SAIL and _near(flag["pos"], u["pos"])
            elapsed = (u["next"] - self.t) * (1.15 if inherited else 1)
            speed = u["p"].get("speed", 100) + u["speed"]
            u["next"] = self.t + elapsed * speed/(speed + bonus)

    def hostile(self, e):
        flag = self.units.get(SAIL)
        if not flag:
            return super().hostile(e)
        pos = flag["flag"] if flag["active"] else flag["pos"]
        speed = e["speed"]
        if _near(flag["pos"], e["pos"]):
            e["speed"] += 15  # cancel Run50's fixed X3 modifier
        if _near(pos, cell(e["pos"])):
            e["speed"] -= 12
        try:
            return super().hostile(e)
        finally:
            e["speed"] = speed
