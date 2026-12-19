"""Sensitivity only. No measured state is injected in prospective runs."""
from uncertainty import Probe,OUT,r6,random
from concurrent.futures import ProcessPoolExecutor
from collections import Counter

def offset(e,d):
 while d>1e-8:
  k,q,i=e['_path'][-1]
  if k!='MOVE' or i is not None:raise ValueError('cannot skip checkpoints')
  s=r6.dist(q,e['pos'])
  if s<=d:
   e['pos']=q;e['_path'].pop()
  else:e['pos']=tuple(x+(y-x)*d/s for x,y in zip(e['pos'],q))
  e['remaining']-=min(s,d)
  d-=s

def study(path):
    plan=r6.read(path)
    prefix=Probe(plan)
    prefix.cfg['stone_nearest']=False
    if prefix.run(119.55,pause=108.57) is not prefix:raise ValueError(path)
    results=[]
    for shift in (0,.8,1,1.2):
        for seed in range(16):
            b=prefix.fork(plan)
            b.pull_rng=random.Random('pull:'+str(seed))
            for e in b.visible():
                if e['name']=='挟潮・来':offset(e,shift)
            frames=b.run(119.55,[114.45,117.27])['frames']
            if b.errors or len(frames)!=3:raise ValueError(b.errors)
            fish={e['id'] for e in b.log if e['event']=='spawn' and e.get('name')=='浪裏玄跳'}
            fish.update(int(i) for f in frames for i,e in f['enemies'].items() if e['name']=='浪裏玄跳')
            caps=[(e['t'],e['pos'],e['ids']) for e in b.log if e['event']=='capture' and e['t']>108.57]
            mid=[t for t,q,ids in caps if q==(6,3) and fish.intersection(ids)]
            dive=[e['t'] for e in b.stage.events if e['op']=='dive' and e['t']>108.57 and e['pos']==(4,3)]
            results.append(dict(shift=shift,seed=seed,central_fish=mid,dive=dive,captures=caps,
                middle=[(f['middle']['blk'],f['middle']['hp']) for f in frames],
                empty=next(g for x,y,g in frames[1]['stage']['glyphs'] if (x,y)==(4,3))=='Empty',
                hits=sum(e['event']=='hit' and e.get('damage_display',False) and 108.57<e['t']<110 for e in b.log)))
    return results

def trace(path):
    b=Probe(r6.read(path))
    b.cfg['stone_nearest']=False
    samples=[round(i/30,7) for i in range(30*111,30*119)]
    frames=b.run(119.55,samples)['frames']
    fish={}
    for f in frames:
        for i,e in f['enemies'].items():
            if e['name']=='浪裏玄跳' and not e['hidden'] and r6.cell(e['pos'])==(6,3):
                fish.setdefault(i,[]).append(f['t'])
    return dict(window={i:[min(a),max(a)] for i,a in fish.items()},
                events=[e for e in b.log if 111<=e['t']<=119.55 and
                    (e['event'] in ('burst','capture') or e['event']=='hit' and '彷徨の檻' in str(e.get('target'))
                     or e['event']=='nerve' and str(e['id']) in fish)],
                dives=[e for e in b.stage.events if e['op']=='dive' and e['t']>111])

if __name__=='__main__':
    files=sorted((OUT/'observed').glob('G3A??.json'))
    with ProcessPoolExecutor(max_workers=4) as pool:
        data=dict(zip((p.stem for p in files),pool.map(study,files)))
    for d in (0,.8,1,1.2):
        rows=[v for a in data.values() for v in a if v['shift']==d]
        print(d,Counter(v['hits'] for v in rows),sum(v['empty'] for v in rows),sum(bool(v['central_fish']) for v in rows),Counter(tuple(v['middle'][2]) for v in rows))
    r6.save(OUT/'fish_window.json',data)
    traces={p.stem:trace(p) for p in files}
    r6.save(OUT/'fish_trace.json',traces,True)
    print([(name,v['window'],v['dives']) for name,v in traces.items()])

