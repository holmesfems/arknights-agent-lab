"""Test DP at t215-220 with matched prefix states. Conditional timing grid."""
from timing43 import *
def p44(cfg,exit=188.69,ex=186.17,ct=215.84,knife=212.12,start=208.9,**kw):
    kind,seed,et,kl=cfg
    return p43(kind,et=et,kl=kl,exit=exit,ex=ex,ct=ct,knife=knife,start=start,**kw)
def evaluate44(cfg):
    seed=cfg[1]
    b=sim16(p44(cfg),seed,185,Corner27)
    if b.errors or b.leaks:return []
    rows=[]
    for x in (188.57,188.69,188.8,188.93):
        p=p44(cfg,exit=x)
        a=fork34(b,p,208)
        if a.errors or a.leaks:
            rows.append(stat36(a,(cfg,x)));continue
        for start,t in [(208.9,212.18),(209.33,212.3),(209.99,212.91)]:
            u=fork34(a,p44(cfg,exit=x,start=start,knife=t),215.4)
            if u.errors or u.leaks:continue
            for ct in (215.87,216.35,217.05,218.05):
                d=fork34(u,p44(cfg,exit=x,start=start,knife=t,ct=ct),250)
                r=stat36(d,(cfg,x,start,t,ct))
                r.update(cred=u.dp,ledger=[(round(z['action']['t'],2),z['before']['dp'])for z in d.actions if 206<z['action']['t']<240])
                rows.append(r)
                if d.errors and d.t==ct:continue
                if d.t<ct:break
    return rows
def list44():
    rows=json.loads(Path('v8_timing43.json').read_text(encoding='utf8'))
    return [q['v']for q in rows if q['t']>=215.82]
def report44(rows):
    print(len(rows),Counter((int(d['t']//10),d['err'][0]['reason']if d['err']else '')for d in rows))
    print(Counter((q['v'][1],q['v'][2])for q in rows if q['t']>243))
    print(max(rows,key=rank40))
if __name__=='__main__':
    jobs=list44()
    random.Random(44).shuffle(jobs)
    rows=[]
    with ProcessPoolExecutor(6)as ex:
        for n,group in enumerate(ex.map(evaluate44,jobs)):
            rows+=group
            if not n%5:save('v8_gate44',rows)
    save('v8_gate44',rows);report44(rows)
