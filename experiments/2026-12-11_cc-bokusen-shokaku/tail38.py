"""Compare releasing Mantra, Ascalon, or both when SilverAsh returns."""
from cat37 import *
q38=[241.64,254.95,262.2,265.32,(7,2)]
def ending38(v=q38,*,asht=298.92,first=MANTRA,sa=(3,0,'right'),it=307.3,ii=(6,1,'left'),
             k5=None,cat=315.25,dest=(7,0),e4=328.24,nocut=False):
    p=p37(v34,*v)
    ev=p['events']
    if asht:
        if not nocut:ev.append(ret(asht,first))
        ev.extend([dep(asht+.05,ASH,*sa),skill(asht+.18,ASH)])
    if it:
        ev.extend([ret(it,ASC if first==MANTRA else MANTRA),dep(it+.05,INES,*ii),skill(it+.17,INES,2)])
    if k5 is None:k5=max(v[0]+62.15,304.1)
    if k5:ev.append(skill(k5,KAL,2))
    if cat:ev.append(dev(cat,'Cat',*dest))
    if e4:ev.append(skill(e4,E,2))
    ev.sort(key=lambda v:v['t'])
    return p
def screen38(opt):
    v,asht=opt
    p=ending38(v,asht=asht)
    b=sim16(p,5,289,Corner27)
    if b.errors or b.leaks:return []
    rows=[]
    for first,sa in [(MANTRA,(3,0,'right')),(ASC,(3,0,'right')),(ASC,(6,1,'left')),(MANTRA,(6,0,'left'))]:
        for it in (None,300.53,304.2,307.3):
            for ii in ([(6,1,'left'),(6,0,'left'),(3,1,'right'),(3,0,'right')] if it else [(6,1,'left')]):
                opts=dict(asht=asht,first=first,sa=sa,it=it,ii=ii)
                q=ending38(v,**opts)
                a=fork34(b,q,309)
                if a.errors or a.leaks:
                    rows.append(stat36(a,(v,opts)));continue
                for dest in [(7,0),(3,1),(6,0),(2,0),None]:
                    params=dict(opts,dest=dest,cat=315.25 if dest else 0)
                    z=fork34(a,ending38(v,**params),358)
                    rows.append(stat36(z,(v,params)))
    return rows
def jobs38():
    r=json.loads(Path('v8_cat37.json').read_text(encoding='utf8'))
    return [(d['v'],at) for d in r if d['t']>295 and not d['err'] and all(n!=TRAG for n,t in d['dead'])for at in (290.4,294.42,298.92)]
def report38(rows):
    print(len(rows),Counter([d['err'][0]['reason'] if d['err'] else int(d['t']//10)*10 for d in rows]))
    for r in sorted(rows,key=rank36,reverse=True)[:2]:print(r)
if __name__=='__main__':
    rows=[]
    with ProcessPoolExecutor(6)as pool:
        for result in pool.map(screen38,jobs38()):
            rows+=result;save('v8_tail38',rows)
    report38(rows)
