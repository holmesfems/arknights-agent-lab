"""Recheck a frozen candidate on fresh random streams and save the ordinary replay."""
from wait_stone import WaitStone, Model, HERE, json, ProcessPoolExecutor, simulate, Counter
from itertools import repeat

def verify(name,start,count):
    plan=json.loads((HERE/(name+'.json')).read_text('utf8'))
    reference=WaitStone(dict(plan,seed=136))
    reference.interval_f=9
    r=reference.run(500)
    print('training',r['outcome'],reference.t,reference.kills,reference.life,reference.errors,flush=True)
    if r['outcome']=='VICTORY':
        fixed=dict(plan,seed=136,events=reference.accepted)
        test=Model(fixed)
        assert test.run(500)['outcome']=='VICTORY' and test.t==reference.t and not test.errors
        (HERE/(name+'_136.json')).write_text(json.dumps(fixed,ensure_ascii=False,indent=2),'utf8')
    with ProcessPoolExecutor(10) as pool:
        rows=list(pool.map(simulate,range(start,start+count),repeat(9),repeat(plan)))
    print(Counter(r['outcome'] for r in rows),Counter(r['leak'][0]['id'] for r in rows if r['leak']),
          [sum(r['end']>=t for r in rows) for t in (200,215,220,240,260,280,300,320,340)],max(r['kills'] for r in rows),max(r['end'] for r in rows))
    (HERE/(name+'_verified.json')).write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')

if __name__=='__main__':
    verify('first_clear',456,96)
