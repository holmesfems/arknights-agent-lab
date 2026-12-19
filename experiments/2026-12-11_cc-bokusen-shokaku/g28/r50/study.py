"""From experiment root. Strict 13/12 operator replay with one common engine and no labels in the transition."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json,hashlib,random,sys
from squad import ROOT,HERE,Run50,CoinContact,TRAG,HOS,DATA,inputs
import battle
from battle_view import write
from pathlib import Path
assert Path(battle.__file__).resolve().parent==HERE.parent
def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))
def save(name,result):
    (HERE/(name+'.json')).write_text(json.dumps(result,ensure_ascii=False,indent=1,allow_nan=False),encoding='utf8')
def digest():
    return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [*HERE.parent.glob('battle*.py'),*HERE.parent.glob('battle*.json'),HERE.parent/'shoal.py',
                      HERE/'squad.py',HERE/'study.py',ROOT/'g25_run50/plan.json']}

# Match the old Contact hypotheses by ordinary config. Expose each relaxation to ablation.
GATES=dict(red_gate=True,first_interval=1.,cancel_pause=3.7,retaliate_cancel=True,cage_print=True)
CHAIN=dict(jump_in_area=False,jump_priority=0,jump_range=2.3)
FLIGHT=dict(fly_interval=.45,fly_gate=.3)
MODEL=dict(**GATES,**CHAIN,**FLIGHT,base_transfer=True,reach=.2,jump_flight=.1)
AUDIT=[27597,16,2000,2065,2001,2002,2003,2004]
def jitter(p,radius):
    rng=random.Random(900000+p['seed'])
    last=0
    times={}
    for t in sorted({a['t'] for a in p['events']}):
        last=max(last,round(t+rng.uniform(-radius,radius),2)) if t else 0
        times[t]=last
    return dict(p,events=[dict(a,t=times[a['t']]) for a in p['events']])

def assess(seed,*,model=None,contact=True,plan=None,hz=10,radius=0,detail=''):
    p=dict(plan or inputs(),seed=seed,model=MODEL if model is None else model)
    if radius:p=jitter(p,radius)
    cls=CoinContact if contact else Run50
    b=cls(p)
    obs={t:v for t,_,*v in read(ROOT/'g25_run50/observed.json')['observations']}
    times=set(obs)|{37.49,46.39,192.3,180,220,260,300}
    if detail:times|={i/2 for i in range(661)}
    r=b.run(330,times,hz)
    frames={f['t']:f for f in r['frames'] if f['t']<=b.t}
    rows=[[t,v,[frames[t][k] for k in ('kills','dp','slots')]] for t,v in obs.items() if t in frames]
    summary=dict(seed=seed,strict=r['outcome'],prefix=r['outcome'],executed=len(b.actions),total=len(p['events']),
                 life=b.life,end=b.t,kills=b.kills,error=b.errors[:1],leak=b.leaks[:1],
                 alive192=[n for n in (TRAG,HOS) if n in frames[192.3]['units']] if 192.3 in frames else None,
                 n=len(rows),abs_error=[sum(abs(a[j]-c[j]) for _,a,c in rows) for j in range(3)],
                 opening=[frames[t]['kills'] if t in frames else None for t in (37.49,46.39)],
                 write=[v['t'] for v in b.stage.events if v['op']=='write' and 'id' in v and v['t']<60],
                 writers=[v['t'] for v in b.log if v['event']=='kill' and v['name']=='挟潮・来' and v['t']<60],
                 upper=[any(v['event']=='spawn' and v['name']=='餉事' and v['pos']==(6,0)
                             and t<=v['t']<t+1 for v in b.log) for t in (180,220,260,300) if b.t>=t+.3],
                 extra=Counter(e['name'] for i,e in b.enemies.items() if i>=len(DATA['spawns'])))
    if b.victory() and not b.errors:
        redo=cls(dict(p,events=p['events'][:len(b.actions)]))
        q=redo.run(330,[],hz)
        assert q['valid'] and q['complete'] and q['outcome']=='VICTORY'
        assert redo.log==b.log and redo.stage.events==b.stage.events and redo.t==b.t and redo.life==1 and redo.kills==57
        summary['prefix']='VICTORY'
        if not r['complete']:summary['strict']='INVALID'
    if detail:
        save(detail,dict(summary=summary,plan=p,contact=contact,config=b.cfg,hz=hz,actions=b.actions,
                        log=b.log,stage=b.stage.events,observations=rows,stats=b.stats,deaths=b.deaths))
        write(r,HERE/(detail+'.html'))
    return summary

def work(t):
    return assess(t[0],**t[1])
def batch(groups,name):
    result={}
    hashes=digest()
    with ProcessPoolExecutor(4) as pool:
        for key,seeds,args in groups:
            rows=list(pool.map(work,[(seed,args) for seed in seeds],chunksize=2))
            result[key]=dict(options=args,trials=rows)
            print(key,len(rows),Counter(x['strict'] for x in rows),Counter(x['prefix'] for x in rows),
                  Counter(x['end'] for x in rows).most_common(4),max(x['kills'] for x in rows),flush=True)
    save(name,dict(hashes=hashes,groups=result,unchanged=digest()==hashes))

def variants():
    for key,model,contact in [
        ('default',{},False),('gates',GATES,False),('chain',dict(**GATES,**CHAIN),False),
        ('normal',MODEL,False), ('contact',MODEL,True),
        ('noPause',dict(MODEL,cancel_pause=0),True),('short',dict(MODEL,cancel_pause=1.5),True),
        ('long',dict(MODEL,cancel_pause=4.2),True),('noRet',dict(MODEL,retaliate_cancel=False),True),
        ('allGate',dict(MODEL,red_gate=False),True),('immediate',dict(MODEL,first_interval=0),True),
        ('noCagePrint',dict(MODEL,cage_print=False),True),('noFlight',dict(MODEL,**dict(fly_interval=0,fly_gate=0)),True),
        ('noChain',dict(MODEL,jump_in_area=True,jump_priority=1,jump_range=2),True),
        ('jump2',dict(MODEL,jump_range=2),True),('noTravel',dict(MODEL,jump_flight=0),True),
        ('reach30',dict(MODEL,reach=.3),True),('transfer',dict(MODEL,base_transfer=False),True)]:
        yield key,AUDIT,dict(model=model,contact=contact)
    for hz,radius in [(5,0),(20,0),(10,.1)]:yield f'{hz}Hz-{radius}',AUDIT,dict(hz=hz,radius=radius)

def baseline():
    for key,seeds in [('common',range(2000,2256)),('replication',range(27500,27628)),('new',range(280100,280164))]:
        yield key,seeds,{}
if __name__=='__main__':
    if sys.argv[1]=='variants':batch(variants(),'variants')
    if sys.argv[1]=='baseline':batch(baseline(),'baseline')
    if sys.argv[1]=='run':
        p=read(HERE/sys.argv[2]) if len(sys.argv)>2 else inputs()
        print(assess(27597,plan=p,model=p.get('model',MODEL),detail='sample' if len(sys.argv)<3 else 'candidate'))

