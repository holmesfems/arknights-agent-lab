"""Compare JP20/21. No game state substitution during simulation."""
from pair20 import *
def run21(*,hold=137.93,asc=129.46,ct=77.38,kt=105.48,it=77.49,et=142.14,leave=146.26,silver=150.86,bind=163.35,c4=172.33,**kw):
    p=paired(**dict(dict(early=True,t2=silver,et=et,er=bind,kt=kt,kt3=max(170.11,kt+64.65),c4=c4,asc=asc,bagout=hold,leave=leave,iv=it),**kw))
    for v in p['events']:
        if v.get('value')=='Cat' and 60<v['t']<100:v['t']=ct
    p['events'].sort(key=lambda v:v['t'])
    return p
def early_probe(key):
    cls,fr,gate,inrange,c=key
    from types import SimpleNamespace
    class Probe(Middle):
        boom_frames=fr
        resume_edge=cls
        gates=(gate,6)
        reach=inrange
    b=sim16(run21(ct=c,it=max(77.49,c+.11)),0,224,Probe)
    pf=[(v['action']['t'],v['before']['dp'])for v in b.actions if 97<v['action']['t']<100]
    d2=[l['t'] for l in b.log if l['event']=='trigger_cat' and 75<l['t']<98]
    ia=[l['t'] for l in b.log if l['event']=='attack' and l['name']==INES and 77.5<l['t']<90]
    return dict(v=key,dp=pf,cat=round(d2[0],2)if d2 else None,ines=[len(ia),ia[-1]if ia else None],t=round(b.t,2),k=b.kills,ks=intervals(b),dead=b.deaths,err=b.errors[:1],leak=b.leaks)
if __name__=='__main__':
    jobs=list(product([True,False],[43,46],[0,3,6,9,12],[.1,.25,.3],[77.29,77.38,77.48]))
    with ProcessPoolExecutor(6)as ex:rows=list(ex.map(early_probe,jobs))
    save('v8_probe21',rows)
    print(Counter(int(row['t'])for row in rows))
    for x in sorted(rows,key=lambda q:(q['t'],q['k']),reverse=True)[:2]:print(x)
