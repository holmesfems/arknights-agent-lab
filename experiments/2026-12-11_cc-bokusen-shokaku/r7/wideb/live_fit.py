"""Diagnostic only. Do not use the fitted shift as a gameplay correction."""
from live_bend import *
if __name__=='__main__':
    jobs=[(k,True,.5,m,1,.30) for k in (59,60,61,62,64) for m in (0,.15,.2,.25,.3)]
    with ProcessPoolExecutor(4) as pool:
        data=list(pool.map(test,jobs))
    for job,row in zip(jobs,data):print(job[0],job[3],row[4:6])
    (HERE/'live_fit.json').write_text(json.dumps(list(zip(jobs,data)),ensure_ascii=False),'utf8')
