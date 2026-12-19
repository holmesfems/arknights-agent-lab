"""Factorial sensitivity for the early HP budget. No change to default damage."""
from air_probe import Trial,thirteen,OUT,r6,product,DATA
from battle import INES,RULES

class AirHP(Trial):
    scale=1
    resolving=False
    def land(self):
        self.resolving=True
        try:
            return super().land()
        finally:
            self.resolving=False

    def hit(self,n,e,atk,kind,ignore=0):
        # During this opening only S3 normal attacks are resolved in land().
        # The recall strike is a separate direct hit. Preserve the debuff.
        if self.resolving and n==INES and self.load[n]==3 and n in self.units:
            base=self.units[n]['atk']
            atk=base+(atk-base)*self.scale
        return super().hit(n,e,atk,kind,ignore)

    def jump(self,e,m):
        start=len(self.pending)
        super().jump(e,m)
        pair=self.pending[start:]
        if len(pair)==2:
            self.record('chain_pair',origin=e['id'],dst=pair[1][-1][0]['id'])

def budget(task):
    k,seed,scale,reach=task
    p=thirteen(k)[0]
    b=AirHP(dict(p,seed=seed,model=dict(p.get('model',{}),enemy_contact='base',air_margin=.02,
                air_windup_f=39,reach=reach,recall_chain=False)))
    b.mode='deployment'
    b.fish_cost=2
    b.scale=scale
    b.run(330,pause=42)
    hits=[x for x in b.log if x['event']=='hit' and x['target']==1]
    def hp(t):
        return next((x['hp'] for x in reversed(hits) if x['t']<=t),12000)
    return dict(k=k,seed=seed,scale=scale,reach=reach,hp=[hp(t) for t in (19.1,26,28.5)],
        hits=hits,pairs=[x for x in b.log if x['event']=='chain_pair' and 27<=x['t']<30],
        kills=[(x['id'],x['t']) for x in b.log if x['event']=='kill' and x['id']<len(DATA['spawns'])][2:6])
if __name__=='__main__':
    rows=[budget(task) for task in product((17,27),(0,1),(1,RULES['ally_atk_factor']),(.1,.3))]
    r6.save(OUT/'air_hp.json',rows,True)
    for r in rows[:8]:print(r['seed'],r['scale'],r['reach'],r['hp'],r['kills'][0],[(x['origin'],x['dst']) for x in r['pairs']])
