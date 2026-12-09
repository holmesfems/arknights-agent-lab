import sys,os,time,re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import picker as P, cv2
OUT=P.REPO+"/tmp/promo/apply/rotate"; os.makedirs(OUT,exist_ok=True)
def rn(be):
    im=P.grab(be); c=cv2.resize(im[60:110,1180:1340],None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(OUT+"/rn.png",c); t=P.tx(P.ocr_boxes([OUT+"/rn.png"])[0])
    m=re.search(r"(\d+)\s*/\s*13",t); return (int(m.group(1)) if m else -1), im
def blue(im): px=im[480:560,1285:1325].reshape(-1,3).mean(0); return bool(px[0]>px[2]+50)
with P.open_backend(P.cfg) as be:
    for passno in range(2):
        for step in range(13):
            n,im=rn(be)
            st="already"
            if blue(im):
                be.click_rel(1304/1600,520/900,force=True); time.sleep(2.5)
                n2,im=rn(be)
                if n2==-1:   # 确认进行本次排班调整? (members pulled from another room)
                    cv2.imwrite(f"{OUT}/dialog_room{n:02d}_p{passno}.png",cv2.resize(im,None,fx=0.5,fy=0.5))
                    be.click_rel(1200/1600,852/900,force=True); time.sleep(2.5)
                    n2,im=rn(be); st="applied" if not blue(im) else "FAILED"
            cv2.imwrite(f"{OUT}/p{passno}_room{n:02d}.png",cv2.resize(im,None,fx=0.5,fy=0.5))
            print("P",passno,"room",n,st,flush=True)
            for _ in range(3):
                be.click_rel(1428/1600,417/900,force=True); time.sleep(2.5)
                n3,_=rn(be)
                if n3!=n: break
