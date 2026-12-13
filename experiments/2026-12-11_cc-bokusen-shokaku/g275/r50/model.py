"""Offline Run 50 model. Start in a fresh interpreter to isolate the historic engine."""
from pathlib import Path
import random
import sys
from math import dist, ceil

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
from g25_run50.contact import Contact, inputs, DATA
from engine import ASH, BAG, CLOSURE, COST, EY, HOS, INES, MANTRA, SAI, TRAG, damage, require
import battle
from battle import RULES
from battle_stage import COURIER, KEY, TILES, adjacent

if Path(battle.__file__).resolve() != ROOT / "battle.py":
    raise ImportError("Run 50 must start separately from g275/battle.py")


class Ledger(Contact):
    """Observe accepted operations without adding event times or altering state."""
    def __init__(self, p):
        self.actions = []
        self.stamps = []
        super().__init__(p)
        stamp = self.stage._stamp
        def observe(t, es, allies, effects):
            self.stamps.append(dict(t=t, allies=[(u["name"], u["pos"], u.get("suppresses", True)) for u in allies],
                cages={u["name"]: sorted(u["caught"] & self.enemies.keys()) for u in allies if "caught" in u}))
            stamp(t, es, allies, effects)
        self.stage._stamp = observe

    def action(self, a):
        def resources():
            return dict(dp=self.dp, slots=self.slots(),
                sp={k:round(u["sp"],3) for k,u in self.units.items() if not u["token"]})
        before = resources()
        super().action(a)
        self.actions.append(dict(action=a, before=before, after=resources()))


class Human(Ledger):
    """B. Transfer the human rulings. Cage suppression is a scenario switch."""
    pull = True
    cage_ally = False
    rerank = False
    surface = True
    cage_contract = True
    protect = True
    snapshot = False
    refresh_empty = True
    falls = False

    def __init__(self, p):
        roster = p["loadout"]
        require(roster and not roster.keys() - COST.keys(), "unsupported roster")
        require(all(a.get("name") in roster for a in p["events"] if "name" in a), "missing operator")
        # Contact builds all 13 cards before first deployment. Restore only
        # enrolled cards before any transitions, including initial SP checks.
        complete = inputs()["loadout"]
        require(all(complete[n] == s for n,s in roster.items()), "wrong skill")
        super().__init__(dict(p, loadout=complete))
        self.load = roster.copy()
        self.plan["loadout"] = self.load
        self.spec = {k:self.spec[k] for k in roster}
        self.buff = {n: (.08 if CLOSURE in roster else 0) +
                     (.24 if n == MANTRA and EY in roster else 0) for n in self.buff}
        self.pull_rng = random.Random(p.get("pull_seed", p.get("seed",0) ^ 0x275))
        if self.cage_contract:
            self.cfg["cage_hp"] = ceil(self.cfg["cage_hp"] * RULES["ally_hp_factor"])
        if self.surface:
            self.stage.cfg["swim_rule"] = "surface"
        summon = self.stage._summon
        def activate(pos, name, t, effects):
            count = len(effects)
            summon(pos,name,t,effects)
            if name == COURIER:
                reached = len(effects) > count
                self.stage._log(t,"fortune",pos=pos,route_available=reached)
                holes = [q for q in adjacent(pos) if TILES.get(q,{}).get("tileKey")=="tile_hole"]
                if self.falls and not reached and holes:
                    # Isolated glyph bordering a pit. A fall has no exit reward.
                    route = dict(start=pos,end=min(holes),mode="WALK",steps=[],pit=True)
                    effects.append(dict(op="spawn",enemy=KEY[name],route=route))
        self.stage._summon = activate
        start, exit_route = self.stage.start, self.stage.exit
        def start_route(e):
            start(e)
            if isinstance(e["route"],dict) and e["route"].get("pit"):
                e["_path"] = [("MOVE",e["route"]["end"],0)]
                e["remaining"] = dist(e["pos"],e["route"]["end"])
        def leave(e):
            if isinstance(e["route"],dict) and e["route"].get("pit"):
                self.record("fall",id=e["id"],pos=e["pos"])
                return []
            return exit_route(e)
        self.stage.start, self.stage.exit = start_route, leave
        if self.snapshot:
            apply = self.stage._print
            def resolve(t, es, allies, effects):
                # Use only the friendly occupancy snapshot. The timing of
                # suppression by heavy enemies is an independent uncertainty.
                if self.stamps:
                    allies = [dict(pos=pos, suppresses=flag) for _,pos,flag in self.stamps[-1]["allies"]]
                apply(t,es,allies,effects)
            self.stage._print = resolve

    def hit(self, n, e, atk, kind, ignore=0):
        if not e["hidden"]:
            super().hit(n, e, atk, kind, ignore)

    def cage(self, pos, u):
        name = self.cage_name(pos)
        previous = self.units.get(name)
        before = {i:e["pos"] for i,e in self.enemies.items()}
        super().cage(pos,u)
        c = self.units.get(name)
        if not c or c is previous:
            return
        c["suppresses"] = self.cage_ally
        if previous and not self.refresh_empty and not c["caught"] - previous["caught"]:
            c["hp"] = previous["hp"]
        c["p"]["block"] = sum(self.enemies[i]["need"] for i in c["caught"])
        for i in sorted(c["caught"]):
            source = before[i]
            e = self.enemies[i]
            if self.pull:
                d = dist(source,pos)
                scale = self.pull_rng.uniform(0,.2)/d if d > .2+1e-10 else 1
                e["pos"] = tuple(x+(y-x)*scale for x,y in zip(pos,source))
            # The original cage changed coordinates but left target priority
            # at the old path length. Only the first edge changes on a pull.
            if self.rerank and e["_path"] and e["_path"][-1][0]=="MOVE":
                edge = e["_path"][-1][1]
                delta = dist(e["pos"],edge)-dist(source,edge)
                e["remaining"] = max(0,e["remaining"]+delta)
            self.record("capture", id=i, origin=source, pos=e["pos"], name=name, remaining=e["remaining"])

    def wound(self, i, u, atk, kind):
        hos = self.units.get(HOS)
        if (self.protect and hos and hos.get("last_stand") and self.t < hos["expire"]
                and not u["token"] and not u.get("shield") and u["pos"] in hos["area"]):
            amount = damage(atk,kind,u["p"]["defense"],u["p"].get("res",0))
            if u is hos or amount >= u["hp"]:
                # Negative HP capacity remains approximate in Contact. Keep
                # the protected ally at its previous HP on full redirection.
                floor = 1-2*hos["max_hp"]
                hos["hp"] = max(floor,hos["hp"]-amount)
                hos["last_damage"] = self.t
                self.record("guard",name=u["name"],source=i,amount=round(amount,2),hp=hos["hp"])
                return
        super().wound(i,u,atk,kind)


class Revised(Human):
    """C. First-edge correction, plus occupancy hypothesis at stamp onset."""
    falls = True
    rerank = True
    snapshot = True
    cage_ally = True


MODELS = dict(A=Ledger,B=Human,C=Revised)

