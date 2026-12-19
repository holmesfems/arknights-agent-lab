from chil7 import *
from concurrent.futures import ProcessPoolExecutor
probs=Counter()
for r in itertools.product([(-1,.24),(0,.36),(1,.40)],repeat=3):
    probs[7+sum(x for x,p in r)]+=r[0][1]*r[1][1]*r[2][1]
def script(mode):
    if mode=='reference':
        p=plan(.7,2.3,3.75,17.2,19.35)
    else:p=plan()
    if mode in ('reference','same'):
        p[16],p[17]=p[17],p[16]
        p[16]['t'],p[17]['t']=19.35,19.45
    if mode in ('tight','late'):
        p[16]['t'],p[17]['t'],p[18]['t']=19.5666667,19.6,19.6333333
    if mode=='late':p[36]['t']=68.9
    return p
cases=[('reference',6,False,3,7),('same',6,False,3,7),('adjust',6,False,3,7),('adjust',4,False,3,7),('adjust',3,False,3,7),('tight',3,False,3,7),('tight',1,False,3,7),('adjust',6,True,3,7),('tight',6,False,2,7),('tight',6,False,3,0),('tight',6,False,3,5),('late',1,False,3,7),('late',2,False,3,7),('tight',4,False,3,5)]
def trial(args):
    (mode,pot,borrow,m,speed),a,z=args
    p=script(mode)
    b=sim(p,pot=pot,borrow=borrow,video=mode=='reference',rolls=(a,z,10,8),m=m,speed=speed)
    err=b.errors[0] if b.errors else {}
    # Before S2, the 3rd pick is the only random DP change after redeployment.
    # No DP cap/zero crossing for 4..10 or action between that pick and Ascalon.
    need=99
    if len(b.actions)>=38 and len([l for l in b.log if l['event']=='pick'])>=3:
        need=20+b.spec[CLOSURE][0]['floor']-b.actions[37]['before']['dp']+10
    return dict(need=need,roll=[a,z],prob=probs[a]*probs[z],accepted=len(b.actions),fail=err.get('reason'),t=b.t,leak=b.leaks,k=b.kills,
        birds=sum(i not in b.enemies for i in range(3)),picks=[l['t'] for l in b.log if l['event']=='pick'])
if __name__=='__main__':
    data=[]
    with ProcessPoolExecutor(max_workers=6) as pool:
        for case in cases:
            rows=list(pool.map(trial,itertools.product([case],probs,probs),chunksize=2))
            summary=[round(100*sum(r['prob'] for r in rows if r['accepted']>=i),3) for i in (19,21,24,31,37)]
            summary.append(round(100*sum(r['prob']*sum(p for x,p in probs.items() if x>=r['need']) for r in rows),3))
            print(case,summary,Counter((r['accepted'],r['k']) for r in rows),flush=True)
            data.append(dict(case=case,percent=summary,rows=rows))
            Path('odds7.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
    for mode in ['reference','adjust','tight','late']:
        Path('chil7_'+mode+'.json').write_text(json.dumps(dict(loadout=party,events=script(mode)),ensure_ascii=False,indent=2),encoding='utf8')


