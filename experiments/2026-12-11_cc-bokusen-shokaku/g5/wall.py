"""Refine the last visible wall sample using the revealed underlying glyph."""
from compare import load
from observe import cv,np,grab,video,read_fill,OUT,save

def face(im):
    return cv.cvtColor(im[166:212,907:966],cv.COLOR_BGR2GRAY)

def transition(data,ref):
    last=max((o for o in data if 140<o['t']<152 and 'wall' in o['cells']),key=lambda o:o['t'])
    cap=video(last['part'])
    cap.set(1,last['f'])
    before=None
    try:
        for f in range(last['f'],last['f']+180):
            ok,im=cap.read()
            if not ok: break
            if im[79:106,445:1155,2].max()<190:
                before=None
                continue
            t=round(float(read_fill(im[:,:,::-1],4)),3)
            glyph=cv.matchTemplate(face(im),ref,cv.TM_CCOEFF_NORMED).item()
            area=im[160:200,920:956]
            if (area.min(2)>143).mean()>.85:
                before=(f,t,im)
            elif before and f==before[0]+1 and glyph>.72 and 0<=t-before[1]<.25:
                pair=[]
                for i,g,img in [before,(f,t,im)]:
                    tile=img[75:262,827:1135].copy()
                    cv.rectangle(tile,(0,0),(308,24),(0,0,0),-1)
                    cv.putText(tile,f"{last['part']} f{i}  ~{g:.2f}s",(6,18),0,.52,(240,240,240),1,cv.LINE_AA)
                    pair.append(tile)
                return dict(part=last['part'],frames=[before[0],f],gauge=[before[1],t],match=round(glyph,3)),np.hstack(pair)
    finally: cap.release()
    return None,np.zeros((187,616,3),np.uint8)

if __name__=='__main__':
    ref=face(grab('G3A14b',422))
    results={};pics=[]
    for name in ('G3A14','G3A15','G3A16','G3A18'):
        results[name],pic=transition(load(name),ref)
        pics.append(pic)
    print(results)
    save('wall.json',results)
    assert cv.imwrite(str(OUT/'wall.jpg'),np.vstack(pics))

