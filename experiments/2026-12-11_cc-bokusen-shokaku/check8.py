"""Run from this directory using py -B -X utf8 check8.py."""
from jp8 import *

def hand():
    p=jp(5,34.6,41.6,45,(6,1))
    p['events'] += [ret(55,ASH),dep(70.6,E,3,0)]
    return p

def sample(args):
    name,seed,shift=args
    p=hand() if name=='jp' else ref()
    p['events'][18]['t']+=shift/30
    b=run(p,seed=seed,end=180)
    return dict(name=name,seed=seed,shift=shift,stop=round(b.t,3),kills=b.kills,
                kills45=sum(l['event']=='kill' and l['t']<=45 and l['id']<57 for l in b.log),
                air45=[l['id'] for l in b.log if l['event']=='kill' and l['t']<=45 and l['id']<3],
                reason=b.errors or b.leaks,deaths=b.deaths,dp=b.dp,actions=len(b.actions))

def save(file,data):
    Path(file+'.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':
    for name,p in [('video',ref()),('jp',hand())]:
        save('v8_'+name,p)
        b=run(p)
        save('v8_'+name+'_trace',dict(actions=b.actions,events=[r for r in b.log if r['event'] in
            ('cat_arrival','cat_follow','cat_pulse','trigger_cat','kill','burst','ethan_bind','death','print','stamp','wall') or r.get('source')=='印字'],errors=b.errors,leaks=b.leaks))
        trace(b)
    for m in (Match,Print,Contact,Lure):
        b=replay8(ref(),model=m)
        print(m.__name__,b.t,b.kills,b.errors,b.leaks)
    jobs=[(n,i,0)for n in ('jp','video') for i in range(100)] + [(n,0,i)for n in ('jp','video') for i in range(-6,7) if i]
    with ProcessPoolExecutor(6) as pool:
        rows=list(pool.map(sample,jobs,chunksize=4))
        alt=list(pool.map(sample,[('jp',i,4) for i in range(100)],chunksize=4))
    save('v8_jp_plus4',alt)
    save('v8_samples',rows)
    for n in ('jp','video'):
        print(n,Counter((r['stop'],r['kills'],r['kills45'],r['actions'])for r in rows if r['name']==n and not r['shift']))
        print([(r['shift'],r['kills'],r['air45'],r['stop'])for r in rows if r['name']==n and r['seed']==0])




