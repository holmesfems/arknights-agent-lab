from reference8 import *
import battle_stage as terrain

FENCES=frozenset(p for p,t in TILES.items() if t['tileKey'] in ('tile_fence','tile_fence_bound'))

def cat_route(start,goal,air,walls):
    if air:return (goal,)
    # A ridge can be attacked on normal routes, but never traversed by a lure.
    blocked=frozenset(walls)|FENCES
    nodes=terrain.path(start,goal,blocked)
    if not nodes:return ()
    return terrain.shortcuts(nodes,blocked)[1:] or (goal,)

def cat_walk(pos,route,budget):
    while route:
        x,y=pos
        q=route[0]
        r=dist(pos,q)
        if r>budget:
            f=budget/r
            return (x+(q[0]-x)*f,y+(q[1]-y)*f),route
        pos=q
        budget-=r
        route=route[1:]
    return pos,()

def cat_range(q, tile):
    return abs(tile[0]-q[0])+abs(tile[1]-q[1])<=2

class Lure(Contact):
    """Temporary ground routes and direct flight to the cat."""
    boom_frames=46  # hypothesis: 3F pre-delay plus End.On_Attack at 43F
    trigger_tile=False
    scan_delay=.1
    spawn_grace=0.
    slow_at_boom_only=False
    resume_edge=False
    def __init__(self,p):
        super().__init__(p)
        move=self.stage.move
        def step(e,t,dt,factor):
            cat=self.cat
            if cat and 'pulse' not in cat and e['id'] in cat.get('following',[]):
                walls=frozenset(self.stage.walls)
                prev,route=cat['routes'][e['id']]
                if prev!=walls and not e['air']:
                    route=cat_route(battle.cell(e['pos']),cat['q'],False,walls)
                    if not route:
                        cat['following'].remove(e['id'])
                        del cat['routes'][e['id']]
                        self.stage._reroute(e)
                        return move(e,t,dt,factor)
                e['_wait']=max(0,e['_wait']-dt)
                e['pos'],route=cat_walk(e['pos'],route,dt*e['_speed']*factor)
                cat['routes'][e['id']]=(walls,route)
                return False
            return move(e,t,dt,factor)
        self.stage.move=step
    def dispatch(self,a):
        super().dispatch(a)
        if a.get('value')=='Cat':
            self.catready=self.t+25*RULES['redeploy_factor']
            self.cat.update(following=[],routes={},scan=self.t+self.scan_delay)
    def engagement(self):
        c=self.cat
        if c:
            q=c['q']
            if 'pulse' not in c:
                if 'boom_at' not in c and self.t+1e-7>=c['scan']:
                    c['scan']+=.1
                    for e in sorted(self.visible(),key=lambda e:(e['name'] not in ('雲中墨賊・蝕','挟潮・来','浪裏玄跳'),e['remaining'])):
                        if len(c['following'])>=4:break
                        if e['name']=='抜山' or e['id'] in c['following'] or e['block']:continue
                        if self.t+1e-7 < e['t']+self.spawn_grace:continue
                        x,y=battle.cell(e['pos'])
                        if not cat_range(q,(x,y)):continue
                        walls=frozenset(self.stage.walls)
                        route=cat_route((x,y),q,e['air'],walls)
                        if not route:continue
                        c['routes'][e['id']]=(walls,route)
                        self.record('cat_follow',id=e['id'],route=route)
                        c['following'].append(e['id'])
                if 'boom_at' not in c:
                    arrivals=[e['id'] for e in self.visible() if e['id'] in c['following']
                        and (battle.cell(e['pos'])==q if self.trigger_tile else dist(e['pos'],q)<=.4+1e-7)]
                    if arrivals or self.t+1e-7>=c['until']:
                        c['boom_at']=self.t+self.boom_frames/30

                        self.record('cat_arrival',ids=arrivals,reason='contact' if arrivals else 'timeout')
                if self.t+1e-7>=c.get('boom_at',1e6):
                    c.update(pulse=self.t,until=self.t+6)
                    self.record('trigger_cat',pos=q,targets=c['following'])
                    for e in self.visible():
                        if e['id'] in c['following'] and not e['air']:
                            self.stage._reroute(e)
                            if self.resume_edge:self.stage._resume_edge(e,True)
            if self.t+1e-7>=c.get('pulse',1e6):
                if self.t+1e-7>=c['until']:self.cat=None
                else:
                    c['pulse']+=.5
                    u=self.units.get(TRAG)
                    atk=u['atk'] if u else 0
                    self.record('cat_pulse',atk=atk,targets=[e['id'] for e in self.visible() if cat_range(q,battle.cell(e['pos']))])
                    for e in self.visible():
                        if cat_range(q,battle.cell(e['pos'])):
                            if not self.slow_at_boom_only or abs(c['until']-self.t-6)<1e-6:
                                e.update(slow=.2,slow_end=max(e['slow_end'],c['until']))
                            if u is None:continue
                            self.hit(TRAG,e,atk*1.5,'arts')
                            battle.Battle.nerve(self,e,atk*.25,u)
        battle.Battle.engagement(self)
def ref():
    p=original()
    p['events'][18].update(t=34.33,pos=[9,3])
    return p
def run(p=None,seed=0,end=175):
    return replay8(p or ref(),end,seed,Lure)
def brief(b):
    print(b.t,b.kills,b.dp,b.errors,b.leaks,b.deaths)
    print([(l['t'],l.get('id',l.get('targets'))) for l in b.log if l['event'] in ('kill','trigger_cat')])
    print([(i,round(e['hp']),round(e['nerve']))for i,e in b.enemies.items()if i<3])
if __name__=='__main__':brief(run())




