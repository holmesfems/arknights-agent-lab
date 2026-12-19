"""Estimate recovery phase from a single paused screenshot, then forecast without HUD updates."""
from live_gauge import *
def replay(k,anchor=True):
    obs,adjustments=align_ready(rows(k))
    actions=recorded_actions(obs)
    b=start(dict(T,events=actions),1791,'launch')
    r=next(x for x in obs if x['id']=='to_cut2')
    t=r['game_t']
    if b.run(500,pause=t+.001)!=b:
        raise ValueError(b.errors)
    before=b.rec.phase
    if anchor:
        measured=json.loads((HERE/f'live_gauge_{k}.json').read_text('utf8'))
        g=next(x for x in measured if x[0]=='to_cut2')
        if g[1]!=t or not 0<=g[4]<800 or r['cost']!=b.dp:
            raise ValueError(('incompatible observation',g,b.dp))
        b.rec.phase=g[4]
    chosen=b.rec.phase
    last={x['game_t']:x for x in obs if x['game_t']>t}
    samples=[]
    for when,x in last.items():
        if b.run(500,pause=when+.001)!=b:break
        samples.append([x['id'],when,x['cost'],b.dp,x['enemies'][0],b.kills])
    return dict(run=k,anchor=t,prior=before,phase=chosen,adjustments=adjustments,
                errors=b.errors,leaks=b.leaks,deaths=b.deaths,samples=samples)
if __name__=='__main__':
    for k in map(int,sys.argv[1:]):
        data=[replay(k,x) for x in (False,True)]
        for a in data:
            print(k,a['phase'],a['errors'][:1],a['samples'][-1:],[(x[0],x[2],x[3]) for x in a['samples'] if x[2]!=x[3]])
        (HERE/f'live_anchor_{k}.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
