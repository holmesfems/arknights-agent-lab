"""Controlled changes to the established Run 50 replay. No observations as inputs."""
from statistics import mean
from squad import EY,ASC,TRAG,MANTRA
from study import ROOT,HERE,MODEL,AUDIT,batch,read,save,inputs,sys

def drop(n):
    p=inputs()
    p['loadout'].pop(n)
    p['events']=[a for a in p['events'] if a.get('name')!=n]
    return p

def move(p,mantra,trag):
    # Last activation and penultimate activation, respectively.
    for name,index,t in [(MANTRA,-1,mantra),(TRAG,-2,trag)]:
        actions=[a for a in p['events'] if a['op']=='skill' and a['name']==name]
        actions[index]['t']=t
    # SP budget assuming Suzuran lives from 269.13. Do not rely on a
    # possibly dead caster to hide an impossible second cast.
    last=[a for a in p['events'] if a['op']=='skill' and a['name']==TRAG][-1]
    last['t']=max(last['t'],round(269.13+(40-(269.13-trag-30))/1.4+.5,2))
    p['events'].sort(key=lambda a:a['t'])
    return p

def screen():
    for m in (240,243,246,249,252,269.24):
        for t in (219.58,221.08,223.58):
            yield f'{m}-{t}',AUDIT,dict(plan=move(drop(EY),m,t))

def choose():
    groups=read(HERE/'screen.json')['groups']
    def rank(k):
        g=groups[k]['trials']
        # Partial test. Explicitly track an error-free 260 s horizon.
        return (sum(v['prefix']=='VICTORY' for v in g),
                sum(v['end']>=260 for v in g),min(v['kills'] for v in g),
                mean(v['kills'] for v in g),mean(v['end'] for v in g))
    best=max(groups,key=rank)
    print(best,rank(best))
    plan=groups[best]['options']['plan']
    save('B',dict(plan,model=MODEL))
    return plan

def confirm():
    plan=choose()
    seeds=range(281200,281216)
    for k,p in [('13',inputs()),('noEy',drop(EY)),('noAsc',drop(ASC)),
                ('late',read(ROOT/'g275/r50/late_plan.json')),('B',plan)]:
        yield k,seeds,dict(plan=p)
    for h,r in [(5,0),(20,0),(10,.1)]:
        for k,p in [('noEy',drop(EY)),('B',plan)]:
            yield f'{k}_{h}_{r}',seeds,dict(plan=p,hz=h,radius=r)
    yield 'B_noCoin',seeds,dict(plan=plan,contact=False)
    yield 'B_default',seeds,dict(plan=plan,contact=False,model={})
if __name__=='__main__':
    if sys.argv[1]=='screen':batch(screen(),'screen')
    if sys.argv[1]=='confirm':batch(confirm(),'confirm')
