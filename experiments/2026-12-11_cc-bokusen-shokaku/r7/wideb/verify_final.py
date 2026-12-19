"""Fresh seeds for a 7-operator endgame, with ordinary replay verification."""
from final_wave import chart, HERE, json, ProcessPoolExecutor, Counter
from wait_stone import simulate
from itertools import repeat

if __name__=='__main__':
    plan=chart((259,265.3,(5,0),255,248.06,0))
    (HERE/'wave_plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),'utf8')
    with ProcessPoolExecutor(9) as pool:
        rows=list(pool.map(simulate,range(392,456),repeat(9),repeat(plan)))
    print(Counter(r['outcome'] for r in rows),Counter(r['leak'][0]['id'] for r in rows if r['leak']),
          [sum(r['end']>=t for r in rows) for t in (200,215,220,240,260,280,300)],max(r['kills'] for r in rows),max(r['end'] for r in rows))
    (HERE/'wave_verified.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
