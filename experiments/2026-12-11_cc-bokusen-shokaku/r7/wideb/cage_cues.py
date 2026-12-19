"""Check whether visible cage durability predicts the best Mantra phase."""
from horizontal import *
def batch(s):
    b=start(s,265.1)
    hp=[b.units.get('彷徨の檻@'+q,{}).get('hp',0) for q in ('4,-1','4,0','3,0','3,1')]
    choices=[]
    for m,i in product([265.25,265.5,266,266.5,267,267.5,268,269,270,274,275,276,277],[0,1,2]):
        t,k=INES[i]
        c=b.fork(dict(chart(m,t,k),seed=s))
        if c.run(500,pause=307)!=c:continue
        for stone in (308.75,311.5,312,313,315,317):
            d=c.fork(dict(chart(m,t,k,stone=stone),seed=s))
            r=result(d)
            if r[-1]=='clear':choices.append([m,i,stone])
    return hp,choices
if __name__=='__main__':
    with ProcessPoolExecutor(10) as pool:
        rows=list(pool.map(batch,SEEDS))
    (HERE/'cage_cues.json').write_text(json.dumps(rows),'utf8')
    for s,(hp,choices) in zip(SEEDS,rows):print(s,hp,len(choices),sorted(set(x[0] for x in choices)))
