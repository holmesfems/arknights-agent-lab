from wait_stone import simulate, HERE, json, ProcessPoolExecutor
from itertools import repeat
from collections import Counter


if __name__=='__main__':
    plan=json.loads((HERE/'cycle.json').read_text('utf8'))
    panel=json.loads((HERE/'cycle_results.json').read_text('utf8'))['check'][0][2]
    with ProcessPoolExecutor(8) as pool:
        rows=list(pool.map(simulate,range(136,200),repeat(9),repeat(plan)))
    for r, (end,kills,_,why) in zip(rows,panel,strict=True):
        assert abs(r['end']-end)<.001 and r['kills']==kills
        assert why=='prefix' or (r['leak'][0]['id'] if r['leak'] else r['outcome'])==why
    print(Counter(x['outcome'] for x in rows),max(x['kills'] for x in rows),max(x['end'] for x in rows))
    print(Counter(x['leak'][0]['id'] for x in rows if x['leak']))
    (HERE/'cycle_verified.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
