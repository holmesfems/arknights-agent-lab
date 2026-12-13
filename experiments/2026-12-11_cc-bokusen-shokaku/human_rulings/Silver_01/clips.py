from pathlib import Path
import cv2,imageio_ffmpeg,subprocess,sys
d=Path(__file__).resolve().parent
sys.path.insert(0,str(d.parents[1]))
import gauge
src=d.parents[3]/'tmp/cc/silver7.mp4'
c=cv2.VideoCapture(str(src))
assert c.get(5)==8
for name,a,b,fps in [('full',468,663,8),('zoom',468,663,8),('slow',546,630,4)]:
 out=d/f'silver7_{name}.mp4'
 p=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','800x450','-r',str(fps),'-i','-','-an','-vf','null' if name=='full' else 'crop=320:220:156:24,scale=960:660:flags=lanczos','-c:v','libx264','-crf','13','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
 c.set(1,a)
 for i in range(a,b+1):
  ok,f=c.read()
  assert ok
  if i in [a,591,b]:print(i,gauge.read_fill(f[:,:,::-1],1))
  p.stdin.write(f.tobytes())
 p.stdin.close()
 assert p.wait()==0
 v=cv2.VideoCapture(str(out))
 assert v.get(7)==b-a+1 and v.get(5)==fps
 v.set(1,591-a)
 ok,f=v.read()
 assert ok
 if name=='zoom':cv2.imwrite(str(d/'preview.jpg'),cv2.resize(f,(480,330)))
 print(name,v.get(7)/fps)
 v.release()
c.release()
