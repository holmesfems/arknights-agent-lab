"""Run 50 sensitivity only. Reuse the engine's windup queue and launch identity."""
from block_order import Probe,squad,r6,DEST,ProcessPoolExecutor,product
from run50 import SEEDS


class Split(Probe):
    mode='deployment'
    def attack(self,u):
        before=len(self.windups)
        start=len(self.log)
        super().attack(u)
        if u['name']!=squad.HOS or not u['active'] or self.timing is None or u['p'].get('hits')!=2:
            return
        delay,gap=self.timing
        for j in range(before,len(self.windups)):
            launch,shot=self.windups[j]
            due,unit,p,atk,targets=shot
            assert p['hits']==2 and unit is u
            self.windups[j]=(launch,(self.t+delay/30,unit,p,atk,targets))
        for x in self.log[start:]:
            if x['event']=='attack' and x['name']==squad.HOS:
                x['impact']=self.t+delay/30
                x['second']=self.t+(delay+gap)/30

    def land(self):
        # Keep original profile identity through launch. Only split committed hits.
        if self.timing is not None:
            for j,(due,u,p,atk,targets) in enumerate(list(self.pending)):
                if u['name']==squad.HOS and p.get('hits')==2:
                    one=dict(p,hits=1)
                    self.pending[j]=(due,u,one,atk,targets)
                    self.pending.append((due+self.timing[1]/30,u,one,atk,targets))
        return super().land()

def run(task):
    timing,mode,seed=task
    b=Split(dict(squad.inputs(),seed=seed))
    b.timing,b.mode=timing,mode
    if timing:
        assert b.cfg['ally_windup']*30<timing[0]
    b.run(330,pause=136)
    events=[x for x in b.log if 104<=x['t']<=109.5 and (
        x.get('target') in (14,15) or x.get('id') in (14,15,19)
        or (x['event']=='attack' and x['name'] in (squad.HOS,squad.TRAG,squad.SUZU,squad.MANTRA)))]
    kills=[(x['id'],x['source'],x['t']) for x in b.log if x['event']=='kill' and x['id'] in (14,15)]
    return dict(timing=timing,mode=mode,seed=seed,kills=kills,
                caught=next((x['t'] for x in b.log if x['event']=='block' and x['id']==19),None),
                leak=b.leaks[:1],errors=b.errors[:1],stop=b.t,
                events=events if seed==0 and mode=='deployment' else [])

if __name__=='__main__':
    cases=[None,(15,3),(25,0),(25,3),(26,3)]
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(run,product(cases,('deployment','floor'),SEEDS)))
    for timing in cases:
        for mode in ('deployment','floor'):
            a=[x for x in rows if x['timing']==timing and x['mode']==mode]
            print(timing,mode,a[0]['kills'],sum(x['caught']!=None for x in a),sum(x['stop']>135.9 for x in a))
    r6.save(DEST/'upper_hits.json',rows,True)
