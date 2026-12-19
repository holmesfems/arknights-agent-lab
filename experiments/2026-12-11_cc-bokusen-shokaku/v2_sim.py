"""Offline 920, second reference, using the live155 30 Hz JP model.

Run in the experiment directory with the 920 work directory on PYTHONPATH.
The engine imports read relative paths. No video, client or recorder is opened.
"""
from types import SimpleNamespace
from lab_routes import cell

# Load in stages to avoid deep imports on Windows multiprocessing workers.
from live155 import sim16, fork34, CLOSURE, INES, T, KAL, TRAG, WANG, MANTRA, BAG, ASC, E, s
from lenient191 import Easy, judge
from v2_silver import SilverMixin, SILVER
from v2_stones import StonesMixin
from v2_vanguards import VanguardsMixin, CHIL, SAIL, register_vanguards


LOADOUT = {
    CLOSURE: 2, SILVER: 3, INES: 3, T: 2, KAL: 2, SAIL: 3, CHIL: 1,
    TRAG: 3, WANG: 2, MANTRA: 3, BAG: 2, ASC: 2, E: 2,
}
# Panel 0 shows deployment costs before discounts / SilverAsh's first swap.
# Texas's module deducts 4 on the first deployment in texas8.JP.price.
_roster = SimpleNamespace(COST={CLOSURE: 14, SILVER: 12, INES: 9, T: 11, KAL: 17,
                                TRAG: 28, WANG: 11, MANTRA: 20, BAG: 11, ASC: 20, E: 17},
                          EXTRA={n: s.EXTRA[n].copy() for n in (KAL, ASC, E)})
register_vanguards(_roster)
LIVE_COSTS = {CLOSURE: 13, CHIL: 9, KAL: 18, TRAG: 30}  # LIVE_V2, v2seg1y2


def plan(events=()):
    """Build a sim16 input from engine events. See v2_run.convert_ops for the transcript."""
    return dict(contract="five", loadout=LOADOUT.copy(), modules={T: "Y", SAIL: "Y"},
                model={"contract_cage": True, "trago_potential": 6}, events=list(events))


class Video2(VanguardsMixin, SilverMixin, StonesMixin, Easy):
    # g28/motion/SOLDIER_START.md. With immediate movement the first
    # summoned soldier already occupies (9,4) when panel 18 places a stone.
    soldier_start = ("enemy_10164_tjgxb", 30 / 30)
    # bag22 temporarily checks S2 against the only profile (S3) before restoring S2.
    roster_skills = {**LOADOUT, BAG: 3}
    roster_costs = _roster.COST
    roster_extra = _roster.EXTRA

    def __init__(self, p):
        if p["loadout"] != LOADOUT:
            raise ValueError("reference 2 requires the 13 specified operators and skills")
        model = p.get("model", {}).copy()
        self.texas_burst = model.pop("texas_burst", True)
        self.medic_windup = model.pop("medic_windup_frames", 0)
        live_costs = model.pop("live_costs", False)
        dp_bind = model.pop("dp_bind", False)
        own = model.pop("own340", False)
        mantra_x3 = model.pop("mantra_x3", True)
        if own:
            live_costs = True
        if live_costs:
            self.roster_costs = {**self.roster_costs, **LIVE_COSTS}
        if own:
            self.roster_costs = {**self.roster_costs, CLOSURE: 15, MANTRA: 19}
        # Keep the optional video timing separate from G28's validated keys.
        self.bag_start = model.pop("bag_start", 0)
        self.ground_first = model.pop("ground_first", True)
        self.gate_first = model.pop("gate_first", True)
        self.cage_route = model.pop("cage_route", 0)
        self.cage_over_auto = model.pop("cage_over_auto", False)
        super().__init__(dict(p, model=model))
        if not self.texas_burst:
            self.plan["model"]["texas_burst"] = False
        if self.medic_windup:
            self.plan["model"]["medic_windup_frames"] = self.medic_windup
        if dp_bind:
            self.plan["model"]["dp_bind"] = True
        if live_costs:
            self.plan["model"]["live_costs"] = True
            for name, cost in LIVE_COSTS.items():
                for stats in self.spec[name]:
                    stats["cost"] = cost
        self.plan["model"]["ground_first"] = self.ground_first
        self.plan["model"]["cage_over_auto"] = self.cage_over_auto
        self.plan["model"].update(gate_first=self.gate_first, cage_route=self.cage_route)
        if self.bag_start:
            self.plan["model"]["bag_start"] = self.bag_start
        self.plan["loadout"] = self.load.copy()
        self.dp = self.min_dp = 12   # Texas in squad (panel 0)
        self.prices = {**self.roster_costs, WANG: self.prices.get(WANG, 11)}
        # Match already supplies 873 ATK, 64 s CD and the enhanced talent.
        # 471 displayed ATK and a 20 DP base price are consistent with P5.
        for stats in self.spec[MANTRA]:
            stats.update(potential=5)
        for i, stats in enumerate(self.spec[T]):
            stats.update(hp=2050, defense=358, atk=628 * (1.7 if i else 1), cd=60)
        # 308 ATK in panel 0, before the 80% S2 bonus. Run50 adds 8% for Rhodes.
        for i, stats in enumerate(self.spec[CLOSURE]):
            stats.update(atk=570 * (1.8 if i else 1))

        if own:
            self.plan["model"].update(own340=True, mantra_x3=mantra_x3)
            for stats in self.spec[CLOSURE]:
                stats.update(cost=15, floor=-5, potential=1)
            for stats in self.spec[MANTRA]:
                stats.update(cost=19, potential=6, cd=64)
                if not mantra_x3:
                    stats.update(module=None, hp=1608, atk=stats["atk"] * 786 / 873,
                                 paralyze=1.45, retain=.13, burst_scale=1.)

    def remove(self, n, why):
        # kal8.Medic queues at attack start. Only launched shots survive retreat.
        if n == KAL and self.medic_windup:
            for shot in self.medicine[:]:
                launch = shot[0] - self.projectile + self.medic_windup / 30
                if launch > self.t + 1e-7:
                    self.medicine.remove(shot)
                    self.record("medic_cancel", launch=launch, reason=why)
        super().remove(n, why)

    def victory(self):
        # An extra can leak even on the last scheduled kill frame.
        return self.life > 0 and not self.leaks and self.kills == 57

    def cast(self, u):
        # S2 is instantaneous. refresh() already applies the 1.7 multiplier.
        super().cast(u)
        if u["name"] != T or not self.texas_burst:
            return
        x, y = u["pos"]
        for e in list(self.visible()):
            a, b = cell(e["pos"])
            if abs(a-x) + abs(b-y) > 2:
                continue
            if e["name"] != "抜山":
                e["stun"] = max(e["stun"], self.t + 3)
                e.pop("swing", None)
            for _ in range(2):
                if e["id"] in self.enemies:
                    # Y3 adds 15% skill damage on top of the S2 attack scale.
                    scale = 1.15 if self.spec[T][1].get("module") == "Y" else 1.
                    self.hit(T, e, u["atk"] * scale, "arts")

    def price(self, n):
        if n == MANTRA and self.plan["model"].get("own340") and self.used[n] and n not in self.relocate:
            # JP109 fixes the old base at 20. The first exchange is already spent.
            return self.roster_costs[n] * (2 + min(self.used[n], 2)) // 2 - self.rebate
        if n == INES and not self.used[n] and self.beacon is None:
            return 0
        return super().price(n)

    def attack(self, u):
        if u["name"] == BAG and self.t + 1e-7 < u["deployed"] + self.bag_start:
            return
        # bag22 consumes S2 charges in attack(), bypassing Battle.cast().
        # Trigger only on a real charged attack, never on a targetless tick.
        if u["name"] != BAG or u["sp"] + 1e-6 < 4:
            return super().attack(u)
        before = self.stats[BAG]["attacks"]
        super().attack(u)
        if self.stats[BAG]["attacks"] > before:
            self.mantra_trigger(u)

    def dispatch(self, a):
        # Optional player actions for the second wave. Record the actual inputs.
        if self.cage_route and a.get("pos") and self.cage_name(tuple(a["pos"])) in self.units:
            if a.get("value") == "Stone" and a["pos"] == [7, 1] and a["t"] == 118.1:
                self.record("route_change", action="Stone", pos=(7, 2))
                a = dict(a, pos=[7, 2])
            elif (self.cage_route >= 2 and a["op"] == "deploy" and a.get("name") == E
                  and a["pos"] == [5, 0] and a["t"] == 142.6):
                self.action(dict(op="device", value="ReleaseCage", t=self.t, pos=a["pos"]))
                self.record("route_change", action="ReleaseCage", pos=(5, 0))
        # Only Esperanta S2 has a manual stop in this squad. Projectiles
        # already fired must still land, and remaining ammo is discarded.
        if a.get("stop"):
            u = self.units.get(KAL)
            if a.get("name") != KAL or a["op"] != "skill" or a["slot"] != 2:
                raise ValueError("unsupported manual stop")
            if not u or not u["active"]:
                raise ValueError("Esperanta S2 is not active")
            u.update(ammo=0, end=self.t, active=False)
            self.refresh(u, u["base"])
            self.record("stop", name=KAL)
            return
        super().dispatch(a)


def simulate(p, seed=108524, end=480):
    if p.get("model", {}).get("dp_bind") and end > 163.6:
        b = sim16(p, seed, 163.6, Video2)
        if b.errors or b.leaks or b.victory():
            return b
        if b.dp <= 16:
            p = dict(p, events=[dict(a, t=164.5) if a["t"] == 163.7 and a.get("name") == E
                                and a["op"] == "skill" else a for a in p["events"]])
            b.record("route_change", action="EthanS2", dp=b.dp, due=164.5)
        return fork34(b, p, end)
    return sim16(p, seed, end, Video2)
