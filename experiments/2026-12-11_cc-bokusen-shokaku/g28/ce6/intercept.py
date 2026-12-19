"""Sensitivity to the final deployment and manual stop, no search."""
import sys,csv
from math import dist
from pathlib import Path
from combat import CE,gap

def run(delta=0,stop_delta=0,flight_wait=0,**options):
    c=CE(**options)
    # Modify the time of the final deployment only in this independent replay.
    f,a=max(((t,e) for t,entries in c.actions.items() for e in entries if e[0]=='deploy'),key=lambda x:x[0])
    c.actions[f].remove(a)
    c.actions.setdefault(f+delta,[]).append(a)
    stop=max(t for t,entries in c.actions.items() if any(op=='stop' and e['key']=='horn' for op,e in entries))
    if flight_wait not in (0,1):raise ValueError('flight_wait')
    if stop_delta or flight_wait:
        action=next(a for a in c.actions[stop] if a[0]=='stop' and a[1]['key']=='horn')
        c.actions[stop].remove(action)
        stop+=stop_delta
        c.actions.setdefault(stop,[]).append(('stop',dict(action[1],flight_wait=flight_wait)))
    result=c.run_frames()
    events=result['log']
    block=next((e for e in events if e['event']=='block' and e['name']==a[1]['key']),None)
    launch=next((e for e in events if e['event']=='launch' and e['frame']==stop
                 and e.get('full') and e.get('name')=='horn'),None)
    shot=launch and next((e for e in events if e['event']=='blast' and e['frame']>=stop
                 and e['name']=='horn' and e['target']==launch['target']),None)
    x=margin=side=impact=hit=None
    if block and 'horn' in c.units:
        x=round(block['pos'][0],6)
        radius=c.radii[c.data['spawns'][block['id']]['enemy']]
        margin=round(radius-min(gap(block['pos'],cell) for cell in c.units['horn']['area']),6)
    if shot:
        impact=shot['frame']
        hit=sum(v>=0 for _,_,v in shot['candidates'])
        side=min((round(v,6) for _,p,v in shot['candidates'] if p[1]!=shot['pos'][1]),default=None)
    return dict(delta=delta,stop_delta=stop_delta,stop=stop,flight_wait=flight_wait,rounds=launch['rounds'] if launch else 0,
                deploy=f+delta,block=block['frame'] if block else None,x=x,
                range_margin=margin,impact=impact,blast_margin=side,inside=hit,
                kills=result['kills'],leaks=result['leaks'],last=result['frame'],
                invalid=sum(e['event']=='invalid' for e in events))

if __name__=='__main__':
    out=[]
    for name,opts in [('current',{}),('previous',dict(contact_model=False)),
                      ('spawn_early',dict(initial=4)),('spawn_late',dict(initial=6)),
                      ('before_tracking',dict(tracking=False)),
                      ('acceleration',dict(tracking=False,acceleration=3.25,uniform_contact=True,acquisition=2,reset_on_end=True))]:
        for d in range(-8,9):
            r=run(d,**opts)
            out.append(dict(model=name,**r))
            if name=='current':print(d,r['x'],r['range_margin'],r['blast_margin'],r['inside'],r['last'])
    if len(sys.argv)>1:
        with Path(sys.argv[1]).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(out[0]))
            w.writeheader()
            w.writerows(out)
