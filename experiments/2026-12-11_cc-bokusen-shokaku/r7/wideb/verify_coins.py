"""Re-run chosen charts from the opening and compare to fixed action replay."""
from wait_stone import simulate, HERE, json, ProcessPoolExecutor, Counter
from coins import chart
from cover import chart as cover
from itertools import repeat

if __name__=='__main__':
    plans={
        'coins':chart((192,200,(2,1,2,0,3,2,3))),
        'cover':cover((191,202,(6,0),188,190,0)),
        'guard':cover((189.2,200,(6,1),188,192,0)),
    }
    with ProcessPoolExecutor(9) as pool:
        for name,plan in plans.items():
            rows=list(pool.map(simulate,range(208,272),repeat(9),repeat(plan)))
            print(name,Counter(r['outcome'] for r in rows),Counter(r['leak'][0]['id'] for r in rows if r['leak']),
                  [sum(r['end']>=t for r in rows) for t in (200,215,220)],max(r['kills'] for r in rows),max(r['end'] for r in rows),flush=True)
            (HERE/(name+'_plan.json')).write_text(json.dumps(plan,ensure_ascii=False,indent=2),'utf8')
            (HERE/(name+'_verified.json')).write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
