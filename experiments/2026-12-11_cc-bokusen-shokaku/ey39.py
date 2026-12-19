"""Spend Ines DP on the late caster slot. Use no random extra initial SP here."""
from tail38 import *
EY='エイヤフィヤトラ'
def late39(pair,it=317.25,ey=338.64,q=(2,1),k6=366.21,e5=383.48,s2=0,cut=0):
    v,w=pair
    p=ending38(v,**w)
    ev=p['events']
    if it:
        ev.extend([ret(it,INES),dep(it+.05,EY,*q,'right'),skill(ey,EY,3)])
    if s2:ev.append(skill(s2,INES,2))
    if cut:ev.append(dev(cut,'Knife',0,0))
    if k6:ev.append(skill(k6,KAL,2))
    if e5:ev.append(skill(e5,E,2))
    ev.sort(key=lambda a:a['t'])
    return p
def inputs39():
    r=json.loads(Path('v8_tail38.json').read_text(encoding='utf8'))
    return [d['v']for d in sorted(r,key=rank36,reverse=True)if d['t']>=325 and not d['err'] and d['v'][1].get('it') and all(n!=INES for n,t in d['dead'])]
def scan39(pair):
    v,w=pair
    rows=[]
    b=sim16(ending38(v,**w),5,310,Corner27)
    if b.errors or b.leaks:return rows
    for t in [312.76,315.68,317.25,320.27]:
        for q in [(2,1),(4,3),(6,2)]:
            k=max(366.21,v[0]+124.3)
            m=(t,t+21.23,q,k)
            p=late39(pair,*m)
            a=fork34(b,p,430)
            d=stat36(a,(pair,m));d.update(clear=bool(a.victory()and not a.errors and not a.leaks and a.kills==57 and a.life==1))
            rows.append(d)
    return rows
def rate39(rows):
    print(len(rows),sum(d['clear']for d in rows),Counter([d['err'][0]['reason'] if d['err'] else int(d['t']//10)*10 for d in rows]))
    print(max(rows,key=lambda d:(d['clear'],rank36(d))))
if __name__=='__main__':
    jobs=inputs39()
    print('jobs',len(jobs))
    rows=[]
    with ProcessPoolExecutor(6)as ex:
        for out in ex.map(scan39,jobs[:45]):
            rows+=out
            if not len(rows)%60:save('v8_ey39',rows)
    save('v8_ey39',rows);rate39(rows)
