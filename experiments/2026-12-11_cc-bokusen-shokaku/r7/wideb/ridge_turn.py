"""Sensitivity of the right-hand route to ridge destruction near the 140s stamp."""
from six import HERE, setup, rows, recorded_actions, align_ready, json, chart

def branch(base, windup, finish):
    b=base.fork(base.plan)
    b.enemy_windup_f=dict(b.enemy_windup_f,抜山=windup)
    b.stage.cfg=dict(b.stage.cfg,finish_step=finish)
    return b

def check(actions, seed=1791, phase=461):
    b=setup(actions, seed, phase)
    if b.run(500,pause=139)!=b:
        raise ValueError((b.t,b.errors,b.leaks))
    out=[]
    for f,finish in [(9,True),(9,False),(21,True),(21,False),(24,False),(33,False)]:
        c=branch(b,f,finish)
        points=[]
        for t in [140,142,146,149,152,160]:
            if c.run(500,pause=t)!=c:break
            e=c.enemies.get(26)
            points.append([t,*[round(x,2) for x in e['pos']]] if e else [t,None])
        hits=[r['t'] for r in c.stage.events if r['op']=='wall_removed' and r['pos']==(6,0)]
        out.append(dict(windup=f,finish_step=finish,removed=hits,fish26=points,leaks=c.leaks,errors=c.errors))
    return out

if __name__=='__main__':
    import sys
    for k in map(int,sys.argv[1:]):
        actions=recorded_actions(align_ready(rows(k))[0])
        # The HUD shows a charged skill, while the logged selection time
        # can precede the SP tick by less than one frame.
        gap=actions[26]['t']-actions[23]['t']
        if 9-1/30 <= gap < 9:
            print(k,'align Mantra to 9s from deployment')
            actions[26]['t']=round(actions[23]['t']+9,3)
        data=check(actions)
        (HERE/f'ridge_turn_{k}.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
        for d in data:
            print(k,d['windup'],d['finish_step'],d['removed'],d['fish26'][2:4],d['leaks'],d['errors'])
