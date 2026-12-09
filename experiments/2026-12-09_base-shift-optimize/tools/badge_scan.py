import sys,os,time,json,re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import picker as P, cv2, numpy as np
OUT=P.REPO+"/tmp/promo/apply/before"; os.makedirs(OUT,exist_ok=True)
BADGE_Y=[(100,135),(452,487)]; STAT_Y=[(265,310),(615,660)]
res={}
def badge_text(img,L,r):
    out=[]
    for (y0,y1),nm in ((BADGE_Y[r],"b"),(STAT_Y[r],"s")):
        c=img[y0:y1, L+5:L+170]
        c=cv2.resize(c,None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC)
        c=cv2.copyMakeBorder(c,20,20,20,20,cv2.BORDER_REPLICATE)
        p=f"{OUT}/_{nm}_{L}_{r}.png"; cv2.imwrite(p,c); out.append(p)
    return out
with P.open_backend(P.cfg) as be:
    be.click_rel(640/1600,517/900,force=True); time.sleep(2.5)
    P.to_start(be); img=P.grab(be); off=0
    for page in range(50):
        cards=P.read_cards(img,off,f"bs{page}")
        paths=[]; 
        for c in cards: paths+=badge_text(img,c["L"],c["row"])
        txt=[P.tx(o) for o in P.ocr_boxes(paths)]
        for i,c in enumerate(cards):
            b,s=txt[2*i],txt[2*i+1]
            key=(c["name"] or c["ocr"])
            res.setdefault(key,{"ocr":c["ocr"],"badge":b,"status":s,"page":page})
        cv2.imwrite(f"{OUT}/p{page:02d}.png",cv2.resize(img,None,fx=0.4,fy=0.4))
        print(page,[(c["name"] or c["ocr"],txt[2*i],txt[2*i+1]) for i,c in enumerate(cards)],flush=True)
        be.drag_rel(1450/1600,560/900,650/1600,560/900,duration_ms=1400,end_hold_ms=350,force=True)
        time.sleep(0.6); cur=P.grab(be); dx,sc=P.shift_between(img,cur)
        if dx<5: break
        off+=dx; img=cur
    be.click_rel(55/1600,47/900,force=True); time.sleep(2)
json.dump(res,open(OUT+"/badges.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
