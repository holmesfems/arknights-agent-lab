"""Optional R7 ground block displacement and ordinary ally targeting. See BLOCK_SOURCES.md."""
from math import hypot, dist, floor
from battle_stage import path, cell, TILES

def landing(center, pos, held, mode):
    """Screen coordinates: positive y points down. held contains stable destinations."""
    x,y=center
    dx,dy=pos[0]-x,pos[1]-y
    r=hypot(dx,dy)
    if mode=='off' or r<=1e-5 or (mode=='inner' and r>=.5):
        return pos
    radius=max(.5,r)
    a,b=dx*radius/r,dy*radius/r
    sx=sy=0.
    overlap=False
    for px,py in held:
        vx,vy=px-x,py-y
        d=hypot(a-vx,b-vy)
        if d<.1:
            overlap=True
            length=hypot(vx,vy)
            if length:
                sx-=vy/length
                sy+=vx/length
        elif d<.4:
            k=(.4-d)*50/d
            sx+=(a-vx)*k
            sy+=(b-vy)*k
    norm=hypot(sx,sy)
    if overlap and norm>1e-10:
        a+=.2*sx/norm
        b+=.2*sy/norm
        k=radius/hypot(a,b)
        a,b=a*k,b*k
    return x+a,y+b

def route_score(e,walls):
    """Checkpoint distance from the current tile plus signed forward projection."""
    pos=e['pos']
    origin=p=cell(pos)
    total=0
    first=None
    for kind,value in e['_steps'][e['_done']+1:]:
        if kind=='APPEAR_AT_POS':
            p=tuple(value)
        elif kind=='MOVE':
            q=tuple(value)
            if first is None:
                first=q
            if e['air']:
                total+=abs(p[0]-q[0])+abs(p[1]-q[1])
            elif p!=q:
                nodes=path(p,q,walls)
                if not nodes:
                    return dist(pos,first)
                total+=len(nodes)-1
            p=q
    if first is None:
        return e['remaining']
    if origin not in TILES:
        return dist(pos,first)
    for kind,q,_ in reversed(e['_path']):
        if kind in ('DISAPPEAR','APPEAR_AT_POS','WAIT_FOR_SECONDS'):
            break
        if kind=='MOVE' and (length:=dist(pos,q))>1e-8:
            total+=sum((b-a)*(c-a) for a,b,c in zip(pos,origin,q))/length
            break
    return total

def bucket(value):
    # Positive distance, filter 4. Avoid losing a bin to 7-decimal simulation times.
    return value if value<=.1 else floor(value*10+1e-6)/10

class BlockRules:
    def __init__(self,plan,diagnostic=False,*,block_offset=None,aggro_bins=None,project_route=None,**opts):
        cfg=dict(plan.get('model',{}))
        def resolve(key,value,default):
            v=cfg.pop(key,default)
            return v if value is None else value
        self.block_offset=resolve('block_offset',block_offset,'off')
        self.aggro_bins=resolve('aggro_bins',aggro_bins,False)
        self.project_route=resolve('project_route',project_route,False)
        if self.block_offset not in ('off','inner','multi') or any(
                type(v) is not bool for v in (self.aggro_bins,self.project_route)):
            raise ValueError('block_offset must be off/inner/multi, aggro_bins and project_route must be boolean')
        clean=dict(plan,model=cfg) if cfg!=plan.get('model',{}) else plan
        super().__init__(clean,diagnostic,**opts)
        self.plan=plan

    def assign(self,free,candidates):
        if self.block_offset=='off':
            return super().assign(free,candidates)
        start=len(self.log)
        super().assign(free,candidates)
        # Use actual acquisition order, including multiple captures in one scan.
        new=[x for x in self.log[start:] if x['event']=='block']
        entering={x['id'] for x in new}
        held={}
        for i,e in self.enemies.items():
            n=e['block']
            if n not in free or i in entering:
                e.pop('_offset',None)
            elif not e['hidden']:
                held.setdefault(n,[]).append(e['_offset'][3] if '_offset' in e else e['pos'])
        for x in new:
            e=self.enemies[x['id']]
            n=x['name']
            peers=held.setdefault(n,[])
            dest=landing(self.units[n]['pos'],e['pos'],peers,self.block_offset)
            peers.append(dest)
            if dist(dest,e['pos'])>1e-8:
                e['_offset']=(n,self.t,e['pos'],dest)
                self.record('block_offset',id=e['id'],name=n,origin=e['pos'],dest=dest)

    def advance(self,dt):
        if self.block_offset!='off':
            for e in self.enemies.values():
                if '_offset' not in e:
                    continue
                n,start,origin,dest=e['_offset']
                if e['block']!=n or n not in self.units or e['hidden']:
                    del e['_offset']
                    continue
                frames=min(6,floor((self.t-start)*30+1e-5))
                pos=tuple(a+(b-a)*frames/6 for a,b in zip(origin,dest))
                if e['_path'] and e['_path'][-1][0]=='MOVE':
                    q=e['_path'][-1][1]
                    e['remaining']=max(0,e['remaining']+dist(pos,q)-dist(e['pos'],q))
                e['pos']=pos
                if frames==6:
                    del e['_offset']
        super().advance(dt)

    def attack(self,u):
        if not (self.aggro_bins or self.project_route) or self.t+1e-8<u['next'] or u['p']['type'] in ('none','heal'):
            return super().attack(u)
        # R5 uses remaining as its last sort key before ID. Provide a temporary
        # ranking only during ally target selection, preserving higher priorities.
        previous=[]
        try:
            for order,e in enumerate(self.visible()):
                value=route_score(e,self.stage.walls) if self.project_route else e['remaining']
                previous.append((e,e['remaining']))
                e['remaining']=(bucket(value) if self.aggro_bins else value,order)
            return super().attack(u)
        finally:
            for e,value in previous:
                e['remaining']=value
