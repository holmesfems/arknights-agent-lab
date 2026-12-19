"""Triage anchor options under corrected block logic, then deploy Ethan."""
from anchor920 import *
def extend(key):
    x,t,tile,wait=key
    p=shift(x)
    p['events']+=[ret(t,TRAG),dep(t+.3,E,*tile),skill(t+21.6+wait,E,2)]
    return p
def test(row):
    key,i=row
    b=run13(extend(key),i)
    return outcome(b)
def best(rows):
    def score(row):
        cases=row['scores']
        return sum((s['t']+s['k']*5-s['air']/2000 if not s['errors'] else -1000) for s in cases)/len(cases)
    return sorted(rows,key=score,reverse=True)
def stage(pool,keys,seeds,func,fn):
    results=list(pool.map(func,itertools.product(keys,seeds),chunksize=3))
    rows=[dict(key=k,scores=results[j:j+len(seeds)]) for j,k in zip(range(0,len(results),len(seeds)),keys)]
    rows=best(rows)
    Path(fn+'.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
    print(fn,len(rows),sum(not s['errors'] for s in results),rows[0]['key'],Counter((s['k'],s['t']) for s in rows[0]['scores']).most_common(3),flush=True)
    return rows
if __name__=='__main__':
    initial=best(json.loads(Path('search_anchors.json').read_text(encoding='utf8')))
    keys=[d['key'] for d in initial[:60]]
    with ProcessPoolExecutor(max_workers=6) as pool:
        stage1=stage(pool,keys,[0,1],measure,'anchor_fixed')
        tiles=[(3,1,'right'),(4,2,'up'),(4,3,'up'),(5,0,'right'),(6,1,'up'),(3,3,'up'),(3,2,'up')]
        proposals=[]
        for r in stage1[:7]:
            x=r['key']
            for t,tile,wait in itertools.product((80,85,89),tiles,(0,3)):
                if tile[:2]!=tuple(x[4][:2]):proposals.append((x,t,tile,wait))
        stage2=stage(pool,proposals,[0],test,'ethan_screen')
        stage3=stage(pool,[r['key']for r in stage2[:10]],range(1,9),test,'ethan_select')
        stage(pool,[stage3[0]['key']],range(1000,1100),test,'ethan_validation')
