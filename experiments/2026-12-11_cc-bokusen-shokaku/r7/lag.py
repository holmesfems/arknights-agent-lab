"""Optional post-READY lag experiment. No early skill acceptance."""
from model import Model,OUT,r6,json,sys
from collections import Counter
from align import archive

class LagModel(Model):
    def __init__(self,*args,delays=None,**kwargs):
        super().__init__(*args,**kwargs)
        self.delays=dict(delays or {})
        if any(type(f) is not int or f<0 for f in self.delays.values()):
            raise ValueError('delays must be nonnegative frames')
        self.waiting_casts={}
        self.manual=False

    @property
    def cast_deadlines(self):
        return super().cast_deadlines+[v[0] for v in self.waiting_casts.values()]

    def action(self,a):
        self.manual=a['op']=='skill'
        try:
            super().action(a)
        finally:
            self.manual=False

    def cast(self,u):
        n=u['name']
        frames=self.delays.get((n,self.load.get(n)),0)
        if not frames or not self.manual:
            return super().cast(u)
        if n in self.waiting_casts:
            raise ValueError('skill pending')
        at=round(self.t+frames/30,7)
        self.waiting_casts[n]=(at,u)
        self.record('accepted',name=n,due=at,sp=u['sp'])

    def remove(self,n,why):
        self.waiting_casts.pop(n,None)
        return super().remove(n,why)

    def advance(self,dt):
        super().advance(dt)
        for n,(at,u) in list(self.waiting_casts.items()):
            if self.t+1e-8>=at:
                del self.waiting_casts[n]
                if self.units.get(n) is u and self.t>=u['stun']:
                    super().cast(u)
                else:
                    self.record('cast_interrupted',name=n)

C={('クロージャ',2):10}
M={('マントラ',3):10}
I={('イネス',2):5}
CONFIGS={'field':{},'closure':C,'ines':I,'mantra':M,'all':C|M|I,'short':C|{('マントラ',3):9,('イネス',2):4}}

def trial(n):
    p=r6.read(OUT/'observed'/(n+'.json'))
    _,l=archive(n)
    assert l['parts']==r6.read(OUT/'observed'/(n+'.audit.json'))['sources']
    times={e['t'] for e in p['events']} | {o['t'] for o in l['stream'] if 'event' in o}
    obs=[o for o in l['stream'] if o['status']=='sample' and o['t']<96 and o['t'] not in times
         and o['dp'] is not None and o['kills'] is not None]
    results={}
    for key,delays in CONFIGS.items():
        b=LagModel(p,delays=delays)
        r=b.run(175,[o['t'] for o in obs]+[117.27,119.44,140.12])
        frames={f['t']:f for f in r['frames']}
        pairs=[(o,frames[o['t']]) for o in obs if o['t'] in frames]
        results[key]=dict(through=b.t,outcome=r['outcome'],error=b.errors[:1],leak=b.leaks[:1],
                          dp=[(o['id'],o['t'],o['dp'],f['dp'],o['kills'],f['kills']) for o,f in pairs],
                          samples=[(t,frames[t]['dp'],frames[t]['kills'],frames[t]['units'].get('彷徨の檻@6,3',{}).get('hp'))
                                   for t in (117.27,119.44,140.12) if t in frames])
    return results

if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    names=[p.stem for p in sorted((OUT/'observed').glob('G3A??.json'))]
    with ProcessPoolExecutor(max_workers=3) as pool:
        out=dict(zip(names,pool.map(trial,names)))
    (OUT/'lag.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n','utf8')
    for k in CONFIGS:
        rows=[v[k] for v in out.values()]
        data=[d for r in rows for d in r['dp']]
        print(k,[round(r['through'],2) for r in rows],len(data),sum(o==m for _,_,o,m,_,_ in data),
              sum(abs(o-m) for _,_,o,m,_,_ in data),sum(h==j for _,_,_,_,h,j in data))

