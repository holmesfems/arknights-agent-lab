"""R7 paired random streams, no diagnostic overdraft. Run from the experiment folder."""
from model import OUT,Model,before_accuracy,r6,json
from collections import Counter
from itertools import product
import random,hashlib,sys

MID=(6,3)
class Probe(Model):
    def frame(self,t):
        f=super().frame(t)
        cage=self.units.get(self.cage_name(MID))
        ids=sorted(cage['caught'] & self.enemies.keys()) if cage else []
        f['middle']=dict(hp=cage['hp'] if cage else None,blk=sum(self.enemies[i]['need'] for i in ids),
                         occupants=[(i,self.enemies[i]['name']) for i in ids],
                         pos=[tuple(round(v,3) for v in self.enemies[i]['pos']) for i in ids])
        return f

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()[:16]

def run(task,*,potential=None,heal_on_burst=True,legacy_jumps=False,enemy_cancel_f=None,soldier_wait_f=None,legacy_accuracy=False):
    name,pull,retain=task
    plan=r6.read(OUT/'observed'/(name+'.json'))
    if legacy_accuracy:
        plan=before_accuracy(plan)
    if soldier_wait_f is not None:
        plan.setdefault('model',{})['soldier_wait_f']=soldier_wait_f
    if potential is not None:
        plan={**plan,'model':{**plan.get('model',{}),'trago_potential':potential}}
    b=Probe(plan,heal_on_burst=heal_on_burst,legacy_jumps=legacy_jumps,enemy_cancel_f=enemy_cancel_f)
    b.pull_rng=random.Random('pull:'+str(pull))
    b.rng=random.Random(retain)
    assert b.cfg['radial'] and b.cfg['unlimited']
    times=[114.45,117.27,119.44,119.55,140.12]
    r=b.run(175,times)
    frames={f['t']:f for f in r['frames']}
    def sample(t):
        if t not in frames or (b.errors and b.errors[0]['t']<=t):return None
        f=frames[t]
        return dict(**f['middle'],kills=f['kills'],dp=f['dp'],D=next(g for x,y,g in f['stage']['glyphs'] if (x,y)==(4,3)))
    attacks=[(e['t'],e['name'],e['targets']) for e in b.log if 105<=e['t']<119.6 and e['event']=='attack']
    cages=[(e['t'],e['pos'],e['ids']) for e in b.log if 105<=e['t']<119.6 and e['event']=='capture']
    dives=[(e['t'],e['pos'],e['id']) for e in b.stage.events if 105<=e['t']<140 and e['op']=='dive']
    return dict(name=name,pull=pull,retain=retain,samples=[sample(t) for t in times],
                attacks=attacks,captures=cages,dives=dives,through=b.t,errors=b.errors[:1],leaks=b.leaks[:1])

def summarize(rows):
    valid=[v for v in rows if v['samples'][3]]
    mid=[v['samples'][3] for v in valid]
    def counts(values):return dict(Counter(map(str,values)))
    return dict(n=len(rows),reached=len(valid),blk_hp=counts((m['blk'],m['hp']) for m in mid),
                occupants=counts(m['occupants'] for m in mid),
                matched=sum(m['blk']==6 and m['hp']==2 for m in mid),
                d_empty=sum(v['samples'][1]['D']=='Empty' for v in valid),
                at117=sum(v['samples'][1]['blk']>0 for v in valid),
                target_sequences=len({digest(v['attacks']) for v in valid}),
                targets_only=len({digest([a[1:] for a in v['attacks']]) for v in valid}),
                trag_only=len({digest([a[2] for a in v['attacks'] if a[1]==r6.TRAG]) for v in valid}),
                captures=len({digest(v['captures']) for v in valid}),
                strict_stops=counts(round(v['through'],2) for v in rows))

def main(n):
    from concurrent.futures import ProcessPoolExecutor
    names=[p.stem for p in sorted((OUT/'observed').glob('G3A??.json'))]
    streams={'pull':[(i,0) for i in range(n)],'retain':[(0,i) for i in range(n)],'both':[(i,i) for i in range(n)]}
    tasks=[(name,*pair) for name in names for pair in sorted(set(sum(streams.values(),[])))]
    with ProcessPoolExecutor(max_workers=3) as pool:
        results=dict(zip(tasks,pool.map(run,tasks)))
    summary={}
    for name in names:
        summary[name]={k:summarize([results[name,*pair] for pair in pairs]) for k,pairs in streams.items()}
        print(name,[(k,v['reached'],v['matched'],v['d_empty'],v['trag_only'],v['captures'],v['blk_hp']) for k,v in summary[name].items()])
    (OUT/'seeds.json').write_text(json.dumps(summary,ensure_ascii=False,indent=1)+'\n','utf8')
    (OUT/'seeds.jsonl').write_text(''.join(json.dumps(v,ensure_ascii=False,separators=(',',':'))+'\n' for v in results.values()),'utf8')

if __name__=='__main__':
    main(int(sys.argv[1]) if len(sys.argv)>1 else 16)

