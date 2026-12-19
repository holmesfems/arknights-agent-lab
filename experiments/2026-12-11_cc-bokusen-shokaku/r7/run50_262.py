"""Offline Run 50 sensitivity. IDs only used when reading the trace."""
from run50_mid import Retry,squad,DEST,r6,ProcessPoolExecutor,product,Counter

class Probe(Retry):
    minimum=0
    def attack(self,u):
        before=len(self.log)
        super().attack(u)
        if any(x['event']=='attack' for x in self.log[before:]):
            if u['name']==squad.TRAG and 181<self.t<182:
                self.order=[(i,self.enemies[i]['name'],self.enemies[i]['remaining']) for i in (31,34)]
            if u['name']=='斬業ホシグマ' and 187<self.t<187.5:
                e=self.enemies[36]
                self.check=dict(t=self.t,position=e['pos'],in_range=self.in_range(e,u),
                                targets=next(x['targets'] for x in self.log[before:] if x['event']=='attack'),
                                remaining={i:self.enemies[i]['remaining'] for i in (30,36)})
    def hostile(self,e):
        before=e['coins']
        super().hostile(e)
        if e['coins']<before and self.minimum:
            e['stop']=max(e['stop'],self.t+self.minimum/30)

def trial(task):
    early,late,retry,hold=task
    b=Probe(dict(squad.inputs(),seed=50002,model=dict(coin_interval=early/30)))
    b.mode='floor'
    b.fish_cost=2
    b.order=b.check=None
    b.minimum=hold
    b.base_retry=retry
    # Switch between waves to isolate the first volley. No attacks pending.
    b.run(330,pause=180)
    assert not b.coins_in_flight and not any(e['coins'] for e in b.enemies.values())
    b.cfg['coin_interval']=late/30
    res=b.run(330)
    log=b.log
    def events(k):
        return [x for x in log if x['event']==k]
    aim=next(x for x in events('attack') if x['name']==squad.TRAG and x['t']>=181)
    kills={x['id']:x for x in events('kill')}
    damage=Counter()
    for x in events('hit'):
        if x['target']==37:
            damage[x['source']]+=x['amount']
    return dict(early=early,late=late,retry=retry,min_hold=hold,order=b.order,range_check=b.check,target=aim['targets'],
                first=sorted(set(x['t'] for x in events('coin') if x['t']<180)),
                kills=[kills.get(i) for i in (31,36,37)],
                blocks=[x for x in events('block') if x['id']==37],
                bursts=[x for x in events('burst') if x['id']==37],
                cage=[x for x in events('hit') if x['source']==37],
                damage={k:round(v,2) for k,v in damage.items()},
                misses=sum(244<x['t']<251 for x in events('coin_miss')),
                outcome=res['outcome'],stop=b.t,done=b.done,killed=b.kills,life=b.life,errors=b.errors,leaks=b.leaks)

if __name__=='__main__':
    tasks=list(product((52,53,60),(52,53,60),(False,True),(0,)))
    tasks+=list(product((52,53),(52,53),(False,True),(38,39,40,41,42,43,44,45,46,47,48,49,50)))
    tasks=[x for x in tasks if not x[-1] or x[0]==x[1]]
    with ProcessPoolExecutor(max_workers=4) as p:
        rows=list(p.map(trial,tasks))
    assert all(x['misses']==4 and not x['errors'] for x in rows)
    for x in rows:
        if x['outcome']=='VICTORY':
            assert (x['done'],x['killed'],x['life'],x['leaks'])==(71,57,1,[])
    r6.save(DEST/'leak262.json',rows,True)
    for t,x in zip(tasks,rows):
        if t[-1] not in (44,45): continue
        print(t,x['target'],x['blocks'][0]['t'],x['misses'],x['stop'],x['outcome'],[y['id'] for y in x['leaks']])

