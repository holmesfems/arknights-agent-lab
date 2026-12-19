"""First flying wave and DP sensitivity. Run in this directory, one process per worker."""
from kal8 import *
def outcome(args):
    cat,ms,ines,kt=args
    p=trial(kt=kt,cat=cat,ms=ms,ios=ines)
    b=med(p,end=51.46)
    air=[i for i in range(3) if i in b.enemies and b.enemies[i]['hp']>0]
    airhits=Counter(i for l in b.log if l['event']=='cat_pulse'for i in l['targets'])
    cast=next((l for l in b.log if l['event']=='trigger_cat'),{})
    return dict(x=args,t=b.t,k=b.kills,dp=b.dp,alive=air,aa=[airhits[i]for i in range(3)],
                hp=[round(b.enemies[i]['hp']) if i in b.enemies else 0 for i in range(3)],
                follow=cast.get('targets'),burst=cast.get('t'),errors=b.errors,deaths=b.deaths,
                hits=[l['id']for l in b.log if l['event']=='kill' and l['id']<57])
if __name__=='__main__':
    jobs=[(c,m,i,32.27)for c in (32.75,32.97,33.1,33.23,33.43,33.65,33.83,34.15,34.33,34.6)
          for m in (35.8,36.03,36.27,36.68,36.96,37.1,37.36,37.77,38.12,38.37,38.64)
          for i in (36.6,37.23,37.6,38.07,38.55,38.92,39.4,40.0,40.52) if i-m>.14]
    with ProcessPoolExecutor(7) as pool:rows=list(pool.map(outcome,jobs,chunksize=5))
    save('kal8_scan',rows)
    print('simulated',len(rows))
    valid=[r for r in rows if not r['errors'] and not r['deaths'] and not r['alive'] and r['t']>=51.45]
    print('no survivors from first three flyers',len(valid),Counter(r['k'] for r in valid))
    print('totals by placement',Counter(r['x'][0]for r in valid))
    print([(r['x'],r['k'],r['dp'])for r in sorted(valid,key=lambda r:(r['k'],r['dp']),reverse=True)[:10]])
