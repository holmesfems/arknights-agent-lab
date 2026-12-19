import numpy as np,cv2
c=cv2.VideoCapture('F:/home/downloads/39790707508-1-192.mp4')
rows=[]
last=None
for i in range(22482):
    if not c.grab():break
    if i%30:continue
    im=c.retrieve()[1][606:701]
    b,g,r=cv2.split(im)
    mask=(b>155)&(g>95)&(r<85)
    if mask.sum()<500 or last is not None and (last^mask).sum()<max(1000,mask.sum()*.44):continue
    last=mask
    img=cv2.resize(((b>140)&(g>85)&(r<95)).astype('uint8')*255,(930,69))
    cv2.putText(img,str(i//30),(0,14),0,.46,255)
    rows.append(img)
    if len(rows)==19:
        cv2.imwrite('sub'+str(i//30)+'.png',np.vstack(rows));rows=[]
if rows:cv2.imwrite('sublast.png',np.vstack(rows))
