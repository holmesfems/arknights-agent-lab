"""Measure CE-6 paired silhouettes and independently replay tie-order hypotheses."""
import sys,csv,json
from pathlib import Path
from itertools import groupby
from statistics import median
import cv2 as cv
import numpy as np
from combat import CE
from compare_spawn import rows
from paired_contact import CASES,replay
from indicator_audit import score

# (scale, origin) per recording and group. C and D change across takeover.
CLOCKS=[[(2,480)]*3,[(1,891)]*3,[(2,343),(2,343),(2,639)],
        [(2,-2422),(2,-1921),(2,-1921)]]
WINDOWS=[(4852,(275,425)),(5034,(565,724)),(5216,(275,425))]

def silhouettes(path,clocks):
    v=cv.VideoCapture(str(path))
    try:
        if (v.get(3),v.get(4),v.get(5))!=(1920,1080,60):raise ValueError(path)
        for j,((scale,origin),(t,tops)) in enumerate(zip(clocks,WINDOWS,strict=True)):
            start=(t-6)*scale+origin
            v.set(1,start)
            samples=[]
            for _ in range(10*scale):
                ok,m=v.read()
                if not ok:raise EOFError(path)
                samples.append([int((m[y:y+65,1470:1630].max(axis=2)<32).sum()) for y in tops])
            indices=[]
            stable=True
            for seq in zip(*samples):
                baseline=median(seq[:3*scale])
                threshold=baseline+1100
                indices.append(start+next(i for i in range(3*scale,len(seq)-1)
                                          if min(seq[i:i+2])>threshold))
                i=indices[-1]-start
                stable &= (min(seq[i:i+2])>baseline+1400 and max(seq[:i])<=baseline+800)
            a,b=indices
            yield dict(video=path.name,pair=j+1,upper_image=a,lower_image=b,
                       upper_F=(a-origin)/scale,lower_F=(b-origin)/scale,stable=stable,
                       first='upper' if a<b else 'lower' if b<a else 'unresolved')
    finally:v.release()

def order_metrics(opts,refs):
    b=CE(**opts)
    obs=list(rows(b.data))
    seq=sorted((f,e['index']) for f,actions in b.actions.items() for op,e in actions if op=='spawn')
    groups=[list(g) for _,g in groupby(seq,key=lambda x:obs[x[1]]['nominal'])]
    pairs=[g for g in groups if len(g)>1]
    def lane(j):return b.data['routes'][obs[j]['route']][0][1]
    tail=[('upper' if lane(a)<lane(z) else 'lower') for (_,a),(_,z) in pairs[-3:]]
    judged=[r for r in refs if r['first']!='unresolved']
    return dict(first_movie=score([f-obs[j]['observed'] for f,j in seq]),
                groups=len(pairs),ordered=sum(all(obs[a]['observed']<obs[z]['observed']
                for (_,a),(_,z) in zip(g,g[1:])) for g in pairs),tail=tail,
                resolved=len(judged),matched=sum(r['first']==tail[r['pair']-1] for r in judged))

def run(out,paired,paths):
    refs=[r for p,clocks in zip(paths,CLOCKS,strict=True) for r in silhouettes(p,clocks)]
    with paired.open(encoding='utf-8-sig') as f:
        hounds=[dict(start=int(r['start']),stop=float(r['stop']),hurt=float(r['hurt']))
                for r in csv.DictReader(f)]
    out.mkdir(exist_ok=True,parents=True)
    with (out/'silhouettes.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(refs[0]))
        w.writeheader()
        w.writerows(refs)
    results={}
    for name in ['v8','poll','contact']:
        for ties in ['reverse','midpoint']:
            opts=dict(CASES[name],ties=ties)
            order=order_metrics(opts,refs)
            r=replay(opts,hounds)
            log=CE(**opts).run_frames()['log']
            blocks=[e for e in log if e['event']=='block']
            last=next(e for e in reversed(log) if e['event']=='blast')
            results[name+'_'+ties]=dict(r,order=order,last_blocks=blocks[-2:],blast=last)
            print(name,ties,order['ordered'],order['matched'],order['first_movie']['within1'],
                  r['hud'],r['outcome'],r['takeover'])
    (out/'order.json').write_text(json.dumps(results,indent=2),'utf8')

if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),list(map(Path,sys.argv[3:])))

