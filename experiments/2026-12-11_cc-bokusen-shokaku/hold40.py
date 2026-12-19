"""Test holding the last fortune, and transferring the spent decoy to the birds.
All parameters are in battle seconds. Avoid counting trials as independent clears.
"""
from ey39 import *
def hold40(*,pair=None,ft=(0,5),start=208.9,cut=212.02,where=(0,0),come=246.61,final=(2,0),i6=221.45,c5=215.84,k=241.64,m=254.95,s=262.2,c6=265.32,dest=(7,2),**kw):
    if pair is None:pair=[q38,dict(asht=298.92,first=ASC,sa=(6,1,'left'),it=300.53,ii=(3,0,'right'),dest=(3,1),cat=315.25)]
    p=late39([[k,m,s,c6,dest],pair[1]],**kw)
    a=p['events']
    for v in a:
        if 150<v['t']<190 and v.get('value')=='Knife':v['pos']=ft
        if v.get('value')=='Cat' and 215<v['t']<218:v['t']=c5
    a[:]=[v for v in a if not (v.get('value')in ('Fortune','Knife') and 200<v['t']<250)]
    if start:a.append(dev(start,'Fortune',9,4))
    if cut:a.append(dev(cut,'Knife',*where))
    if come:a.append(dev(come,'Fortune',*final))
    if i6:a.append(skill(i6,INES,2))
    a.sort(key=lambda x:x['t'])
    return p
def trial40(param):
    opts=dict(param)
    b=sim16(hold40(**opts),5,232,Corner27)
    if b.leaks or b.errors:return [stat36(b,opts)]
    out=[]
    for k in (235.12,238.5,241.64,243.65,245.78):
        c=fork34(b,hold40(**opts,k=k),252)
        if c.leaks or c.errors:
            out.append(stat36(c,dict(opts,k=k)));continue
        for m in (253.24,254.04,254.94,255.73,257.26):
            v=dict(opts,k=k,m=m)
            d=fork34(c,hold40(**v),282)
            r=stat36(d,v)
            r['steal']=[(l['t'],l['id'],l['pos'])for l in d.stage.events if l['op']=='steal' and l['t']>210]
            r['fish']=[l['t']for l in d.log if l['event']=='spawn'and l.get('name')=='餉事' and l['t']>185]
            out.append(r)
    return out
def cases40():
    for start in (208.9,209.29,209.79):
        for cut in (212.02,221.15,231.2):
            for come,final in [(246.61,(2,0)),(0,(2,0)),(238.25,(1,0))]:
                yield dict(start=start,cut=cut,come=come,final=final)
    for glyph in ((0,0),(0,5)):
        for come,final in [(238.25,(1,0)),(238.25,(2,0)),(246.61,(2,0)),(0,(2,0))]:
            yield dict(ft=glyph,start=0,cut=0,come=come,final=final)
def rank40(d):return not d['err'],d['t'],all(n!=TRAG for n,t in d['dead']),d['k']
if __name__=='__main__':
    rows=[]
    with ProcessPoolExecutor(6)as ex:
        for group in ex.map(trial40,cases40()):
            rows+=group;save('v8_hold40',rows)
    print(len(rows),Counter([d['err'][0]['reason'] if d['err'] else int(d['t']//10)*10 for d in rows]))
    print(max(rows,key=rank40))
