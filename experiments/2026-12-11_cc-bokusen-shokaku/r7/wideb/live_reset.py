"""Test whether S2 inherits the current basic-attack cooldown on saved inputs."""
from live_compare import *
from dp_panel import Model,ProcessPoolExecutor
class Carry(Model):
    def cast(self,u):
        if u['name']!='イネス':return super().cast(u)
        old=u['next']
        super().cast(u)
        u['next']=max(self.t,old)
def job(k):
    from ines_dp import seven
    if k<57:
        p,obs=seven(k)
        last={x['t']:x['dp'] for x in obs if x.get('dp') is not None}
    else:
        obs=rows(k)
        a=[x for x in obs if x['op'] not in ('run','until')]
        p=dict(T,events=[dict(e,t=x['game_t']) for e,x in zip(T['events'],a)])
        last={x['game_t']:x['cost'] for x in obs}
    results=[]
    for cls in [Model,Carry]:
        b=cls(dict(p,seed=0,model=dict(ines_s2_dp='launch',ines_s2_windup_f=9)))
        b.run(max(last)+.05,samples=sorted(last))
        results.append((b.t,[(x['t'],x['dp']-last[x['t']]) for x in b.frames if x['t'] in last and x['t']<b.t]))
    n=min(len(x[1]) for x in results)
    return k,n,[(round(t,2),sum(abs(d) for _,d in z[:n])) for t,z in results]
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=list(pool.map(job,[14,15,16,18,19,20,35,53,54,55,56,57,58]))
    (HERE/'live_reset.json').write_text(json.dumps(data),'utf8')
    print(data)
