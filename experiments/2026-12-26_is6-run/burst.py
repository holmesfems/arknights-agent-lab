"""Short horizon for a new S3 placement after live resynchronization.
Snap observed enemies to the nearest sample on their route and enumerate
unoccupied tiles and wait times. Scores are marginal, without allied fire.
"""
from math import dist
from routes import Map,HZ
from predict import damage
from stages import HERE,load,write
import sys

def search(c):
    m=Map(c['sid'],choices=c.get('choices',{}),alt=c.get('alt',0))
    sampled=[]
    for ident,route,x,y,hp in c['enemies']:
        (key,_),track=next(((k,r),path)for (k,r),path in m.tracks.items()if r==route)
        spec=m.spec[key]
        idx=min(range(len(track)),key=lambda i:dist((x,y),track[i][4:])+20*track[i][2])
        while idx+1<len(track) and not track[idx][3]:
            idx+=1
        sampled.append((ident,track,idx,spec,hp))
    out=[]
    for p in m.legal['MELEE']:
        if list(p) in c['off'] or p in m.fixed:
            continue
        for wait in c.get('waits',[0,.6,1.2,1.8,2.4,3.,3.6,4.2]):
            left=[v[-1] for v in sampled]
            frozen=[0]*len(left)
            danger=False
            for sec in range(9):
                near=[]
                for j,(ident,path,idx,sp,_) in enumerate(sampled):
                    if left[j]<=0:
                        continue
                    step=idx+round((wait+max(0,sec-frozen[j]))*HZ)
                    if step>=len(path) or path[step][2]:
                        continue
                    xy=path[step][4:]
                    if dist(xy,p)<1.54:
                        near.append((len(path)-step,j,xy))
                for _,j,xy in sorted(near)[:4 if sec else None]:
                    ident,_,_,sp,_=sampled[j]
                    val=damage(c['attack']*(1.65 if not sec else 1.3),'arts',sp['defense'],sp['res'])
                    if p[0]<=xy[0] and 'QuillSpray.hp_ratio' in sp['talents']:
                        val*=.25
                        danger=True
                    left[j]=max(0,left[j]-val*(1 if sec else 2))
                    if ident not in c.get('unstoppable',[]):
                        frozen[j]=max(frozen[j],2 if sec==0 else frozen[j]+.2) if sec!=1 else max(2,frozen[j])
            killed=[h[0] for h,v in zip(sampled,left) if not v]
            gain=round(sum((h[-1]-v)/h[-1] for h,v in zip(sampled,left)),3)
            score=round(gain+len(killed)-.04*wait-.5*danger,3)
            out.append(dict(pos=p,wait=wait,score=score,kills=killed,residual=list(map(round,left)),risk=danger))
    return sorted(out,key=lambda r:-r['score'])

if __name__=='__main__':
    for f in sys.argv[1:]:
        cfg=load(HERE/f)
        best=search(cfg)
        print(best[:4])
        write((HERE/f).with_suffix('.rank.json'),best[:25])
