"""Compare 188s with 185s including both later cooldowns, paired on the old panel."""
from dp_policy import policy
from dp_middle import *
def run(s):
    a=[dict(e,t=268.2) if e['t']==265.2 else dict(e,t=350.2666667) if e['t']==347.2666667 else e for e in chart(5640,6075)]
    return policy(s,a,'burst188_')[-1]
if __name__=='__main__':
    with ProcessPoolExecutor(10) as pool:
        results=list(pool.map(run,[r[0] for r in DATA]))
    rows=[(r[0],r[-1],out) for r,out in zip(DATA,results)]
    (HERE/'dp_188.json').write_text(json.dumps(rows),'utf8')
    for i in (1,2):
        print(Counter(r[i][-1] for r in rows),[sum(r[i][0]>=t for r in rows) for t in (220,240,260,280,300)],[r[0] for r in rows if r[i][-1]=='VICTORY'])
