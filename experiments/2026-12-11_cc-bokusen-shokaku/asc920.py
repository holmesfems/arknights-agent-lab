"""Measure the observed opening only, no timeline beyond its last command."""
from wall920 import *
from collections import Counter

def opening():
    p=wall()
    p['events']=p['events'][:12]+[
        ret(21.6,M),dep(21.8,KAL,4,1),ret(24.3,CLOSURE),dep(24.4,MANTRA,6,2),
        skill(29.9,MANTRA),skill(33.4,INES,2),dev(33.9,'Cat',9,3),ret(40,INES),dep(40.2,ASC,3,1),skill(40.35,KAL),skill(45.4,ASC,2)]
    return p
def once(i):
    b=trial(opening(),seed=i,end=500)
    return dict(seed=i,t=b.t,kills=b.kills,life=b.life,errors=b.errors,leaks=b.leaks,deaths=b.deaths)
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    Path('asc920.json').write_text(json.dumps(opening(),ensure_ascii=False,indent=2),encoding='utf8')
    with ProcessPoolExecutor(max_workers=4) as pool:
        runs=list(pool.map(once,range(100)))
    print(Counter((x['kills'],x['life'],x['t']) for x in runs))
    Path('asc920-runs.json').write_text(json.dumps(runs,ensure_ascii=False,indent=1),encoding='utf8')

