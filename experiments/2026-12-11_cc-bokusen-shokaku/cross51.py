"""Last return of Ines. Avoid leaving the lower right lane from t280 to t290.
Look separately at the clock for the next DP/skill, and the next upper blocker."""
from paired50 import *
def cross51(pre=best48,*,out=MANTRA,at=293.46,pos=(3,0,'right'),nextout=INES,ash=306.1,sa=(3,0,'right'),k5=None,c7=311.3,seventh=(2,0),a5=None,e4=None,i7=None,eb=272.97,**extra):
    p=cover48(**dict(pre,eb=eb,**extra))
    ev=p['events']
    if at:ev.extend([ret(at,out),dep(at+.04,INES,*pos),skill(at+.17,INES,2)])
    if ash:
        ev.extend([ret(ash,nextout),dep(ash+.04,ASH,*sa),skill(ash+.17,ASH)])
    if k5 is None:k5=max(302.01,pre['k']+64.71)
    if k5:ev.append(skill(k5,KAL,2))
    if c7:ev.append(dev(c7,'Cat',*seventh))
    if a5 is None and ASC not in [out,nextout]:a5=pre['s']+55.28
    if a5:ev.append(skill(a5,ASC,2))
    if e4 is None:e4=eb+55.36
    if e4:ev.append(skill(e4,E,2))
    if i7:ev.append(skill(i7,INES,2))
    ev.sort(key=lambda v:v['t'])
    return p
def stat51(b,v):
    r=stat36(b,v)
    r.update(dp=b.dp,clear=bool(b.victory() and not b.errors and not b.leaks and b.kills==57 and b.life==1))
    return r
def alive51(b):return not b.errors and not b.leaks and not b.victory()
def run51(param):
    seed,pre=param
    a=sim16(cross51(pre),seed,285,Corner27)
    rows=[]
    if not alive51(a):return []
    for t in (286.34,289.63,291.72,293.46,294.98):
        for pos in ((3,0,'right'),(6,0,'left'),(3,1,'right')):
            opt=dict(pre=pre,at=t,pos=pos)
            b=fork34(a,cross51(**opt),297)
            if not alive51(b) or INES not in b.units:
                rows.append(stat51(b,(seed,opt)));continue
            for az,sa in [(INES,(3,0,'right')),(ASC,(6,1,'left')),(INES,(6,0,'left'))]:
                if az==ASC and ASC not in b.units:continue
                for nt in (298.95,303.93,308.21):
                    o=dict(opt,ash=nt,nextout=az,sa=sa,i7=None if az==INES else t+33.4)
                    d=fork34(b,cross51(**o),368)
                    rows.append(stat51(d,(seed,o)))
    return rows
def cases51():
    r=json.loads(Path('v8_cover48.json').read_text(encoding='utf8'))
    return [d['v'] for d in sorted(r,key=rank48,reverse=True) if d['t']>=295 and len(d['dead'])==1 and not d['err']]
def read51(name):return json.loads(Path('v8_'+name+'.json').read_text(encoding='utf8'))
def brief51(rows):
    if not rows:return
    print(len(rows),sum(r['clear']for r in rows),Counter(d['err'][0]['reason'] if d['err'] else (int(d['t']//10)*10,d['leak'][0][0] if d['leak'] else '-') for d in rows).most_common(13))
    print(max(rows,key=rank36))
if __name__=='__main__':
    rows=[]
    with ProcessPoolExecutor(5) as ex:
        for group in ex.map(run51,cases51()):
            rows+=group
            if rows:save('v8_cross51',rows)
    brief51(rows)
