"""Freeze the late branch after the bag window scan. Run a new holdout."""
from adaptive import trial, ProcessPoolExecutor, HERE, json, Counter

def policy(seed):
    return trial(seed,312,False)

if __name__=='__main__':
    with ProcessPoolExecutor(10) as pool:
        data=list(pool.map(policy,[729]+list(range(800,896))))
    assert data[0]['policy']['outcome']=='VICTORY'
    print(data[0],flush=True)
    rows=data[1:]
    (HERE/'adaptive312.json').write_text(json.dumps(rows,indent=2),'utf8')
    print(Counter(r['policy']['outcome'] for r in rows),Counter(r['policy']['cause'] for r in rows),
          [sum(r['policy']['end']>=t for r in rows) for t in [220,240,250,260,280,300]],max(r['policy']['end'] for r in rows))
