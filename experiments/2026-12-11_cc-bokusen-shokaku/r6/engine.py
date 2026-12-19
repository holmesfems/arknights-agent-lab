"""Offline Goal 4 model. No UI, controller or video dependencies."""
from pathlib import Path
import sys, json, math
from copy import deepcopy
from heapq import heapify, heappush, heappop
from collections import defaultdict
from math import ceil, isfinite
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT/'g28'/'r6'),str(ROOT/'g28'),str(ROOT/'g28'/'eval')]
import mechanics, replay, battle
from battle import WANG, TRAG, BANNED, TILES, DATA, RULES, cell, dist, require
replay.install()


def read(p):
    return json.loads(Path(p).read_text('utf-8-sig'))


def save(p, value, pretty=False):
    path = HERE/p
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False,
                              indent=2 if pretty else None,separators=(',',':'))+'\n','utf8')


class Model(mechanics.Mechanics):
    """Keep R5 clocks. Only alternative talent selection is deferred."""
    regular = coins = splash = False
    outgoing = pulse = blocking = True

    def __init__(self, plan, diagnostic=False, *, variant='field', delay=0, shape='base',
                 reverse=False, trace=False, link=12, writer=0):
        if variant not in ('r5','field','full','outgoing') or shape not in ('base','tile','radius'):
            raise ValueError('variant or shape')
        self.outgoing = variant != 'r5'
        self.pulse = self.blocking = variant in ('full','field')
        self.splash = self.regular = self.coins = variant == 'full'
        super().__init__(plan, diagnostic)
        self.delay, self.shape, self.reverse, self.trace = delay, shape, reverse, trace
        self.link, self.writer = link, writer
        self.talents, self.shots, self.checks, self.obs = [], [], [], []
        self.before = []
        self.cut = None
        self.done = 0
        self.deadlines = set()

    def device(self,a):
        if a['value'] != 'Stone':
            return super().device(a)
        q = tuple(a['pos'])
        land = sorted((dist(e['pos'],q),e['id'],e['pos']) for e in self.visible() if not e['air'])
        same = any(cell(x)==q for _,_,x in land)
        check = dict(t=self.t,q=q,ground=land[:3],same=same,stock=self.stock,dp=self.dp,
                     cd=round(max(0,self.last_stone+4-self.t),4),free=q not in self.reserved(),ok=False)
        self.checks.append(check)
        if self.shape == 'tile' and same or self.shape == 'radius' and land and land[0][0]<=.4:
            raise ValueError('enemy on stone tile')
        if not self.delay and self.link == 12:
            before = set(self.stones)
            super().device(a)
            check.update(ok=True,auto=next(iter(self.stones.keys()-before-{q}),None))
            return
        new = self.pay(2,a)
        require(self.load.get(WANG)==2 and WANG in self.units and self.stock>0 and
                self.t-self.last_stone>=3.9999,'stone unavailable')
        require(check['free'] and q not in BANNED and TILES[q]['buildableType']!='NONE','stone tile')
        require(not land or land[0][0]>self.cfg['stone_occupancy'],'enemy on stone tile')
        self.dp = new
        self.last_stone = self.t
        self.stock -= 1
        self.stones[q] = {}
        self.placed[q] = (self.t, True)
        check['ok'] = True
        self.connect(self.t, {q})
        self.talents.append((self.t+self.delay/30,q,self.t,check))
        self.generate()

    def generate(self):
        while self.talents and self.talents[0][0]<=self.t+1e-7:
            due,q,start,check = self.talents.pop(0)
            if self.placed.get(q)!=(start,True):
                continue
            x,y = q
            taken = self.reserved()
            opts = [p for p in [(x,y-1),(x+1,y),(x,y+1),(x-1,y)]
                    if p in TILES and 0<=p[0]<=9 and p[1]>=0 and p not in taken]
            if not opts:
                continue
            es = self.visible()
            occupied = {cell(e['pos']) for e in es}
            def score(p):
                if p in occupied:
                    return (0,min(dist(e['pos'],p) for e in es) if self.cfg['stone_nearest'] else 0)
                if p in BANNED or TILES[p]['buildableType']=='NONE':
                    return (1,0)
                return (2 if TILES[p]['heightType']=='LOWLAND' else 3,0)
            p = min(opts,key=score)
            check.update(auto=p,generated=self.t,due=due)
            self.stones[p] = {}
            self.placed[p] = (self.t,False)
            self.connect(start,{p})

    def connect(self,start,new):
        for q,axes in self.stones.items():
            for a in (0,1):
                count = 1
                for sign in (-1,1):
                    z = list(q)
                    for _ in range(3):
                        z[a] += sign
                        if tuple(z) not in self.stones:
                            break
                        count += 1
                if count>1:
                    axes[a] = max(axes.get(a,0),min(3,count))
            if not axes or q in self.period:
                continue
            placed,manual = self.placed[q]
            link = start+(1 if manual and placed==start and q in new else self.link)/30
            first = link+1
            if manual:
                delta = round((first-placed)*30)
                first = placed+(delta+(2-delta)%3)/30
            self.period[q] = (3 if manual else 4)/30
            self.ready_at[q] = round(first,7)
            self.record('stone_link',pos=q,manual=manual,link=link,ready=self.ready_at[q])

    def advance(self,dt):
        if self.reverse and self.stage.swimmers:
            # Swap only simultaneous due swimmers, then restore enemy iteration order.
            ids = [i for i,e in self.enemies.items() if e.get('_swim') and e.get('_hop',math.inf)<=self.t+1e-7]
            if len(ids)>1:
                old = list(self.enemies)
                it = iter(reversed(ids))
                seq = [next(it) if i in ids else i for i in old]
                self.enemies = {i:self.enemies[i] for i in seq}
                super().advance(dt)
                self.enemies = {i:self.enemies[i] for i in dict.fromkeys(old+list(self.enemies)) if i in self.enemies}
                return
        super().advance(dt)

    def engagement(self):
        self.generate()
        while self.shots and self.shots[0][0] <= self.t+1e-7:
            super().hostile_hit(*self.shots.pop(0)[1:])
        super().engagement()

    def hostile(self,e):
        aiming = 'swing' in e
        if not self.outgoing:
            replay.PeriodicBattle.hostile(self,e)
        else:
            super().hostile(e)
        if self.trace and not aiming and e.get('swing'):
            self.record('lock',id=e['id'],pos=e['pos'],targets=[u['name'] for u in e['swing']],
                        fire=e['stop'],radius=e['radius'])

    def hostile_hit(self,i,u,atk,kind):
        if self.trace:
            self.record('impact_attempt',id=i,target=u['name'],hp=u['hp'],atk=atk)
        if self.writer and self.enemies.get(i,{}).get('name')=='挟潮・来':
            self.shots.append((self.t+self.writer/30,i,u,atk,kind))
            return True
        return super().hostile_hit(i,u,atk,kind)

    def action(self,a):
        if self.trace:
            self.before.append(self.observe())
        super().action(a)
        if self.trace:
            self.obs.append(self.observe())

    def observe(self):
        bench=[n for n in self.load if n not in self.units]
        # Seven-member experiments: bench, knife, Wang and Magallan tokens.
        cards=len(bench)+1+int(WANG in self.units)+int(battle.MAG in self.units)
        return dict(t=self.t,dp=self.dp,slots=self.slots(),stock=self.stock,kills=self.kills,
                    card_count=cards if self.limit==9 and battle.CLOSURE in self.units and self.center else None,
                    sp={n:round(u['sp'],2) for n,u in self.units.items() if not u['token']},
                    hand=self.stage.hand,alive=list(self.units),reserve=bench,
                    ready={n:u['sp']>=u['p'].get('need',0) and not u['active'] for n,u in self.units.items()},
                    cd=round(max(0,4+self.last_stone-self.t),3))

    def frame(self,t):
        f = super().frame(t)
        if self.trace:
            f['state'] = self.observe()
            for i,e in self.enemies.items():
                f['enemies'][str(i)].update(target=[v['name'] for v in e.get('swing',[])],
                    stop=e.get('stop',0),bind=e['bind'],stun=e['stun'],speed=e['_speed'],
                    slow_until=e['slow_end'],stone=e.get('stone_slows',[]).copy(),
                    waiting=e.get('_wait'),path=e['_path'][-1:] if e.get('_path') else [])
        return f


    def run(self, until, samples=(), hz=30, *, pause=None):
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
        for i, s in enumerate(getattr(self, "spawn_schedule", DATA["spawns"])):
            # Alternate clock: pause only the scheduler during stamp animation.
            delay = self.cfg["spawn_interval"]
            if self.cfg["fly_interval"] and TILES.get(tuple(DATA["routes"][s["route"]]["start"]),{}).get("tileKey")=="tile_flystart":
                delay = self.cfg["fly_interval"]
            stamps = max(0, ceil((s["t"]-RULES["stamp_first"])/(RULES["period"]-delay))) if delay else 0
            spawns[round(s["t"]+stamps*delay,7)].append((i, s))
        times = {round(i / hz, 7) for i in range(ceil(hz * until))} | {until}
        times.update(t for t in actions.keys() | spawns.keys() if t <= until)
        if self.cut is not None:
            require(until == self.end and hz == self.hz, 'changed clock')
            times = {x for x in times if x >= self.cut} | self.deadlines
            require(all(x>=self.cut for x in samples), 'sample precedes snapshot')
        wanted = sorted(set(samples) | {until}, reverse=True)
        require(wanted[-1] >= 0 and wanted[0] <= until, "sample bounds")
        queue = list(times)
        executed = self.done
        heapify(queue)
        while queue:
            if pause is not None and queue[0]>=pause:
                self.cut,self.done,self.end,self.hz = pause,executed,until,hz
                self.deadlines = {x for x in self.deadlines if x>=pause}
                return self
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
                due.extend(getattr(self, 'cast_deadlines', ()))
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
                        if when > t:
                            self.deadlines.add(when)
                        if when > t and when not in times:
                            heappush(queue, when)
                            times.add(when)
            if wanted and t == wanted[-1]:
                self.frames.append(self.frame(wanted.pop()))
            if (not self.life or self.victory()) and not self.diagnostic:
                break
        if not self.frames or self.frames[-1]["t"] != self.t:
            self.frames.append(self.frame(self.t))
        self.done = executed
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

    def fork(self,plan):
        """Clone one object graph so locks, shots, timers and RNG retain identity."""
        if self.cut is None:
            raise ValueError('prefix terminated before snapshot')
        def prefix(p):
            return {**p,'events':[a for a in p['events'] if a['t']<self.cut]}
        require(prefix(plan)==prefix(self.plan),'changed prefix or settings')
        require(all(a.get('name') in self.plan['loadout'] for a in plan['events']
                    if a['op'] in ('deploy','skill')), 'explicit loadout required')
        # Previous append-only log rows are immutable during a branch.
        b = deepcopy(self,{id(self.log):self.log.copy(),id(self.stage.events):self.stage.events.copy()})
        b.plan=plan
        return b


def snapshot(plan,cut,end,*,model_cls=Model,**opts):
    b = model_cls(plan,**opts)
    if b.run(end,pause=cut) is not b:
        raise ValueError(('prefix ended',b.t,b.errors[:1]))
    return b


if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser()
    cli.add_argument('plan')
    cli.add_argument('--until',type=float,default=210)
    cli.add_argument('--options',type=json.loads,default={})
    args=cli.parse_args()
    b=Model(read(args.plan),**args.options)
    print(json.dumps(battle.brief(b.run(args.until)),ensure_ascii=False))
