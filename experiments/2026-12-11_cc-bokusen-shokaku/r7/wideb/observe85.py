"""Reconstruct A85 from the input log and local gauge. No action after the stone."""
from single_gate import *
from six import align_ready,rows,recorded_actions

def observed():
    obs,changes=align_ready(rows(85))
    a=recorded_actions(obs)
    by_id={x['id']:x for x in obs}
    correction=by_id['ines_gate']['gauge_s']-by_id['after_decoy']['game_t']
    assert a[42]['op']=='retreat' and abs(correction)<.1
    a[42]['t']=round(a[42]['t']+correction,3)
    return a

def predict(seed):
    a=observed()
    b=setup(a,seed)
    assert b.run(500,pause=139)==b
    b=branch(b,21,False)
    assert b.run(500,pause=147)==b
    c=trial(b,a[41]['t'],a[42]['t'],3.97,.6,0,.18,1.13,resume=True)
    c.shape='tile'
    c.run(500,pause=160.6)
    if c.errors:return [seed,c.kills,c.t,c.errors[0]['reason'],[]]
    kills=c.kills
    c.run(500,pause=180)
    return [seed,kills,round(c.t,3),c.leaks[0]['id'] if c.leaks else 'ok',
            [[round(r['t'],3),r['pos']] for r in c.log if r['event']=='stone' and r['t']>160]]

if __name__=='__main__':
    print(observed()[41:])
    with ProcessPoolExecutor(4) as pool:
        data=list(pool.map(predict,range(3100,3164)))
    (HERE/'observe85.json').write_text(json.dumps(data,ensure_ascii=False),'utf8')
    print(Counter((x[1],x[3]) for x in data),sorted(data,key=lambda x:x[2])[:3])
