"""Compare release-to-payment delays without changing the damage clock."""
from ines_dp import check,ProcessPoolExecutor,json,HERE
if __name__=='__main__':
    jobs=[(k,'launch',f) for k in (14,15,16,18,19,20,35,53,54,55,56) for f in range(3,16)]
    with ProcessPoolExecutor(10) as pool:
        rows=list(pool.map(check,jobs))
    (HERE/'release_scan.json').write_text(json.dumps(list(zip(jobs,rows))),'utf8')
    for f in range(3,16):
        rs=rows[f-3::13]
        r=rs[3]
        print(f,sum(x['end']>=75 for x in rs),r['end'],r['reason'],r['error'],r['n'],sum(x['error'] for x in rs),sum(x['n'] for x in rs))
