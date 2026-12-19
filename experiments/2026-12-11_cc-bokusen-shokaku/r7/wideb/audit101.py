"""Replay the historical 192 streams, isolating new results from the archive."""
from dp_policy import policy, HERE, json, Counter, ProcessPoolExecutor

def check(seed):
    return policy(seed,prefix='stamp101_')

if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows=list(pool.map(check,range(1760,1952)))
    (HERE/'audit101.json').write_text(json.dumps(rows),'utf8')
    print(Counter(x[5][-1] for x in rows),[x[0] for x in rows if x[5][-1]=='VICTORY'])
    print([sum(x[5][0]>t for x in rows) for t in (180,200,220,240,260,280,300,320)])
