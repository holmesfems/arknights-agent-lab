"""39810040170. Adapted 13 person opening, game seconds, JP costs."""
from resume920 import *
def sweep8(ash=2,mt=17,tr=8.65,k=23,cat=34,ix=7):
    p=wall()
    p['loadout'][E]=2
    e=p['events']
    e[7]['pos']=[ash,0]
    e[4]['pos']=[ix,4]
    e[11]['t']=tr
    e[12]['t']=tr+3.1
    p['events']=sorted(e[:13]+[dev(16.9,'Highland',4,3),ret(mt,M),dep(k,KAL,4,1),
        ret(25,CLOSURE),dep(25.2,MANTRA,6,2),dev(cat,'Cat',9,3),skill(35,MANTRA),
        skill(37,INES,2),skill(38,KAL),ret(42,INES),dep(42.2,ASC,6,1,'left'),skill(47.5,ASC,2)],key=lambda z:z['t'])
    return p
def report(p):
    b=run13(p)
    print(b.t,b.errors,b.kills,b.deaths,b.leaks)
    print([(v['action']['t'],v['before']['dp'],v['after']['dp'])for v in b.actions])
    print([l for l in b.log if l.get('target')==ASH][:4])

def adapted():
    p=sweep8(3)
    p['events']=p['events'][:13]+[ret(19.1,M),dev(19.4,'Highland',4,3),ret(27,CLOSURE),
        dep(27.2,MANTRA,6,2),skill(32.4,MANTRA),skill(33.4,INES,2),dep(35.7,KAL,4,1),
        dev(38.5,'Cat',9,3),ret(47.4,INES),dep(47.6,ASC,6,1,'left'),skill(48,KAL),skill(52.8,ASC,2)]
    return p
def once(i):
    b=run13(adapted(),i)
    return dict(seed=i,t=b.t,k=b.kills,n=len(b.actions),err=b.errors,leak=b.leaks,deaths=b.deaths,prices=b.prices)
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    Path('sweep8_plan.json').write_text(json.dumps(adapted(),ensure_ascii=False,indent=2),encoding='utf8')
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(once,range(8000,8100),chunksize=3))
    print(Counter((r['n'],r['k'],r['t'])for r in rows))
    Path('sweep8_results.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
