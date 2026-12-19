"""Return Ines near t282 to bind the westbound pair and fund the last SilverAsh."""
from debt45 import *
def p46(*,initial=ASC,at=281.72,io=(3,0,'right'),ash=294.42,sa=(6,1,'left'),k5=304.34,cat7=313.24,seven=(2,0),e4=328.3,i7=315.44,more=True,**kw):
    p=make45(2,**kw)
    a=p['events']=[s for s in p['events'] if s['t']<278]
    a.extend([ret(at,initial),dep(at+.04,INES,*io),skill(at+.17,INES,2)])
    if ash:
        a.extend([ret(ash,MANTRA if initial==ASC else ASC),dep(ash+.05,ASH,*sa),skill(ash+.18,ASH)])
    if k5:a.append(skill(k5,KAL,2))
    if cat7:a.append(dev(cat7,'Cat',*seven))
    if e4:a.append(skill(e4,E,2))
    if i7:a.append(skill(i7,INES,2))
    if more:a.extend([skill(370.02,KAL,2),skill(385,E,2)])
    a.sort(key=lambda s:s['t'])
    return p
def seeds46():
    rows=json.loads(Path('v8_debt45.json').read_text(encoding='utf8'))
    return [(r['v'][1],r['v'][2])for r in rows if r['t']>=248 and r['v'][0]==2 and not r['err']]
def check46(job):
    seed,exit=job
    base=sim16(p46(exit=exit),seed,243,Corner27)
    rows=[]
    for k in (241.64,):
        for s in (257.34,262.2,267.54):
            p=dict(k=k,s=s,exit=exit)
            b=fork34(base,p46(**p),263)
            if b.leaks or b.errors:continue
            for ct,pos in [(265.32,(7,2)),(267.33,(7,2)),(265.33,(7,0)),(268.11,(7,3))]:
                plan=dict(p,c6=ct,dest=pos)
                c=fork34(b,p46(**plan),281)
                if c.errors or c.leaks or TRAG not in c.units:continue
                for t,initial in [(281.78,ASC),(282.91,ASC),(286.2,MANTRA)]:
                    for ash in [294.45,298.4]:
                        opt=dict(plan,initial=initial,at=t,ash=ash,i7=t+32.67)
                        d=fork34(c,p46(**opt),360)
                        rows.append(stat36(d,(seed,opt)))
    return rows
if __name__=='__main__':
    rows=[]
    with ProcessPoolExecutor(5)as pool:
        for group in pool.map(check46,seeds46()):
            rows+=group;save('v8_ines46',rows)
    report38(rows)
