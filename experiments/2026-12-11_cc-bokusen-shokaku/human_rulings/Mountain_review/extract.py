from pathlib import Path
import subprocess,csv,cv2,json,base64,imageio_ffmpeg
d=Path(__file__).resolve().parent
lab=d.parents[1]
ff=imageio_ffmpeg.get_ffmpeg_exe()
data={}
for n,src,start,end,fps,scale in [('D02','film/D02/battle.mp4',7390,7770,30,2),('water8','water8.mp4',1888,1967,8,1)]:
 p=lab.parents[1]/'tmp/cc'/src
 r=list(csv.DictReader((lab/'gemini_review_out/telemetry'/(n+'_telemetry_v2.csv')).open()))
 c=cv2.VideoCapture(str(p))
 assert c.get(5)==fps
 c.set(1,start)
 seq=[]
 for i in range(start,end+1):
  ok,f=c.read()
  assert ok and int(r[i]['frame'])==i
  a=f[0:190*scale,355*scale:705*scale]
  seq.append([i,r[i]['est_game_t'],base64.b64encode(cv2.imencode('.webp',a,[cv2.IMWRITE_WEBP_QUALITY,101])[1]).decode()])
 c.release()
 data[n]=[fps,seq]
 for mode,vf in [('full','null'),('zoom',f'crop={350*scale}:{190*scale}:{355*scale}:0,scale=1050:570:flags=lanczos')]:
  out=d/f'{n}_{mode}.mp4'
  subprocess.run([ff,'-loglevel','error','-y','-ss',str(start/fps),'-i',str(p),'-an','-frames:v',str(len(seq)),'-vf',vf,'-c:v','libx264','-crf','14','-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],check=True)
  cap=cv2.VideoCapture(str(out));print(n,mode,cap.get(7),len(seq),flush=True);assert int(cap.get(7))==len(seq);cap.release()
(d/'viewer.html').write_text((d/'template.html').read_text(encoding='utf8').replace('/*DATA*/',json.dumps(data)),encoding='utf8')
