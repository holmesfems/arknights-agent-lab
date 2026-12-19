"""Pre-existing nerve vs a new application during S3. Offline sensitivity only."""
from tick import TickProbe, detail, OUT, r6
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from statistics import mean

class Preload(TickProbe):
    start_on_cast=False
    def cast(self,u):
        super().cast(u)
        if self.start_on_cast and u['name']==r6.TRAG and u['p'].get('element_tick'):
            for e in self.visible():
                if (e['nerve']>0 and not e['mark'] and not e['burst']
                        and self.in_range(e,u)):
                    e['mark']=self.t+self.first_tick_f/30-1e-7
                    e['dot']=u['atk']*u['p']['element_tick']
                    self.record('preload',id=e['id'],due=e['mark'])

def trial(path):
    p=r6.read(path)
    t=max(a['t'] for a in p['events'] if a['op']=='skill' and a['name']==r6.TRAG)
    out=[]
    for f,cast,cancel in product([2,3],(False,True),(True,False)):
        b=Preload(p)
        b.first_tick_f=f
        b.start_on_cast=cast
        b.cfg['retaliate_cancel']=cancel
        row=detail(b)
        names={x['id']:x['name'] for x in b.log if x['event']=='spawn'}
        upper=[x for x in b.log if x['event'] in ('nerve','burst','cancel','preload')
               and t-1.6<x['t']<t+2.6 and names.get(x['id'])=='抜山']
        out.append(dict(f=f,cast=cast,cancel=cancel,upper=upper,**row))
    # Local counterfactual only, change no production combat rule.
    b=Preload(p)
    b.first_tick_f=2
    b.run(119.55,pause=t-.7)
    b.cfg['retaliate_cancel']=False
    b.run(119.55,pause=t+.5)
    b.cfg['retaliate_cancel']=True
    row=detail(b)
    cancels=[x['t'] for x in b.log if x['event']=='cancel' and t-.7<=x['t']<t+.5]
    out.append(dict(f=2,cast=False,cancel='local exclusion',interrupts=cancels,**row))
    return path.stem,out

if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=4) as pool:
        data=dict(pool.map(trial,sorted((OUT/'observed').glob('G3A??.json'))))
    r6.save(OUT/'preload.json',data,True)
    obs=r6.read(OUT/'tick_frames.json')
    for rows in zip(*data.values()):
        a=rows[0]
        errors=[abs(r['first']-obs[n]['gauges'][0]) for n,r in zip(data,rows) if r.get('first')]
        print(a['f'],a['cast'],a['cancel'],[r.get('first') for r in rows],
              round(mean(errors),3) if errors else None,sum(bool(r.get('fish')) for r in rows))
