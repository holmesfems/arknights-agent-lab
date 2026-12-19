"""Paired sensitivity of nerve burst and Mantra overflow assumptions."""
from wait_stone import WaitStone, HERE, json, ProcessPoolExecutor
from run50 import Run50, squad
from utility import thirteen, seven
from itertools import product
from statistics import mean
from math import dist

class Rules:
    def paralyze(self,e,count):
        if self.split and count==3:
            for _ in range(3):
                super().paralyze(e,1)
        else:
            super().paralyze(e,count)

    def cast(self,u):
        super().cast(u)
        if self.splash and u['name']=='トラゴーディア' and u['p']['cage']:
            targets=[e for e in self.targets(u) if e['burst']>0]
            for source in targets:
                for e in list(self.visible()):
                    if e is not source and dist(e['pos'],source['pos'])<=self.cfg['nerve_splash']:
                        self.nerve(e,u['atk']*u['p']['element_near'],u)

class Large(Rules,Run50): pass
class Small(Rules,WaitStone): pass

def run(task):
    label,seed,split,splash,radius=task
    if label=='cycle':
        p=json.loads((HERE/'cycle.json').read_text('utf8'))
    elif label=='R50':
        p=squad.inputs()
    elif label.startswith('S'):
        p=thirteen(int(label[1:]))[0]
    else:
        p=seven(int(label[1:]))[0]
    b=(Small if label in ('cycle','A18') else Large)(dict(p,seed=seed))
    b.interval_f=9
    b.split,b.splash,b.cfg['nerve_splash']=split,splash,radius
    r=b.run(360)
    return dict(label=label,seed=seed,split=split,splash=splash,radius=radius,
                outcome=r['outcome'],t=b.t,kills=b.kills,leaks=b.leaks,errors=b.errors)

if __name__=='__main__':
    specs=list(product([False,True],[False,True],[1.6,1.3]))
    tasks=[(name,s,*opts) for opts in specs for name,s in
           [('R50',0),('S17',16),('S27',16),('A18',0)]+[('cycle',s) for s in range(136,144)]]
    with ProcessPoolExecutor(8) as pool:
        rows=list(pool.map(run,tasks))
    for i,spec in enumerate(specs):
        group=rows[i*12:i*12+12]
        print(spec,[(r['kills'],round(r['t'],1)) for r in group[:4]],round(mean(r['t'] for r in group[4:]),1),max(r['kills'] for r in group[4:]))
    (HERE/'burst_panel.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
