from pathlib import Path
import cv2,imageio_ffmpeg,subprocess
d=Path(__file__).resolve().parent
src=d.parents[3]/'tmp/cc/film/D02/battle.mp4'
for name,a,b,fps in [('slow',8290,8529,10),('full',8054,8820,30)]:
 out=d/f'D02_{name}.mp4'
 filt='null' if name=='full' else 'crop=640:320:560:40,scale=1280:640:flags=lanczos'
 subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-ss',str(a/30),'-i',str(src),'-frames:v',str(b-a+1),'-an','-vf',filt+',setpts=PTS*'+str(30//fps),'-r',str(fps),'-c:v','libx264','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],check=True)
 v=cv2.VideoCapture(str(out))
 print(name,v.get(7),v.get(5))
 assert v.get(7)==b-a+1 and v.get(5)==fps
 v.set(1,8450-a)
 ok,f=v.read()
 ref=cv2.imread(str(d/'f8450.png'))
 if name=='slow':f=cv2.resize(f,(640,320));ref=ref[40:360,560:1200]
 print(cv2.absdiff(f,ref).mean())
 v.release()
