"""Search fixed actions only. Keep outstanding deadlines across checkpoints.
Finalists must also run from t=0 with the unmodified replay CLI.
"""
from search119 import *
from battle import DATA, RULES, TILES
from heapq import heapify, heappop, heappush
from collections import defaultdict
from math import ceil
import pickle
def edit(p,mods={},extra=()):
    events=[]
    for e in p['events']:
        v=mods.get(e['t'],{})
        if v is not None:
            events.append(dict(e,**(v if isinstance(v,dict) else dict(t=v))))
    return dict(p,events=sorted(events+list(extra),key=lambda x:x['t']))
def step(b,end):
    assert b.wave_clock=='periodic'
    spawns=defaultdict(list)
    for i,s in enumerate(DATA['spawns']):
        d=b.cfg['spawn_interval']
        if b.cfg['fly_interval'] and TILES.get(tuple(DATA['routes'][s['route']]['start']),{}).get('tileKey')=='tile_flystart':
            d=b.cfg['fly_interval']
        n=max(0,ceil((s['t']-RULES['stamp_first'])/(RULES['period']-d))) if d else 0
        spawns[round(s['t']+n*d,7)].append((i,s))
    actions=defaultdict(list)
    for a in b.plan['events']:
        assert 'ready_timeout' not in a
        actions[a['t']].append(a)
    start=getattr(b,'cut',0)
    times={round(i/30,7) for i in range(max(0,int(start*30)-1),ceil(end*30)+1)}
    times.update(actions);times.update(spawns)
    due_set=getattr(b,'due_set',set())
    times.update(due_set)
    times={x for x in times if start<=x<end}
    queue=list(times);heapify(queue)
    while queue:
        t=heappop(queue)
        dt=t-b.t;b.t=t;b.advance(dt)
        if not b.life or b.victory():break
        for i,s in spawns.get(t,[]):b.spawn(i,s['enemy'],s['route'],wave=True)
        for a in actions.get(t,[]):
            try:b.action(a)
            except (ValueError,KeyError,TypeError,IndexError) as err:
                b.error(err,a)
                return b
        b.engagement()
        if b.cached_rank and abs(t*30-round(t*30))<2e-6:
            for e in b.enemies.values():
                if e['hidden']:e.pop('_rank_distance',None)
                else:e['_rank_distance']=e['remaining']
        assert b.cfg['deadlines'] and not b.cfg['precise_impacts']
        due=[b.stage.next_stamp,b.stage.pending_print]
        due.extend(item[0] for items in (b.flights,b.writer_shots,b.windups,b.coins_in_flight) for item in items)
        for e in b.enemies.values():
            if e['name']=='餉事' and e['_speed']>0:due.append(t+e['remaining']/e['_speed'])
            if 'swing' in e and b.cfg['enemy_deadlines']:due.extend((e['stop'],e['next']))
        due.extend(e['_hop'] for e in b.stage.swimmers.values())
        for when in due:
            if t+1e-8<when<500:
                when=round(when,7)
                if when>=end:due_set.add(when)
                elif when>t and when not in times:
                    heappush(queue,when);times.add(when)
        if not b.life or b.victory():break
    b.cut=end;b.due_set={x for x in due_set if x>=end}
    return b
def snap(p,t):
    b=step(Sim(p,False),t)
    return freeze(b)
def freeze(b):
    assert b.life and not b.errors,(result(b),b.errors)
    b.log=[]
    return pickle.dumps(b,5)
def test(blob,p,t):
    b=pickle.loads(blob)
    assert [a for a in p['events'] if a['t']<b.cut]==[a for a in b.plan['events'] if a['t']<b.cut]
    b.plan=p
    return step(b,t)
def stone(t,x,y):
    return dict(t=t,op='device',pos=[x,y],value='Stone',cost=2)
if __name__=='__main__':
    b=run(P)
    h=test(snap(P,73),P,180)
    print(result(b),result(h),h.log==[x for x in b.log if x['t']>=73])
