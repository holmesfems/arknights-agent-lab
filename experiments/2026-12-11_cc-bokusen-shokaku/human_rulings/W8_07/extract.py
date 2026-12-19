"""Frame evidence only. Run from the experiment directory."""
from pathlib import Path
import cv2,numpy as np,csv,base64,json
d=Path(__file__).resolve().parent
lab=d.parents[1]
r=list(csv.DictReader((lab/'gemini_review_out/telemetry/water8_telemetry_v2.csv').open()))
v=cv2.VideoCapture(str(lab.parents[1]/'tmp/cc/water8.mp4'))
v.set(1,1600)
a=[]; series=[]
for i in range(1600,1690):
    ok,f=v.read()
    assert ok and int(r[i]['frame'])==i
    t=r[i]['est_game_t']
    q=cv2.resize(f[113:280,247:523],(552,334))
    if i in (1981,1983,2044,1689):cv2.imwrite(str(d/f'f{i}.png'),f)

    if i not in [1605,1647,1654,1664,1674,1685]:continue
    cv2.imwrite(str(d/f'f{i}.png'),f)
    pane=cv2.copyMakeBorder(q,34,4,3,3,cv2.BORDER_CONSTANT,value=(36,26,20))
    cv2.putText(pane,f'f{i}   ~{float(t):.2f}s',(10,24),0,.61,(255,255,255),1,cv2.LINE_AA)
    a.append(pane)
v.release()
cv2.imwrite(str(d/'sequence.png'),np.vstack([np.hstack(a[j:j+2]) for j in (0,2,4)]))
from pathlib import Path
import cv2,imageio_ffmpeg,subprocess
d=Path(__file__).resolve().parent
src=d.parents[3]/'tmp/cc/water8.mp4'
for name,a,b,fps in [('slow',1600,1689,2),('full',1600,1689,8)]:
 out=d/f'W8_{name}.mp4'
 filt='null' if name=='full' else 'crop=320:180:230:108,scale=960:540:flags=lanczos'
 subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-ss',str(a/8),'-i',str(src),'-frames:v',str(b-a+1),'-an','-vf',filt+',setpts=PTS*'+str(8//fps),'-r',str(fps),'-c:v','libx264','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],check=True)
 v=cv2.VideoCapture(str(out))
 print(name,v.get(7),v.get(5))
 assert v.get(7)==b-a+1 and v.get(5)==fps
 v.set(1,1654-a)
 ok,f=v.read()
 ref=cv2.imread(str(d/'f1654.png'))
 if name=='slow':f=cv2.resize(f,(320,180));ref=ref[108:288,230:550]
 print(cv2.absdiff(f,ref).mean())
 v.release()
