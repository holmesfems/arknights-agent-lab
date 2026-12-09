import json,cv2,numpy as np,sys
R=sys.argv[1]
c=json.load(open(R+'/cards.json',encoding='utf-8'))
P={p['file']:cv2.imread(R+'/'+p['file']) for p in json.load(open(R+'/pages.json'))}
def digits(x):
    im=P[x['page']]; L=x['x']; dy=x['row']*350
    g=cv2.cvtColor(im[350+dy:388+dy, L+14:L+64],cv2.COLOR_BGR2GRAY)
    _,b=cv2.threshold(g,170,255,cv2.THRESH_BINARY)
    n,lab,st,_=cv2.connectedComponentsWithStats(b)
    comps=[i for i in range(1,n) if st[i,3]>=18 and st[i,4]>=25]
    comps.sort(key=lambda i:st[i,0])
    out=[]
    for i in comps:
        X,Y,W,H,_=st[i]; m=(lab[Y:Y+H,X:X+W]==i).astype(np.uint8)*255
        out.append(cv2.resize(m,(16,24)).astype(np.float32)/255)
    return out
samples={}
for x in c:
    if x['level'] is None: continue
    ds=digits(x); s=str(x['level'])
    if len(ds)!=len(s): continue
    for ch,d in zip(s,ds): samples.setdefault(ch,[]).append(d)
T={k:np.mean(v,0) for k,v in samples.items()}
print('templates',sorted(T), {k:len(v) for k,v in samples.items()})
for x in c:
    ds=digits(x); s=''
    for d in ds:
        k=min(T,key=lambda k:np.abs(T[k]-d).mean()); s+=k
    v=int(s) if s and 1<=int(s)<=90 else None
    x['level_tm']=v
    if x['level'] is not None and v!=x['level']: print('disagree',x['key'],x['level'],v)
    x['level']=v
json.dump(c,open(R+'/cards.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
print([x['level'] for x in c])
