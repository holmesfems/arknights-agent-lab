"""Recover visual provenance; frame numbers are indices in the local 4 fps clip."""
import sys

import cv2
import numpy as np

from rebuild import LAB, OUT, VIDEO, save

sys.path.insert(0,str(LAB))
import gauge


def frame(index):
    cap.set(cv2.CAP_PROP_POS_FRAMES,index)
    ok,img = cap.read()
    if not ok:
        raise ValueError(index)
    return img


def sheet(indices,rows,cols,roi,path):
    results = []
    for i in indices:
        tile = roi(frame(i)).copy()
        cv2.putText(tile,str(i//4 if path in ("cards.png","dp.png") else i),
                    (0,13),0,.34,(0,255,0))
        results.append(tile)
    assert rows*cols==len(results)
    out = np.vstack([np.hstack(results[j:j+cols]) for j in range(0,len(results),cols)])
    cv2.imwrite(str(OUT/path),out)


if __name__=="__main__":
    cap = cv2.VideoCapture(str(VIDEO))
    assert cap.get(cv2.CAP_PROP_FPS)==4
    try:
        for sec in [0,11,16,26,30,33,35,40,50,75,80,90,100,110]:
            cv2.imwrite(str(OUT/f"f{sec}.jpg"),frame(4*sec))
        for i in [1878,1888,1891,1892,1900,1940]:
            cv2.imwrite(str(OUT/f"f{i}.jpg"),frame(i))
        cv2.imwrite(str(OUT/"ascalon.png"),np.hstack([frame(t)[:,:240] for t in (951,953,955,957,959)]))
        times = [14,26,31,40,58,92,101,202,208,226,238,294,300,307,323,327,330,373,402,409,455,475]
        sheet([4*t for t in times],22,1,lambda f:f[355:421],"cards.png")
        sheet(range(0,1920,4),24,20,lambda f:f[307:338,725:800],"dp.png")
        times = [26,35,40,47,59,71,93,100,226,238,307,323,328,374,457,473]
        sheet([4*t+i for t in times for i in range(8)],16,8,
              lambda f:f[306:360,710:800],"signs.png")
        sheet([105,109,112,116,140,144,148,149,159,161,189,238,239,240,241,242,287,374],
              6,3,lambda f:np.hstack([f[295:360,690:800],f[:65,650:800]]),"negatives.png")
        sheet(range(1864,1897),11,3,lambda f:f[0:60,292:494],"finish.png")
    finally:
        cap.release()
    t,roi = gauge.extract(VIDEO)
    x = gauge.cursor(roi,t,VIDEO)
    # Post-300 print. Compare last clear after the eighth two-second drain.
    save("finish.json",[dict(frame=i,video_nominal_s=float(t[i]),cursor_px=int(x[i]),
               estimated_game_s=round(302+(float(x[i])-14)*38/555,3)) for i in range(1858,1904)])

