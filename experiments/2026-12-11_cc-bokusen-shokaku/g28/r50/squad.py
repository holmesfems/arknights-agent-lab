"""Run 50 roster extension. Offline only. Observations never enter the transition logic."""
from pathlib import Path
from math import dist
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE.parent),str(ROOT)]
def inputs():
    return json.loads((ROOT/'g25_run50/plan.json').read_text(encoding='utf8'))

from shoal import Battle
from battle import (DATA, TILES, BANNED, RULES, TRAG, CLOSURE, INES, MANTRA, SUZU,
                    ASH, DIRECTIONS, require, position, near, damage)
from battle_ops import DEFAULTS

SAI, HOS, EXU, KAL, ASC = "サイラッハ", "斬業ホシグマ", "新約エクシア", "ケルシー・エスペランタ", "アスカロン"
EY, BAG = "エイヤフィヤトラ", "バグパイプ"
COST = {SAI:10, HOS:25, EXU:24, KAL:18, ASC:40, EY:38, BAG:11, MANTRA:40,
        INES:9, ASH:12, TRAG:15, SUZU:15, CLOSURE:13}


def custom(n, job, hp, atk, armor, res, block, interval, grid, initial, need,
           duration, active, *, ranged=False, kind="physical", **fields):
    return dict(DEFAULTS, job=job, hp=hp, atk=atk, defense=armor, res=res,
                block=block, interval=interval, grid=grid, initial=initial, need=need,
                recovery="natural", duration=duration, cd=70, type=kind, slot=1 if n==SAI else 3,
                tile="RANGED" if ranged else "MELEE", air=ranged, skill=active,
                cost=COST[n], **fields)


EXTRA = {
    SAI: custom(SAI,"先鋒",2035,679,407,0,1,1.3,"◎■",15,26,8,
                dict(type="none",block=0,dp_total=18)),
    HOS: custom(HOS,"重装",3876,802,616,15,3,1.6,"◎■",37,45,32,
                dict(type="arts",grid="・■■■・\n■■■■■\n■■◎■■\n■■■■■\n・■■■・",
                     atk=802*3.3,hits=2,targets=3)),
    EXU: custom(EXU,"特殊",2560,843,150,10,1,1.3,"■■■■\n◎■■■\n■■■■",30,35,-1,
                dict(atk=843*1.3*1.6,hits=5),ranged=True),
    KAL: custom(KAL,"医療",2650,510,382.5,0,2,2.85,"・■■・\n■■■■\n■◎■■\n■■■■\n・■■・",
                35,50,35,dict(atk=1275,interval=1.3,targets=2),ranged=True,kind="heal"),
    ASC: custom(ASC,"特殊",2093,1007,373,30,0,3.5/1.14,"■■■・\n■◎■■\n■■■・",15,20,35,
                dict(atk=1007*2.3),
                targets=99,taunt=-1),
    EY: custom(EY,"術師",1923,800,122,20,1,1.6,"■■■・\n◎■■■\n■■■・",55,80,15,
               dict(atk=1840,interval=.5,targets=6,grid="・・・■・・・\n・・■■■・・\n・■■■■■・\n■■■◎■■■\n・■■■■■・\n・・■■■・・\n・・・■・・・"),
               ranged=True,kind="arts"),
}


EXTRA[ASC]["slot"]=2


class Run50(Battle):
    """Roster extension of the common Goal 2.8 engine, adapted from g25_run50/engine.py."""
    # Allow a replay to supply a private roster without replacing inputs()
    # or changing the prices / skills of other replays in this process.
    roster_costs = COST
    roster_extra = EXTRA
    roster_skills = None

    def __init__(self,plan,diagnostic=False):
        require(plan["contract"]=="five" and plan["loadout"].keys() <= self.roster_costs.keys(), "Run 50 roster")
        roster=plan["loadout"]
        skills=self.roster_skills if self.roster_skills is not None else inputs()["loadout"]
        require(all(skills[n]==s for n,s in roster.items()),"wrong skill")
        require(all(a.get("name") in roster for a in plan["events"] if "name" in a), "missing operator")
        require(not plan.keys()-{"events","seed","phase","stage","model","contract","loadout","modules"}, "plan fields")
        super().__init__(dict(plan,operators={k:v.copy() for k,v in self.roster_extra.items()}), diagnostic)
        self.dp = self.min_dp = 10
        self.rebate = 0
        self.delivery = None
        self.relocate = {}
        self.buff = {n:(.08 if CLOSURE in roster else 0)+(.24 if n==MANTRA and EY in roster else 0)
                     for n in (CLOSURE,MANTRA,ASC,KAL)}
        self.stock_sp = set()
        self.actions=[]
        for n in (SAI,SUZU,HOS):
            for profile in self.spec.get(n,()):
                profile["cd"]=66
                if n==HOS:
                    profile["defense"]=646

    def refresh(self,u,p):
        if u["name"]==HOS:
            p=p.copy()
        super().refresh(u,p)
        u["atk"] = RULES["ally_atk_factor"]*(p["atk"]+u["base"]["atk"]*self.buff.get(u["name"],0))

    def price(self,n):
        if n in self.relocate:
            return 0
        if n==INES and self.beacon is None and not self.used[n]:
            return 0
        base = self.prices.get(n,self.roster_costs[n])
        return max(0,base*(2+min(self.used[n],2))//2-self.rebate)

    def create(self,n,pos,facing,base,price=0,token=False):
        u=super().create(n,pos,facing,base,price,token)
        if token:
            return u
        if n in self.stock_sp:
            self.stock_sp.remove(n)
            u["sp"]=min(base["need"],u["sp"]+4)
            u["fast_cd"]=True
        kal=self.units.get(KAL)
        if kal and n!=KAL and pos in kal["area"]:
            u.update(shield=True,regen_until=self.t+30)
        return u

    def remove(self,n,why):
        u=self.units[n]
        if n==SAI:
            self.rebate=0
        if n==EXU:
            self.delivery=None
        if n==HOS and u.get("last_stand") and why=="expire":
            self.dp+=u["cost"]//2
        super().remove(n,why)
        if u.get("fast_cd") or n==ASH:
            self.ready[n]=round(self.t+.8*(self.ready[n]-self.t),2)

    def action(self,a):
        def state():
            return dict(dp=self.dp,slots=self.slots(),sp={n:round(u["sp"],3) for n,u in self.units.items() if not u["token"]})
        before=state()
        self.dispatch(a)
        self.actions.append(dict(action=a,before=before,after=state()))

    def dispatch(self,a):
        n,op=a.get("name"),a["op"]
        if op=="skill" and a.get("stop"):
            require(a["stop"] is True and set(a)=={"op","t","stop","name","slot"},"invalid stop")
            require(n==HOS and n in self.units and self.units[n]["active"]
                    and not self.units[n].get("last_stand") and a["slot"]==3,"S3 not active")
            u=self.units[n]
            u.update(p=dict(u["p"],hits=4),last_stand=True,end=self.t+11,expire=self.t+11)
            self.record("last_stand",name=n)
            return
        if op=="device" and a["value"] in ("Delivery","Anchor"):
            self.special(a)
        elif op=="deploy" and n in self.relocate:
            p=position(a["pos"])
            kal=self.units.get(KAL)
            require(kal and kal["active"] and p in kal["area"] and p not in BANNED
                    and p not in self.reserved() and self.slots()>0 and a.get("cost",0)==0
                    and a["facing"] in DIRECTIONS and
                    ("RANGED" if p in self.stage.walls else TILES[p]["buildableType"])==self.spec[n][0]["tile"],
                    "invalid anchor redeployment")
            self.dp=self.pay(0,a)
            old=self.relocate.pop(n)
            self.create(n,p,a["facing"],self.spec[n][0],old["cost"])
            self.stats[n]["deployments"]+=1
        else:
            super().action(a)
            if op=="deploy" and n in self.units:
                self.rebate=2 if n==SAI else 0
                if n==ASH:
                    # "Eye" partitions the bench, approximated by initial card order.
                    self.stock_sp.update(k for k in self.load if k not in self.units and
                                         self.price(k)<=self.units[n]["cost"]*1.5)
        self.min_slots=min(self.min_slots,self.slots())
        self.min_dp=min(self.min_dp,self.dp)

    def special(self,a):
        require(not a.keys()-{"op","t","value","pos","facing","cost"},"device fields")
        pos=position(a["pos"])
        require(pos not in BANNED and pos not in self.reserved() and a["facing"] in DIRECTIONS,
                "device tile or facing")
        if a["value"]=="Delivery":
            require(EXU in self.units and not self.delivery and TILES[pos]["buildableType"]=="MELEE",
                    "delivery unavailable")
            self.dp=self.pay(0,a)
            self.delivery=(pos,a["facing"])
        else:
            kal=self.units.get(KAL)
            require(kal and kal["active"] and kal.get("anchor") and TILES[pos]["buildableType"]=="RANGED",
                    "anchor unavailable")
            self.dp=self.pay(3,a)
            options=[u for u in self.units.values() if not u["token"] and u is not kal and u["pos"] in kal["area"]]
            for u in sorted(options,key=lambda v:v["order"],reverse=True)[:2]:
                self.relocate[u["name"]]=self.units.pop(u["name"])
                if ASH in self.units:
                    self.stock_sp.add(u["name"])
                self.record("transport",name=u["name"])
            kal.update(pos=pos,facing=a["facing"],anchor=False)
            self.refresh(kal,kal["p"])
        self.record("device",value=a["value"],pos=pos,dp=self.dp)

    def cast(self,u):
        n=u["name"]
        if n==ASH and not self.swapped:
            bench=[k for k in self.load if not self.used[k]]
            lo=min(bench,key=self.price)
            hi=max(bench,key=lambda k:(self.price(k),self.spec[k][0]["job"]=="術師"))
            self.prices[hi],self.prices[lo]=self.price(lo),self.price(hi)
            self.swapped=True
        super().cast(u)
        if n==KAL:
            u["anchor"]=True
        if n==HOS:
            u["max_hp"]*=2
            u["hp"]*=2
        if n==EXU:
            u["ammo"]=50
            if self.delivery:
                pos,facing=self.delivery
                self.delivery=None
                for e in self.visible():
                    if dist(pos,e["pos"])<=1.5:
                        self.hit(n,e,u["atk"]*2.5/1.6,"physical")
                eligible=[k for k in self.load if k not in self.units and
                          self.spec[k][0]["tile"]=="MELEE" and self.ready[k]>self.t]
                if eligible and self.slots()>0 and pos not in self.reserved():
                    k=max(eligible,key=self.ready.get)
                    op=self.create(k,pos,facing,self.spec[k][0],self.price(k))
                    self.used[k]+=1
                    op["sp"]=min(op["base"]["need"],op["sp"]+6)
                    if op["base"]["job"]=="重装":
                        op["stun"]=self.t+10

    def hit(self,n,e,atk,kind,ignore=0):
        if e["id"] not in self.enemies or e["hidden"]:
            return
        super().hit(n,e,atk,kind,ignore)
        if n==ASC and kind=="physical":
            self.toxin(e)
        asc=self.units.get(ASC)
        if e["hp"]<=0 and asc and asc["active"] and not e["air"] and self.affected(e,asc):
            for other in self.visible():
                if dist(other["pos"],e["pos"])<=1.3:
                    self.toxin(other)
        if n==HOS and kind=="arts" and n in self.units:
            super().hit(n,e,atk*.1,kind)

    def toxin(self,e):
        e["stacks_asc"]=min(3,e.get("stacks_asc",0)+1)
        e["toxin_end"]=self.t+30
        e.setdefault("toxin_tick",self.t+1)

    def wound(self,i,u,atk,kind):
        n=u["name"]
        if u.pop("shield",False):
            self.record("shield",name=n)
            return
        e=self.enemies.get(i)
        if kind in ("physical","arts") and n==ASC and self.rng.random()<.5:
            self.record("miss",id=i,target=n)
            return
        hos=self.units.get(HOS)
        if hos:
            value=damage(atk,kind,u["p"]["defense"],u["p"].get("res",0))
            if hos.get("last_stand") and (n==HOS or (not u["token"] and u["pos"] in hos["area"]
                                                      and value>=u["hp"])):
                hos["hp"]=max(1-2*hos["max_hp"],hos["hp"]-value)
                hos["last_damage"]=self.t
                self.record("guard",name=n,source=i,amount=round(value,2),hp=hos["hp"])
                return
            if n==HOS:
                u["last_damage"]=self.t
                u["hp"]-=value
                self.record("hit",target=n,source=i,kind=kind,amount=value)
                if u["hp"] <= -2*u["max_hp"]:
                    self.remove(n,"death")
                elif e and u["active"]:
                    super().hit(n,e,u["atk"]*.1,"arts")
                return
        super().wound(i,u,atk,kind)

    def hostile(self,e):
        flag=self.units.get(SAI)
        saved=e["speed"]
        if flag and near(flag["pos"],e["pos"]):
            e["speed"]-=15
        super().hostile(e)
        e["speed"]=saved

    def attack(self,u):
        n=u["name"]
        flag=self.units.get(SAI)
        before=self.stats[n]["attacks"]
        super().attack(u)
        if self.stats[n]["attacks"]==before:
            return
        if flag and n!=SAI and near(flag["pos"],u["pos"]):
            u["next"]=self.t+(u["next"]-self.t)*100/115
        if n==EXU and u["active"]:
            u["ammo"]-=5
            for _ in range(5):
                u["hp"]=min(u["max_hp"],u["hp"]+.06*u["max_hp"])
                if self.rng.random()<.35:
                    enemies=self.targets(u)
                    if enemies:
                        target=self.rng.choice(enemies)
                        for e in enemies:
                            if dist(e["pos"],target["pos"])<=1:
                                self.hit(n,e,u["atk"]*1.85/1.6,"physical")
            if u["ammo"]<=0:
                u["end"]=self.t

    def advance(self,dt):
        asc=self.units.get(ASC)
        if asc:
            for e in self.visible():
                slows=e.setdefault("percent_slows",{})
                if not e["air"] and self.affected(e,asc):
                    slows["ambush"]=(.8*(.4 if asc["active"] else 1),self.t)
                if e.get("toxin_end",0)>self.t:
                    count=e["stacks_asc"]
                    slows["toxin"]=(1-.18*count,self.t)
                    if self.t>=e["toxin_tick"]:
                        self.hit(ASC,e,.11*asc["atk"]*count,"arts")
                        e["toxin_tick"]+=1
                else:
                    e.pop("stacks_asc",None)
                    e.pop("toxin_tick",None)
        for n,u in list(self.units.items()):
            if u.get("regen_until",0)>self.t:
                u["hp"]=min(u["max_hp"],u["hp"]+dt*(100 if n in self.buff else 50))
            if n==HOS:
                if self.t-u.get("last_damage",self.t)>=5 and u["hp"]<=0:
                    u["hp"]+=dt*.05*u["max_hp"]
                rage=min(1,2*(1-u["hp"]/u["max_hp"]))
                u["atk"]=(u["p"]["atk"]+802*(.35*rage+(.15 if rage>=1 else 0)))*.5
                u["p"]["res"]=15+50*rage
            elif n==EXU:
                u["hp"]-=dt*.03*u["max_hp"]
                if u["hp"]<=0:
                    self.remove(n,"death")
        super().advance(dt)

class CoinContact(Run50):
    """Old Contact motion hypothesis for coin carriers only, all gates/times."""
    def spawn(self,i,key,route,*,wave=False):
        super().spawn(i,key,route,wave=wave)
        e=self.enemies[i]
        if e["coins"]:
            e["_wait"]=e["interval"]

    def hostile(self,e):
        before=e["coins"]
        super().hostile(e)
        if e["coins"]<before:
            e["stop"]=self.t+1.2
