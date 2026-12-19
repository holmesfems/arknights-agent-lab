"""Cross-model timing overlaps conditional on unchanged shots; actual sweep in run50_pair."""
from run50 import DEST,r6,squad
from itertools import product

def windows(rows):
    plans=squad.inputs()['events']
    groups=[]
    for n in (squad.ASH,squad.BAG):
        t=next(a['t'] for a in plans if a.get('name')==n and a['op']=='retreat' and 245<a['t']<251)
        bounds=[]
        for frames,flight in product((51,56,60),(.4,.55)):
            shots=[s for x in rows if x['frames']==frames and x['flight']==flight and x['match']
                   for s in x['shots'] if s[2]==n]
            if not shots:
                continue
            lo=max(s[1] for s in shots)
            hi=min(s[1] for s in shots)+flight
            offsets=[i for i in range(-30,31) if lo<t+i/30<hi]
            bounds.append(dict(interval_F=frames,flight=flight,lo=lo,hi=hi,
                               first=min(offsets),last=max(offsets)))
        groups.append(dict(name=n,t=t,bounds=bounds,common=[max(x['first'] for x in bounds),
                                                          min(x['last'] for x in bounds)]))
    return groups

if __name__=='__main__':
    data=windows(r6.read(DEST/'pair_sensitivity.json'))
    r6.save(DEST/'pair_windows.json',data,True)
    print([x['common'] for x in data])
