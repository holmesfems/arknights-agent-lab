"""Compare 4th-cat positions and Myrtle cast frames using live JP slots and timings."""
from jump16 import *
def five(*,flagcast=135.,until=185.25,center=(7,2),shutdown=188.85,
         new_ash=159.24,bind=None,asc3=None,**kw):
    ethan=max(139.46,flagcast+4.6)
    p=trial16(**dict(dict(ethan=ethan,mout=ethan-.02,bind=bind or max(160.7,ethan+21.2),
         ash=new_ash,cast=new_ash+.12),**kw))
    a=p['events']
    for v in a:
        if v.get('name')==M:
            if v['op']=='skill' and v['t']>120:v.update(t=flagcast)
            if v['op']=='retreat' and v['t']>120:v.update(t=max(144.58,flagcast+8.1))
    if until:
        a.extend([ret(until,ASH),dep(until+.03,CLOSURE,6,2),dev(until+.06,'Center',*center),
                    skill(until+.18,CLOSURE,2),ret(shutdown,CLOSURE)])
    if asc3:a.append(skill(asc3,ASC,2))
    a.sort(key=lambda v:v['t'])
    return p
def pathscore(v):
    t,c,g,s=v
    p=five(flagcast=g,cat4=t,catpos=c,kt3=169.94)
    b=sim16(p,s,end=210)
    ids=[l['id'] for l in b.log if l['event']=='kill' and 110<l['t'] and l['id']<57]
    return dict(v=v,t=round(b.t,3),k=b.kills,dp=b.dp,dead={e['name']:round(e['t'],2)for e in b.deaths},
       ids=ids,error=b.errors[:1],leak=b.leaks[:1],cat=[l['targets']for l in b.log if l['event']=='trigger_cat' and l['t']>160])
if __name__=='__main__':
    jobs=[(t,c,g,s)for t in (168.13,170.3,172.24,174.)for c in ((7,0),(7,1),(7,2),(7,3),(7,4),(6,0))for g in (135.,137.42)for s in [0,1]]
    with ProcessPoolExecutor(5) as ex:rows=list(ex.map(pathscore,jobs,chunksize=1))
    save('v8_paths16',rows)
    print(Counter((int(row['t']),row['error'][0]['reason'] if row['error']else '-')for row in rows))
    for row in sorted(rows,key=lambda r:(r['t'], -len(r['dead']),r['k']),reverse=True)[:2]:print(row)
