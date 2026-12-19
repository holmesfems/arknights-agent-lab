"""Compare both clocks on the historical input corpus without editing those inputs."""
from history import trial,HERE,json,ProcessPoolExecutor
if __name__=='__main__':
    original=json.loads((HERE/'history.json').read_text('utf8'))
    tasks=[(r['run'],r['seed'],r['wait'],clock) for r in original if r['wait'] for clock in (False,True)]
    with ProcessPoolExecutor(9) as pool:
        rows=list(pool.map(trial,tasks))
    pairs=list(zip(rows[::2],rows[1::2]))
    (HERE/'clock_history.json').write_text(json.dumps(pairs,ensure_ascii=False,indent=2),'utf8')
    print(len(pairs),sum(a!=b for a,b in pairs))
    for a,b in pairs:
        if a!=b or a['outcome']=='VICTORY':print(a['run'],a['seed'],[(r['outcome'],r['kills'],round(r['stop'],2)) for r in (a,b)])
