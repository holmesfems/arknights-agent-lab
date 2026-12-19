"""Look for an Ines bind that delays the horizontal bird until a late cat.
Keep the manually measured JP deployment costs. No HP or position overrides.
"""
from heal24 import *
def v25(*,iv=75.,ct=77.38,it4=108.92,kt=106.27,io=123.03,bt=123.59,c3=126.55,
        m=132.44,a=134.15,hold=138.23,end=141.2,et=142.47,early2=150.83,
        c4=172.33,late=170.9,**kw):
    return plan23(**dict(dict(it=iv,ct=ct,it4=it4,kt=kt,retire=io,bt=bt,c3=c3,m2=m,
                    a2=a,hold=hold,end3=end,ee=et,ash2=early2,c4=c4,late=late),**kw))
def flock25(v):
    i,ct,z=v
    p=v25(iv=i,ct=ct,it4=z)
    b=sim16(p,0,139.4,OnPrint)
    hp20=b.enemies.get(20,{}).get('hp')
    f=next((l['t']for l in b.log if l.get('target')==20 and l.get('source')==INES),None)
    return dict(v=v,t=round(b.t,3),dp=[x['before']['dp']for x in b.actions if x['action']['t']in (98.15,123.03)],
       bind=f or 0,err=b.errors[:1],dead=b.deaths,hp=hp20,
       cat=[l['targets']for l in b.log if l['event']=='trigger_cat'and l['t']>120],k=b.kills,
       killed=[l['id']for l in b.log if l['event']=='kill' and l['id']<57 and l['t']>100])
if __name__=='__main__':
    jobs=[(i,ct,z)for i,ct,z in product([71.54,73.,74.5,75.11,75.88,76.46,77.49],
           [77.37,77.68,78.3],[107.7,108.1,108.55,108.87,109.11,109.37,109.61,109.8])if z>i+32.1 and abs(i-ct)>.1]
    with ProcessPoolExecutor(6)as pool:rows=list(pool.map(flock25,jobs,chunksize=2))
    save('v8_flock25',rows)
    valid=[l for l in rows if not l['err'] and not l['dead']]
    print(len(rows),len(valid),Counter(int(l['bind'])for l in valid), Counter(l['k']for l in valid))
    for l in sorted(valid,key=lambda x:(20 in x['killed'],x['k'],x['bind']),reverse=True)[:3]:print(l)
