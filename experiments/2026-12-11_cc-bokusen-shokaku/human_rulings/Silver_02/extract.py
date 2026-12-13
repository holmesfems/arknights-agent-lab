from pathlib import Path
import cv2,numpy as np,sys,base64,json
d=Path(__file__).resolve().parent
sys.path.insert(0,str(d.parents[1]))
import gauge
c=cv2.VideoCapture(str(d.parents[3]/'tmp/cc/silver7.mp4'))
assert c.get(5)==8
c.set(1,408)
a=[];series=[]
for i in range(408,476):
 ok,f=c.read()
 assert ok
 t=gauge.read_fill(f[:,:,::-1],1) if i==470 else 20
 q=cv2.resize(f[153:300,309:489],(360,294))
 series.append([i,round(t,2) if i==470 else "—",base64.b64encode(cv2.imencode('.png',q)[1]).decode()])
 if i not in [419,440,442,443,444,445,446,450,470]:continue
 cv2.imwrite(str(d/f'f{i}.png'),f)
 u=cv2.copyMakeBorder(q,32,3,3,3,cv2.BORDER_CONSTANT,value=(38,25,15))
 cv2.putText(u,(f'f{i}   ~{t:.2f}s' if i==470 else f'f{i}'),(8,22),0,.57,(255,255,255),1,cv2.LINE_AA)
 a.append(u)
cv2.imwrite(str(d/'sequence.png'),np.vstack([np.hstack(a[i:i+3]) for i in (0,3,6)]))
c.release()
(d/'viewer.html').write_text("""<!doctype html><meta charset=utf-8><title>silver7</title><style>body{background:#101d2c;color:white;text-align:center;font:18px sans-serif}img{width:min(93vw,1000px)}button{font-size:18px;padding:9px}input{width:40vw}</style><p>silver7　上段の表示は録画フレーム番号と推定戦闘秒。</p><button onclick="step(-1)">◀</button> <button id="btn">¼速再生</button> <button onclick="step(1)">▶</button> <input type=range min=0 value=35><output></output><p><img></p><script>const data="""+json.dumps(series)+""";let tm;const s=document.querySelector("input");s.max=data.length-1;function show(){let [i,t,p]=data[s.value];document.querySelector("output").textContent=" f"+i+"  約"+t+"秒";document.querySelector("img").src="data:image/png;base64,"+p}function step(n){s.value=(+s.value+n+data.length)%data.length;show()}s.oninput=show;btn.onclick=()=>{if(tm){clearInterval(tm);tm=null;btn.textContent="¼速再生"}else{tm=setInterval(()=>step(1),4000/8);btn.textContent="停止"}};show()</script>""",encoding='utf8')







