"""Survival and DP from t123 to the fifth stamp for the two observed timing branches."""
from mid15 import *
def job(v):
    late,kt,bs,cat,m,r,seed=v
    class Variant(Coins):radius_coin=r
    p=(run14 if late else rotation)(kt2=kt,bagcast=bs,cat3=cat,m2=m,a2=m+.63,knife4=None,kt3=kt+64,cat4=172.35)
    b=sim15(p,seed,end=190,model=Variant)
    dead={e['name']:round(e['t'],2) for e in b.deaths}
    birds=[l['id'] for l in b.log if l['event']=='kill' and l['id'] in (20,21,23)]
    live=[n for n in (TRAG,E,ASC,KAL) if n in b.units]
    return dict(v=v,t=round(b.t,2),k=b.kills,dp=b.dp,birds=birds,
      lost=dead,live=live,error=b.errors[:1],leak=b.leaks[:1])
if __name__=='__main__':
    jobs=[(late,kt,bs,124.1,m,rad,0)for late in [True,False] for kt in [104.79,105.42,106.04,106.48]for bs in [127.75,129.1]for m in [128.15,128.85,130.1] for rad in [3.75,3.5]]
    with ProcessPoolExecutor(5)as pool: rows=list(pool.map(job,jobs,chunksize=2))
    save('v8_sweep15',rows)
    print(Counter((int(row['t']),row['error'][0]['reason'] if row['error']else '-')for row in rows))
    for row in sorted(rows,key=lambda r:(r['t'],len(r['live']),r['k']),reverse=True)[:3]:print(row)
