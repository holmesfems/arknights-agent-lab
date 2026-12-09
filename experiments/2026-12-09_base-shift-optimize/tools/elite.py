import json,cv2,numpy as np,sys
R=sys.argv[1]
c=json.load(open(R+'/cards.json',encoding='utf-8'))
P={p['file']:cv2.imread(R+'/'+p['file']) for p in json.load(open(R+'/pages.json'))}
def icon(x):
    im=P[x['page']]; L=x['x']; dy=x['row']*350
    g=cv2.cvtColor(im[285+dy:340+dy, L:L+70],cv2.COLOR_BGR2HSV)
    return ((g[:,:,1]<40)&(g[:,:,2]>215)).astype(np.float32)
T={2:icon(c[0]),1:icon(c[28])}
for i,x in enumerate(c):
    m=icon(x); sc={}
    for e,t in T.items():
        r=cv2.matchTemplate(m,t[5:-5,5:-5],cv2.TM_CCORR_NORMED); sc[e]=float(r.max())
    x['elite_scores']={k:round(v,3) for k,v in sc.items()}
    best=max(sc,key=sc.get)
    x['elite']=best if sc[best]>0.75 else 0
    if sc[2]>0.75 and sc[1]>0.75: x['elite']=2 if sc[2]-sc[1]>0.02 else 1
json.dump(c,open(R+'/cards.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
print(''.join(str(x['elite']) for x in c))
