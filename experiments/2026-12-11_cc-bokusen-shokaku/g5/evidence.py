"""Make a compact review sheet from archived images. Lines are measurements, not hitboxes."""
from compare import load,select
from observe import cv,np,grab,OUT,PASSES

def card(o,xy,tag):
    x,y=xy
    img=grab(o['part'],o['f'])[y:y+160,x:x+290].copy()
    if tag=='x':
        u,v,z,_=o['body']
        cv.drawMarker(img,(u-x,v-y),(0,255,255),cv.MARKER_CROSS,17,2)
        tag=f'x~{z:.2f}'
    elif tag=='D':
        cv.rectangle(img,(702-x,415-y),(792-x,490-y),(0,255,255),1)
    else:
        cv.rectangle(img,(908-x,151-y),(978-x,203-y),(0,255,255),1)
    strip=np.zeros((26,290,3),np.uint8)
    cv.putText(strip,f"{o['part']} f{o['f']}   {o['t']:.2f}s  {tag}",(6,18),0,.48,(240,240,240),1,cv.LINE_AA)
    return np.vstack((strip,img))

def sheet(name):
    data=load(name)
    pics=[]
    for s in PASSES:
        z=select(data,s)
        pics.append(card(min(z,key=lambda o:abs(o['t']-s-4.4)),(980,94),'x') if z else np.zeros((186,290,3),np.uint8))
    empty=next(o for o in data if 117.2<o['t']<118 and o['cells'].get('D')=='Empty')
    wall=max((o for o in data if o['cells'].get('wall') and 140<o['t']<152),key=lambda o:o['t'])
    return np.hstack(pics+[card(empty,(626,353),'D'),card(wall,(807,95),'wall')])

if __name__=='__main__':
    assert cv.imwrite(str(OUT/'audit.jpg'),np.vstack([sheet(n) for n in ('G3A14','G3A15','G3A16','G3A18')]))

