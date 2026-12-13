from pathlib import Path
import cv2,csv,numpy as np
d=Path(__file__).resolve().parent
r=list(csv.DictReader((d.parents[1]/'gemini_review_out/telemetry/D02_telemetry_v2.csv').open()))
c=cv2.VideoCapture(str(d.parents[3]/'tmp/cc/film/D02/battle.mp4'))
c.set(1,7600)
a=[]
for i in range(7600,7717):
 ok,f=c.read()
 assert ok and int(r[i]['frame'])==i
 if i not in [7600,7601,7602,7709,7715,7716]:continue
 cv2.imwrite(str(d/f'f{i}.png'),f)
 q=f[60:351,812:1184]
 u=cv2.copyMakeBorder(q,32,3,3,3,cv2.BORDER_CONSTANT,value=(38,25,15))
 cv2.putText(u,f'f{i}   ~{float(r[i]["est_game_t"]):.2f}s',(8,22),0,.57,(255,255,255),1,cv2.LINE_AA)
 a.append(u)
cv2.imwrite(str(d/'kick.png'),np.vstack([np.hstack(a[:3]),np.hstack(a[3:])]))
c.release()
