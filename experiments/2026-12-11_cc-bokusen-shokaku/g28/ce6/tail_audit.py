"""Full Horn alignment; retain raw proxies and score them independently."""
from pathlib import Path
import csv,json,sys
from facing_audit import SNAPSHOT,assess,predict,references,fourth
from tail_measure import losses
from statistics import median
from math import ceil

FORWARD=dict(SNAPSHOT,horn_offset=.737,s2_offset=.705,horn_forward_height=.64)
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def observations(folder,prior,out):
    yield from references(folder)
    pre=read(folder/'central/pre_takeover.csv')
    a,=[float(r['alt_F']) for r in pre if r['signal']=='muzzle' and r['ordinal']=='46']
    for r in read(out/'third.csv'):
        n=int(r['shot'])
        if n!=46:a=(int(r['launch_image'])-638)/2 if r['launch_image'] else None
        yield 3,n,a,(int(r['impact_image'])-638)/2
    hp=losses([(int(r['image']),r['left'],int(r['width'])) for r in read(out/'health.csv')])
    last=list(fourth(prior))
    if hp!=[int(b*2-1923) for _,_,_,b in last[-3:]]:raise ValueError(hp)
    yield from last

def score(x):
    a=sorted(abs(z) for z in x)
    return dict(n=len(a),within1=sum(e<=1 for e in a),median=median(a),p90=a[ceil(len(a)*.9)-1],worst=a[-1])

def audit(folder,prior,out):
    refs=list(observations(folder,prior,out))
    report={}
    with (out/'pairs.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['model','clip','shot','release','contact','pred_release','pred_contact',
                    'release_error','contact_error','duration_error'])
        for label,o in [('snapshot',SNAPSHOT),('forward',FORWARD),
                        ('normal_minus',dict(FORWARD,horn_offset=.732)),
                        ('normal_plus',dict(FORWARD,horn_offset=.742)),
                        ('skill_minus',dict(FORWARD,s2_offset=.70)),
                        ('skill_plus',dict(FORWARD,s2_offset=.71)),
                        ('height_minus',dict(FORWARD,horn_forward_height=.635)),
                        ('height_plus',dict(FORWARD,horn_forward_height=.645)),
                        ('volley',dict(FORWARD,volley_offset=.925))]:
            auto=predict(o,0)
            seq={1:auto,2:auto,3:predict(o,1),4:predict(o,3)}
            if [(v,i) for v in seq for i in range(1,len(seq[v])+1)]!=[(v,i) for v,i,_,_ in refs]:
                raise ValueError('count mismatch',label)
            errors=[]
            for v,i,a,b in refs:
                x,y=seq[v][i-1]
                # No launch estimate from HP-only contacts. Clip 4 shot 50 has
                # an ammo observation, but its melee strike has no flight.
                release=None if a is None else x-a
                flight=None if a is None or (v==4 and i==50) else (y-x)-(b-a)
                row=[v,i,release,y-b,flight]
                errors.append(row)
                w.writerow([label,v,i,a,b,x,y,*row[2:]])
            r,_=assess(o,folder,22)
            r['counts']={k:len(s) for k,s in seq.items()}
            r['total']={k:score(e[j] for e in errors if e[j] is not None)
                        for j,k in enumerate(('release','contact','flight'),2)}
            r['outside']=[e for e in errors if any(x is not None and abs(x)>1 for x in e[2:])]
            report[label]=r
            print(label,[m['within1'] for m in r['total'].values()],r['outside'][:5])
    (out/'results.json').write_text(json.dumps(report,indent=1),'utf8')

if __name__=='__main__':audit(*map(Path,sys.argv[1:]))

