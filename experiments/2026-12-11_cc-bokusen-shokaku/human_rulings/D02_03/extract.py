"""Frame evidence only. Run from the experiment directory."""
from pathlib import Path
import cv2,numpy as np,csv,base64,json
d=Path(__file__).resolve().parent
lab=d.parents[1]
r=list(csv.DictReader((lab/'gemini_review_out/telemetry/D02_telemetry_v2.csv').open()))
v=cv2.VideoCapture(str(lab.parents[1]/'tmp/cc/film/D02/battle.mp4'))
v.set(1,7709)
a=[]; series=[]
for i in range(7709,7876):
    ok,f=v.read()
    assert ok and int(r[i]['frame'])==i
    t=r[i]['est_game_t']
    q=f[86:375,793:1335]
    if not (7767<=i<7790 or 7815<=i<7834):
        series.append([i,t,base64.b64encode(cv2.imencode('.png',q)[1]).decode()])
    if i not in [7709,7755,7835,7851,7856,7875]:continue
    cv2.imwrite(str(d/f'f{i}.png'),f)
    pane=cv2.copyMakeBorder(q,34,4,3,3,cv2.BORDER_CONSTANT,value=(36,26,20))
    cv2.putText(pane,f'f{i}   ~{float(t):.2f}s',(10,24),0,.61,(255,255,255),1,cv2.LINE_AA)
    a.append(pane)
v.release()
cv2.imwrite(str(d/'sequence.png'),np.vstack([np.hstack(a[j:j+2]) for j in (0,2,4)]))
(d/'viewer.html').write_text("""<!doctype html><meta charset=utf-8><title>D02</title><style>body{background:#101d2c;color:white;text-align:center;font:18px sans-serif}img{width:min(93vw,1000px)}button{font-size:18px;padding:9px}input{width:40vw}</style><p>D02　上段の表示は録画フレーム番号と推定戦闘秒。停止区間の一部を省略。</p><button onclick="step(-1)">◀</button> <button id="btn">¼速再生</button> <button onclick="step(1)">▶</button> <input type=range min=0 value=100><output></output><p><img></p><script>const data="""+json.dumps(series)+""";let tm;const s=document.querySelector("input");s.max=data.length-1;function show(){let [i,t,p]=data[s.value];document.querySelector("output").textContent=" f"+i+"  約"+t+"秒";document.querySelector("img").src="data:image/png;base64,"+p}function step(n){s.value=(+s.value+n+data.length)%data.length;show()}s.oninput=show;btn.onclick=()=>{if(tm){clearInterval(tm);tm=null;btn.textContent="¼速再生"}else{tm=setInterval(()=>step(1),4000/30);btn.textContent="停止"}};show()</script>""",encoding='utf8')




