"""Match identical observed pauses, stopping at the first model cutoff of either variant."""
from engine import *
from collections import Counter
import hashlib

def score(names):
    counts=Counter()
    sums={m:Counter() for m in ('r5','field')}
    for n in names:
        rows={m:read(HERE/f'evidence/{n}_{m}.json')['points'] for m in sums}
        for a,b in zip(*rows.values()):
            assert a[:3]==b[:3]
            for field in ('dp','kills','slots'):
                counts[field]+=1
                for key,row in zip(sums,(a,b)):
                    x,y=row[-1].get(field,[0,0])
                    sums[key][field]+=abs(x-y)
    return dict(runs=names,n=counts['dp'],**{k:{f:round(v[f]/counts[f],6) for f in counts}
            for k,v in sums.items()})

def main():
    known=['G3A%02d'%i for i in range(2,13)]
    groups={'known':score(known),'late':score(['G3A13'])}
    p=read(HERE/'pre_A13_late.json')
    raw=read(HERE/'logs/G3A13.json')
    assert raw['parts'][0]['input_hash']==p['gesture_hash']
    groups['late']['pre']=p['field']
    groups['late']['observed']=[{k:o[k] for k in ('t','kills','slots','frame','id','part')} for o in raw['stream']
        if o['id'] in ('wave2c','second_drone','decoy','lower154','ines_return','strike')]
    print(groups['known'],{k:v for k,v in groups['late'].items() if k not in ('pre','observed')})
    save('paired.json',groups,True)
    src=[ROOT/'g28'/p for p in ('replay.py','battle.py','battle_ops.py','battle_stage.py',
          'battle.json','battle_ops.json','battle_stage.json','r6/mechanics.py','kd16/timing.json')]
    save('baseline.json',{str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in src},True)
    counts=Counter()
    for z in sorted((HERE/'stones').glob('*.json')):
        d=read(z)
        counts['manual']+=len(d['base'])
        for k,r in d['tests'].items():
            for key in ('auto','hits','unmatched'):
                counts[k+' '+key]+=len(r[key])
    print(counts)
    save('stone_counts.json',counts,True)

if __name__=='__main__':main()

