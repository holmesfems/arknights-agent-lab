"""Match the observed windup; vary first contact, keeping the blocker
at (6, 0). Do not include conditional branches in the win-rate sample."""
from contact58 import *
def trials59(job):
    hold,seed=job
    out=[]
    common=dict(hold=hold,leave=188.79,enter=185.98,ac=191.17)
    a=sim16(plan58(**common),seed,103.,Pulse58)
    if not alive51(a):return [dict(v=[hold,seed],err=a.errors,leak=a.leaks,t=a.t)]
    for kt in (104.70,106.1,106.34,106.61,106.97,107.46):
        p=plan58(**common,kt=kt)
        b=fork34(a,p,123.70)
        if not alive51(b):continue
        for bp in (123.83,125.38,126.95,128.06,129.61):
            p=plan58(**common,kt=kt,bp=bp)
            z=fork34(b,p,216)
            info=stat51(z,[int(hold),seed,kt,bp])
            info.update(first=next((l['target']for l in z.log if l['event']=='medic_fire'and l['t']>103),None),
                shift=[l['dst'][0]-6 for l in z.log if l['event']=='contact_shift'and l['unit']==BAG and l['t']<140],
                block=[l['id']for l in z.log if l['event']=='block'and l['name']==BAG and 120<l['t']<140])
            out.append(info)
    return out
def show59(rows):
    print('N',len(rows))
    d={}
    for r in rows:
        if len(r['v'])!=4:continue
        h,n,k,b=r['v'];d.setdefault((h,k,b),[]).append(r)
    for (h,k,b),arr in d.items():
        r=arr[0];m='-' if not r['shift'] else 'R' if r['shift'][0]>0 else 'L'
        print(h,k,b,r['first'],r['block'],m,len(arr),*(sum(r['t']>=t for r in arr) for t in (145,167.82,183,198,209)),Counter(r['err'][0]['reason']if r['err']else str(r['leak'][0][0]) if r['leak']else 'pass' for r in arr).most_common(1))
if __name__=='__main__':
    rows=[]
    with ProcessPoolExecutor(5) as pool:
        for a in pool.map(trials59,[(h,s) for s in range(8)for h in (False,True)]):
            rows+=a;save('v8_contact59',rows)
    show59(rows)
