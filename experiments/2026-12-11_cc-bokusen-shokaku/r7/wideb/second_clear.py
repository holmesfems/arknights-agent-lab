"""Reproduce the second independent training win, then assess a frozen schedule."""
from hold_panel import chart
from wait_stone import WaitStone, Model, HERE, json
from verify_clear import verify

def plan(shift=.2,last=237.55,stone=315):
    p=chart((shift,last,248.06))
    return dict(p,events=[dict(e,t=stone) if e['t']==308.3 else e for e in p['events']])

def save(p,seed,name):
    b=WaitStone(dict(p,seed=seed))
    b.interval_f=9
    assert b.run(500)['outcome']=='VICTORY'
    fixed=dict(p,seed=seed,events=b.accepted)
    c=Model(fixed)
    assert c.run(500)['outcome']=='VICTORY' and c.t==b.t and not c.errors
    print(seed,c.t,c.kills,c.life,[(i,e['hidden']) for i,e in c.enemies.items()],flush=True)
    for suffix,data in [('',p),('_'+str(seed),fixed)]:
        (HERE/(name+suffix+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')

if __name__=='__main__':
    save(plan(),459,'second_clear')
    verify('second_clear',608,96)
