"""Use the same RNG seeds for the old and new milestones."""
from wait_stone import simulate, HERE, json, ProcessPoolExecutor, Counter
from itertools import repeat

if __name__=='__main__':
    plan=json.loads((HERE/'cycle.json').read_text('utf8'))
    with ProcessPoolExecutor(8) as pool:
        rows=list(pool.map(simulate,range(208,272),repeat(9),repeat(plan)))
    (HERE/'cycle_matched.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
    print(Counter(r['outcome'] for r in rows),[sum(r['end']>=t for r in rows) for t in (200,215,220)],max(r['kills'] for r in rows),max(r['end'] for r in rows))
    for name in ('coins','cover','guard'):
        changed=json.loads((HERE/(name+'_verified.json')).read_text('utf8'))
        assert all(a['seed']==b['seed'] for a,b in zip(rows,changed,strict=True))
        print(name,Counter((x['end']>y['end'])-(x['end']<y['end']) for x,y in zip(changed,rows)))
