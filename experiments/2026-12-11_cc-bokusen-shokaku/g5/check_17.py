"""Compare 1-7 first-shadow measurements with JP scheduler actions, in 30Hz frames."""
from pathlib import Path
from collections import Counter
import csv, json, hashlib

OUT=Path(__file__).resolve().parent
LEVEL=OUT.parents[2]/'tmp/cc/jp-main-01-07.json'
TABLE=Path('E:/video/an/an394_wang/files/1-7_spawn/spawn_list.md')

def schedule(level):
    wave,=level['waves']
    start=wave['preDelay']
    spawns=[]; previews=[]; group=0
    for frag in wave['fragments']:
        start+=frag['preDelay']
        end=start
        group+=int(any(a['actionType']=='SPAWN' for a in frag['actions']))
        for a in frag['actions']:
            assert not (a['hiddenGroup'] or a['blockFragment'] or a['randomSpawnGroupKey'])
            t=start+a['preDelay']
            kind=a['actionType']
            if a['autoPreviewRoute']: previews.append(t-3)
            if kind=='PREVIEW_CURSOR': previews.append(t)
            assert kind in ('STORY','PREVIEW_CURSOR','SPAWN')
            for i in range(a['count']):
                at=t+i*a['interval']
                end=max(end,at)
                if kind=='SPAWN':
                    route=a['routeIndex']
                    lane={5:'上',3:'中',1:'下'}[level['routes'][route]['startPosition']['row']]
                    spawns.append((at,lane,route,a['key'],group))
        start=end
    return spawns,previews

def compare():
    spawns,previews=schedule(json.loads(LEVEL.read_text('utf-8-sig')))
    lookup={(t,lane):(route,key,g) for t,lane,route,key,g in spawns}
    assert len(lookup)==len(spawns)
    rows=[]
    for line in TABLE.read_text('utf-8-sig').splitlines():
        if not line.startswith('| '): continue
        parts=[s.strip() for s in line.strip('|').split('|')]
        if not parts[0].isdigit(): continue
        number,frame,lane,enemy,sec=parts
        n,frame,t=int(number),int(frame),float(sec)
        route,key,g=lookup.pop((t,lane))
        assert n==len(rows)+1 and (not rows or t>=rows[-1]['sec'])
        raw=round(t*30)
        # Tied slots use measured order. This does not independently predict lane priority.
        before=sum(p<t for p in previews)
        tie=previews.count(t)
        pred=raw+n+1+(g-1)+2*before+tie
        rows.append(dict(n=n,sec=t,lane=lane,enemy=enemy,route=route,key=key,group=g,
                         raw_F=raw,shadow_F=frame,lag_F=frame-raw,
                         delta_lag_F=frame-raw-rows[-1]['lag_F'] if rows else None,
                         extra_after_first_F=frame-raw-(n-1)-4,
                         prior_preview=before,same_time_preview=tie,fit_F=pred,error_F=frame-pred))
    assert not lookup and len(rows)==41
    return rows

if __name__=='__main__':
    rows=compare()
    with (OUT/'timing_17.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print('sha256',hashlib.sha256(LEVEL.read_bytes()).hexdigest())
    print('gap residual',Counter(r['delta_lag_F'] for r in rows[1:]))
    print('exceptions',[(r['n'],r['delta_lag_F']) for r in rows[1:] if r['delta_lag_F']!=1])
    print('fit error',Counter(r['error_F'] for r in rows))
    print('data order inversions',[(a['n'],b['n'])for a,b in zip(rows,rows[1:]) if a['sec']==b['sec'] and a['route']>b['route']])

