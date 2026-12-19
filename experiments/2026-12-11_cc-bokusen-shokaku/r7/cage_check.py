"""Compare paired continuations from an identical pre-capture battle state."""
from uncertainty import Probe, OUT, r6, json, random, Counter

def compare(path,n=16):
    plan=r6.read(path)
    prefix=Probe(plan)
    if prefix.run(119.55,pause=112.19) is not prefix:
        raise RuntimeError(prefix.errors)
    rows=[]
    for i in range(n):
        for near in (True,False):
            b=prefix.fork(plan)
            b.pull_rng=random.Random('pull:'+str(i))
            b.cfg['stone_nearest']=near
            result=b.run(119.55,[117.27,119.55])
            if b.errors or len(result['frames'])!=2:
                raise RuntimeError((path,i,near,b.errors,b.t))
            d,f=result['frames']
            stone=next(q for q in b.checks if q['q']==(9,5) and q['t']>112.19)
            heavy=[e['pos'] for e in f['enemies'].values() if e['name']=='抜山' and e['pos'][1]>2.5]
            targets=[(e['t'],e['targets']) for e in b.log if e['event']=='attack' and e['name']==r6.TRAG and e['t']>=112.19]
            rows.append(dict(seed=i,nearest=near,auto=stone['auto'],heavy=heavy,trag=targets,
                             D=next(g for x,y,g in d['stage']['glyphs'] if (x,y)==(4,3)),**f['middle']))
    return rows

if __name__=='__main__':
    out={}
    for path in sorted((OUT/'observed').glob('G3A??.json')):
        rows=out[path.stem]=compare(path)
        for near in (True,False):
            group=[r for r in rows if r['nearest']==near]
            print(path.stem,near,Counter(str((r['auto'],r['heavy'],r['D'],r['blk'],r['hp'])) for r in group),
                  Counter(str(r['trag']) for r in group) if path.stem=='G3A18' else '')
    r6.save(OUT/'cage_check.json',out)

