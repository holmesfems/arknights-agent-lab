"""Run 50 roster extension. Offline only. Observations never enter the transition logic."""
from pathlib import Path
from math import dist, ceil
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from battle import (Battle, DATA, TILES, BANNED, RULES, TRAG, CLOSURE, INES, MANTRA, SUZU,
                    ASH, CENTER, DIRECTIONS, require, position, cells, near, damage)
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
    first_interval=1.0
    red_gate=True
    soldier_block=True
    wait_for_extra_fish=False

    def __init__(self, plan, diagnostic=False):
        require(plan["contract"]=="five" and set(plan["loadout"])==set(COST), "Run 50 squad")
        super().__init__(dict(plan,operators={k:v.copy() for k,v in EXTRA.items()}), diagnostic)
        self.dp = self.min_dp = 10
        self.rebate = 0
        self.beacon = None
        self.beacon_time=None
        self.check_soldiers=False
        self.delivery = None
        self.relocate = {}
        self.buff = {CLOSURE:.08, MANTRA:.08+.24, ASC:.08, KAL:.08}
        self.stock_sp = set()
        self.finish=None
        self.spec[INES][1]["dp_hit"] = 0
        for n in (SAI,SUZU):
            for profile in self.spec[n]:
                profile["cd"]=66

    def spawn(self,i,key,route,*,wave=False):
        super().spawn(i,key,route,wave=wave)
        e=self.enemies[i]
        # Alternative to immediate attacks. This affects all new enemies.
        e["next"]=self.t+self.first_interval*e["interval"]
        m=self.units.get(MANTRA)
        if m and self.red_gate:
            e.pop("para_due",None)
            candidates=[p for p,v in TILES.items() if v["tileKey"]=="tile_start"]
            gate=min(candidates,key=lambda p:sum(abs(a-b) for a,b in zip(p,m["pos"])))
            e["para"]=int(e["pos"]==gate)

    def refresh(self,u,p):
        if u["name"]==HOS:
            p=p.copy()
        super().refresh(u,p)
        u["atk"] = .5*(p["atk"]+u["base"]["atk"]*self.buff.get(u["name"],0))

    def slots(self):
        return super().slots()-int(self.beacon_time==self.t)

    def price(self,n):
        if n in self.relocate:
            return 0
        if n==INES and self.beacon is None and not self.used[n]:
            return 0
        base = self.prices.get(n,COST[n])
        return max(0,base*(2+min(self.used[n],2))//2-self.rebate)

    def create(self,n,pos,facing,base,price=0,token=False):
        u=super().create(n,pos,facing,base,price,token)
        if token:
            return u
        if n in self.stock_sp:
            self.stock_sp.remove(n)
            u["sp"]=min(base["need"],u["sp"]+4)
            u["fast_cd"]=True
        u["placed"]=self.t
        kal=self.units.get(KAL)
        if kal and n!=KAL and pos in kal["area"]:
            u.update(shield=True,regen_until=self.t+30)
        return u

    def remove(self,n,why):
        u=self.units[n]
        if n==SAI:
            self.rebate=0
        if n==INES:
            self.beacon=u["pos"]
        if n==EXU:
            self.delivery=None
        if n==HOS and u.get("last_stand") and why=="expire":
            self.dp+=u["cost"]//2
        super().remove(n,why)
        if u.get("fast_cd") or n==ASH:
            self.ready[n]=self.t+.8*(self.ready[n]-self.t)

    def recall(self,u):
        a,b=self.beacon,u["pos"]
        self.shadow=set()
        self.cast(u)
        if not a:
            return
        dx,dy=b[0]-a[0],b[1]-a[1]
        def distance(p):
            t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/max(1,dx*dx+dy*dy)))
            return dist(p,(a[0]+dx*t,a[1]+dy*t))
        old_dp=self.dp
        for e in sorted((x for x in self.visible() if distance(x["pos"])<=1.4+self.cfg["reach"]),
                        key=lambda x:dist(x["pos"],a))[:6]:
            self.hit(INES,e,u["atk"]*2,"physical")
            u["stolen"].add(e["id"])
            e.update(weaken=u["p"]["steal"],bind=self.t+u["p"]["bind"])
        if self.dp>old_dp:
            self.income.append((self.t+self.cfg["income_delay"],INES,self.dp-old_dp))
            self.dp=old_dp

    def action(self,a):
        require(self.finish is None,"operation after clear")
        n,op=a.get("name"),a["op"]
        if op=="deploy" and n==INES and self.price(n)==0:
            p=position(a["pos"])
            require(p not in self.reserved() and p not in BANNED and
                    TILES[p]["buildableType"]=="MELEE" and a["facing"] in DIRECTIONS
                    and a.get("cost",0)==0 and self.slots()>0,"illegal beacon")
            self.beacon=p
            self.beacon_time=self.t
            self.min_slots=min(self.min_slots,self.slots())
            self.shadow=cells(self.spec[n][0]["grid"],p,a["facing"])
            self.record("beacon",pos=p)
            return
        if op=="skill" and a.get("stop"):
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
            if op=="deploy":
                self.rebate=2 if n==SAI else 0
                if n==INES:
                    self.recall(self.units[n])
                if n==ASH:
                    # "Eye" partitions the bench, approximated by initial card order.
                    self.stock_sp.update(k for k in self.load if k not in self.units and
                                         self.price(k)<=self.units[n]["cost"]*1.5)
        self.min_slots=min(self.min_slots,self.slots())
        self.min_dp=min(self.min_dp,self.dp)

    def special(self,a):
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
        if e["id"] not in self.enemies:
            return
        super().hit(n,e,atk,kind,ignore)
        if n==INES and self.units.get(n,{}).get("active"):
            self.dp=min(99,self.dp+1)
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
                self.record("guard",name=n)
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

    def engage_soldiers(self):
        free={n:u["p"]["block"] for n,u in self.units.items()
              if not u["token"] and not self.t<u["stun"]
              and TILES[u["pos"]]["heightType"]=="LOWLAND"
              and u["pos"] not in self.stage.walls}
        enemies=self.visible()
        for e in enemies:
            if e["block"] in free:
                free[e["block"]]-=e["need"]
        for e in enemies:
            if e["name"]!="操戈" or e["block"]:
                continue
            for n,capacity in free.items():
                if capacity>=e["need"] and dist(e["pos"],self.units[n]["pos"])<=self.cfg["block_radius"]:
                    free[n]-=e["need"]
                    e["block"]=n
                    if e.get("last_soldier_block")!=n:
                        self.record("block",id=e["id"],name=n)
                        e["last_soldier_block"]=n
                    break

    def attack(self,u):
        if self.check_soldiers:
            self.engage_soldiers()
            self.check_soldiers=False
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

    def goal(self):
        # Wave IDs alone increment the 57-counter. Camp summons do cost life
        # if leaked before victory. Additional fish follow a courier exit.
        return (self.life>0 and self.kills==len(DATA["spawns"]) and
                all(i>=len(DATA["spawns"]) and
                    (e["name"] in ("操戈","餉事") or
                     e["name"]=="浪裏玄跳" and not self.wait_for_extra_fish)
                    for i,e in self.enemies.items()))

    def engagement(self):
        if self.finish is None:
            self.check_soldiers=self.soldier_block
            super().engagement()
            if self.goal():
                self.finish=self.t

    def run(self,until,samples=(),hz=10):
        result=super().run(until,samples,hz)
        if self.finish is not None and not self.diagnostic and not self.errors and result["complete"]:
            result.update(status="clear",outcome="VICTORY",valid=True)
            metrics=result["metrics"] or dict(kills=self.kills,life=self.life)
            metrics.update(defense=self.finish,censored=False)
            result["metrics"]=metrics
        result["finish"]=self.finish
        return result

    def advance(self,dt):
        if self.finish is not None:
            return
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
            if n==ASH:
                u["hp"]=min(u["max_hp"],u["hp"]+u["max_hp"]*dt*(.03 if self.t-u["placed"]>=15 else .015))
            elif n==HOS:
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
