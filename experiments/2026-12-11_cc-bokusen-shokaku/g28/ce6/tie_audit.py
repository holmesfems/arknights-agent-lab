"""CE-6 tied remaining-path audit. No observation data enters CE."""
from pathlib import Path
import csv,sys
from combat import CE

class Probe(CE):
    def __init__(self,choice='default',flip=None):
        super().__init__()
        self.choice=choice
        self.flip=flip
        self.ties_seen=[]
    def acquire(self,u,stable=False):
        c=super().acquire(u,stable)
        if u['key']!='horn' or len(c)<2:return c
        tied=[e for e in c if abs(e['remaining']-c[0]['remaining'])<1e-8 and
              (e['block']==u['name'])==(c[0]['block']==u['name'])]
        if len(tied)<2:return c
        self.ties_seen.append((self.f,tied[0]['remaining'],tuple(e['pos'][1] for e in tied)))
        if self.flip==len(self.ties_seen):tied.reverse()
        elif self.choice=='older':tied.sort(key=lambda e:e['born'])
        elif self.choice=='newer':tied.sort(key=lambda e:-e['born'])
        elif self.choice=='closer':
            from math import dist
            tied.sort(key=lambda e:dist(u['pos'],e['pos']))
        return tied+c[len(tied):]

def trace(choice='default',flip=None):
    b=Probe(choice,flip)
    r=b.run_frames()
    log=r['log']
    locked={e['frame']:e['launch'] for e in log if e['event']=='attack' and e['source']=='horn'}
    shots=[e for e in log if e['event']=='launch' and e['name']=='horn']
    hits=[e for e in log if e['event'] in ('impact','ground_impact') and e['name']=='horn']
    pairs={a['frame']:(n,a['pos'][1],z['frame']-a['frame']) for n,(a,z) in enumerate(zip(shots,hits,strict=True),1)}
    kills=[e['frame'] for e in log if e['event']=='kill']
    return [(f,d,*pairs[locked.get(f,f)]) for f,d,lanes in b.ties_seen],kills,r['leaks']

# Visual annotations for the first two videos (3 game frames before blast)
# and third video (5 video samples before blast). 1 and 2 are board rows.
OBS={9:2,10:1,24:2,25:2,28:1,29:1,32:2,40:2}

def audit(folder):
    rows=[]
    base,kills,_=trace()
    for policy in ('default','older','newer','closer'):
        samples,ks,leaks=trace(policy)
        if set(OBS)!={r[2] for r in samples}:raise ValueError(samples)
        print(policy,sum(y==OBS[n] for f,d,n,y,t in samples),len(samples),len(ks),leaks)
    for j,(f,d,n,y,t) in enumerate(base,1):
        alt,ks,leaks=trace(flip=j)
        a=alt[j-1]
        rows.append([f,round(d,8),n,OBS[n],y,t,a[3],a[4],sum(k!=l for k,l in zip(kills,ks)),len(ks),leaks])
    with (folder/'ties.csv').open('w',newline='',encoding='utf-8-sig') as fp:
        csv.writer(fp).writerows([['start','remaining','shot','observed_row','default_row','duration','other_row','other_duration','changed_kill_times','kills','leaks'],*rows])

if __name__=='__main__':audit(Path(sys.argv[1]))

