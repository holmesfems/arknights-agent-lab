"""Offline 870 seven, standard g28 direct-contact3, 30 Hz."""
import sys,json
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'g28'))
import replay
from motion.modes import configure
replay.install()
class Sim(replay.PeriodicBattle):pass
configure(Sim,'direct-contact3')
def read(name):
    p=json.loads((HERE/(name+'.json')).read_text('utf8'))
    if isinstance(p,dict):p.pop('model',None)
    return p
def save(name,p):
    (HERE/(name+'.json')).write_text(json.dumps(p,ensure_ascii=False,indent=2),'utf8')
P=read('current119')
def run(p,t=500):
    b=Sim(p,False)
    b.run(t,[],30)
    return b
def result(b):
    return [round(b.t,3),b.kills,b.errors[0]['reason'] if b.errors else b.leaks[0]['id'] if b.leaks else 'win' if b.victory() else 'ok',[(x['name'],round(x['t'],2)) for x in b.deaths if x['name'] in P['loadout']],b.dp]
def single(job):
    name,s=job
    return [s]+result(run(dict(read(name),seed=s)))
if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        for name in sys.argv[3:]:
            rows=list(pool.map(single,[(name,i) for i in range(int(sys.argv[1]),int(sys.argv[2]))]))
            print(name,Counter(x[3] for x in rows),sorted(rows,key=lambda x:-x[1])[:3],flush=True)
            save(name+'_check'+sys.argv[1],rows)

