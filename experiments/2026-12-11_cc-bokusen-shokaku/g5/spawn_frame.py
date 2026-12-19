"""1 logical frame per scheduled enemy. Keep R6 unmodified."""
from unittest.mock import patch
from statistics import median
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import compare as c

def shifted(rows,mode):
    assert all(a['t']<=b['t'] for a,b in zip(rows,rows[1:]))
    result=[]
    for i,s in enumerate(rows):
        prev=rows[:i]
        if mode=='serial': n=i
        elif mode=='batch': n=sum(e['t']<s['t'] for e in prev)
        elif mode in ('no_fish','no_fish_batch'):
            n=sum(e['origin']!='fish' and (mode=='no_fish' or e['t']<s['t']) for e in prev)
        elif mode=='base': n=sum(e['origin']=='base' for e in prev)
        else: raise ValueError(mode)
        result.append(dict(s,t=round(s['t']+n/30,7)))
    return result

def study(name):
    src=c.read(c.OUT/(name+'.source.json'))
    plan,logs=c.archive(name)
    assert logs['parts']==src['parts'] and plan['events']==src['events']
    data=c.load(name)
    old=c.read(c.OUT/(name+'.scores.json'))['field']
    b=c.Model(plan,True)
    log=b.run(154)['log']
    spawned=[e for e in log if e['event']=='spawn']
    results=dict(observed_F=[round(p['free_lag_s']*30,2) if p['n'] else None for p in old['passes']],
                 prior_including_model_summons=[sum(e['t']<t for e in spawned) for t in c.PASSES])
    for mode in ('serial','batch','base','no_fish','no_fish_batch'):
        rows=c.DATA['spawns']
        alt=shifted(rows,mode)
        with patch.object(c,'revised',return_value=alt):
            r=c.score(plan,data,'field')
        r['delay_F']=[round(30*(y['t']-x['t'])) for x,y in zip(rows,alt)
                      if x['origin']=='fish' and x['t'] in c.PASSES]
        results[mode]=r
        print(name,mode,r['delay_F'],[s['dx'] for s in r['passes']],r['strict_error'],r['strict_leak'],r['glyphs'],r['diagnostic_leak'])
    return results

if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    names=['G3A14','G3A15','G3A16','G3A18']
    with ProcessPoolExecutor(max_workers=3) as pool:
        out=dict(zip(names,pool.map(study,names)))
    for key in ('field','serial','batch','base','no_fish','no_fish_batch'):
        values=[(c.read(c.OUT/(n+'.scores.json'))['field'] if key=='field' else out[n][key]) for n in names]
        errors=[abs(p['dx']) for v in values for p in v['passes'] if p['n']]
        assert len(errors)==11
        print(key,round(median(errors),3),round(sum(errors)/len(errors),3))
    c.save('spawn_frame.json',out)

