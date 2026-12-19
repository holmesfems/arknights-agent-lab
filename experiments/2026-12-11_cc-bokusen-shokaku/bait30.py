"""Fifth print: extract lower-left fortune, bait on (9,4) and cancel the theft.
Reference frames 5744, 7588, 7680, 9737. JP upper glyph is still at (0,0).
"""
from lane29 import *
def bait30(*,kc=165.35,start=209.29,stop=212.36,return_at=248.31,ft=(0,5),to=(2,0),aug=False,**kw):
    p=lane29(**dict(dict(cut=False,exit3=140.96,ee=140.99,silver=150.82,late=169.39,c4=171.89),**kw))
    ev=p['events']
    if kc:
        ev+=[dev(kc,'Knife',*ft),dev(start,'Fortune',9,4)]
        if stop:
            ev.append(dev(stop,'Knife',9,4))
            if return_at:ev.append(dev(return_at,'Fortune',*to))
    if aug:
        ev+=[dev(49.5,'Knife',0,0),dev(52.5,'Fortune',1,0)]
    ev.sort(key=lambda a:a['t'])
    return p
def review(p=None,seed=0,model=Corner27,end=290):
    b=view29(p or bait30(),seed,model,end)
    print([(v['action']['t'],v['before']['dp'])for v in b.actions if 140<v['action']['t']<195])
    print([(round(l['t'],2),l['event'],l.get('id'),l.get('target')) for l in b.log if l['t']>208 and l['event']in ('bird_aim','coin','death')][:12])
    return b
if __name__=='__main__':review()
