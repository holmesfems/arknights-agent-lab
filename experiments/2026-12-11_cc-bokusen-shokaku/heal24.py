"""Separate test of the second and third S2 volleys on the upper lane."""
from lategame23 import *
def vary(k):
    kt,lag,slot,c4,hold,m,a,ee=k
    return dict(kt=kt,late=max(kt+64.57,lag),slot=slot,c4=c4,hold=hold,
           m2=m,a2=a,end3=ee)
def trial24(k,model=OnPrint,seed=0):
    p=plan23(**vary(k))
    b=sim16(p,seed,245,model)
    return outcome23(b,k)
def rate24(row):
    loss=sum(row['d'].get(n,999)<207 for n in (TRAG,ASC,KAL,E))
    return (not row['e'],row['birds'],row['t']>222,-loss,len(row['kills']),row['t'],row['k'])
if __name__=='__main__':
    jobs=list(product([98.54,102.5,103.51,104.25,104.83,105.48,106.04,106.58,107.1,108.27],
                      [163.,170.1],[2,3],[168.8,172.33,175.44],[136.36,138.23],
                      [128.85],[129.46,131.29],[139.46,141.08]))
    jobs=[k for k in jobs if max(k[0]+64.57,k[1])<k[3]-.28 and (k[4]>138 or k[-1]<140)]
    random.Random(2).shuffle(jobs)
    with ProcessPoolExecutor(6)as ex:
        rows=[]
        for x in ex.map(trial24,jobs,chunksize=2):
            rows.append(x)
            if len(rows)%70==0:save('v8_heal24',rows)
    save('v8_heal24',rows)
    for slot in (2,3):
        sub=[r for r in rows if r['v'][2]==slot]
        print(slot,len(sub),Counter(int(r['t']//10)for r in sub))
        for r in sorted(sub,key=rate24,reverse=True)[:2]:print(r)
