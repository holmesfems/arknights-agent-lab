"""Frame evidence only. Run from the experiment directory."""
from pathlib import Path
import cv2,numpy as np,csv,base64,json
d=Path(__file__).resolve().parent
lab=d.parents[1]
r=list(csv.DictReader((lab/'gemini_review_out/telemetry/D02_telemetry_v2.csv').open()))
v=cv2.VideoCapture(str(lab.parents[1]/'tmp/cc/film/D02/battle.mp4'))
v.set(1,7155)
a=[]; series=[]
for i in range(7155,7226):
    ok,f=v.read()
    assert ok and int(r[i]['frame'])==i
    t=r[i]['est_game_t']
    q=cv2.resize(f[275:555,630:1050],(504,336),interpolation=cv2.INTER_LINEAR)

    if i not in [7167,7175,7195,7200,7208,7216]:continue
    cv2.imwrite(str(d/f'f{i}.png'),f)
    pane=cv2.copyMakeBorder(q,34,4,3,3,cv2.BORDER_CONSTANT,value=(36,26,20))
    cv2.putText(pane,f'f{i}   {t}',(10,24),0,.61,(255,255,255),1,cv2.LINE_AA)
    a.append(pane)
v.release()
cv2.imwrite(str(d/'sequence.png'),np.vstack([np.hstack(a[j:j+2]) for j in (0,2,4)]))
from pathlib import Path
import cv2,imageio_ffmpeg,subprocess
d=Path(__file__).resolve().parent
src=d.parents[3]/'tmp/cc/film/D02/battle.mp4'
for name,a,b,fps in [('slow',7155,7225,5),('full',7155,7225,30)]:
 out=d/f'D02_{name}.mp4'
 filt='null' if name=='full' else 'crop=640:320:610:270,scale=1280:640:flags=lanczos'
 subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-ss',str(a/30),'-i',str(src),'-frames:v',str(b-a+1),'-an','-vf',filt+',setpts=PTS*'+str(30//fps),'-r',str(fps),'-c:v','libx264','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],check=True)
 v=cv2.VideoCapture(str(out))
 print(name,v.get(7),v.get(5))
 assert v.get(7)==b-a+1 and v.get(5)==fps
 v.set(1,7200-a)
 ok,f=v.read()
 ref=cv2.imread(str(d/'f7200.png'))
 if name=='slow':f=cv2.resize(f,(640,320));ref=ref[270:590,610:1250]
 print(cv2.absdiff(f,ref).mean())
 v.release()
