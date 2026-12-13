"""Run 50 frame extraction only. No simulator calls."""
from pathlib import Path
import sys,cv2,numpy as np,base64,json
d=Path(__file__).resolve().parent
sys.path.insert(0,str(d.parents[1]))
from g25_run50.rebuild import VIDEO
import gauge
cap=cv2.VideoCapture(str(VIDEO))
assert cap.get(cv2.CAP_PROP_FPS)==4
cap.set(1,1793)
frames={}
data=[]
for i in range(1793,1814):
    ok,v=cap.read()
    assert ok and v.shape==(450,800,3)
    frames[i]=v
    f=d/f'f{i}.png'
    assert cv2.imwrite(str(f),v)
    x=gauge.read_fill(v[:,:,::-1],7)
    if i<=1796: t=x
    elif i<=1804:t=300+(300-x)/19
    elif i==1805:t=302
    else:t=x+40
    data.append([i,round(t,1),base64.b64encode(f.read_bytes()).decode()])
cap.release()
def crop(v):
    return np.hstack([v[38:158,389:573],np.full((120,4,3),30,np.uint8),v[244:364,76:182]])
def tile(i):
    a=cv2.resize(crop(frames[i]),None,fx=2,fy=2,interpolation=cv2.INTER_LINEAR)
    b=cv2.copyMakeBorder(a,42,6,5,5,cv2.BORDER_CONSTANT,value=(36,26,20))
    for label,x in [(f'f{i}   ~{data[i-1793][1]:.1f}s',18),('(6,0)',270),('(0,5)',450)]:
        cv2.putText(b,label,(x,28),0,.66,(255,255,255),1,cv2.LINE_AA)
    return b
cv2.imwrite(str(d/'sequence.png'),np.vstack([np.hstack([tile(i),tile(j)]) for i,j in [(1796,1799),(1800,1801),(1802,1806)]]))
cv2.imwrite(str(d/'detail.png'),cv2.resize(crop(frames[1801]),None,fx=4,fy=4,interpolation=cv2.INTER_NEAREST))
(d/'viewer.html').write_text("""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Run 50 / 300秒の押印</title><style>body{max-width:1050px;margin:auto;background:#111925;color:white;font:16px system-ui;padding:10px}img{display:block;width:100%;margin:8px 0}button,input{padding:8px;vertical-align:middle}input{width:33%}canvas{width:100%}</style>
Run 50　<button onclick="move(-1)">◀</button> <button id="play">再生 ½速</button> <button onclick="move(1)">▶</button>
<input id="slider" type=range min=0 max=20 value=8><output id="info"></output>
<img id="screen"><div>左　上段 (6,0) 周辺　｜　右　左下 (0,5) 周辺</div><canvas width=882 height=360></canvas>
<script>const rows="""+json.dumps(data)+""",s=document.querySelector('input'),img=document.querySelector('img'),c=document.querySelector('canvas').getContext('2d');let timer;
function show(){let [f,t,p]=rows[+s.value];info.textContent=' f'+f+'　戦闘 約'+t+'秒　録画 '+(f/4)+'秒';img.src='data:image/png;base64,'+p}
img.onload=()=>{c.imageSmoothingEnabled=false;c.drawImage(img,389,38,184,120,0,0,552,360);c.drawImage(img,76,244,106,120,564,0,318,360)}
function move(n){s.value=(+s.value+n+21)%21;show()}s.oninput=show;play.onclick=()=>{if(timer){clearInterval(timer);timer=null;play.textContent='再生 ½速'}else{timer=setInterval(()=>move(1),500);play.textContent='一時停止'}};document.onkeydown=e=>{if(e.key.startsWith('Arrow')){e.preventDefault();move(e.key=='ArrowLeft'?-1:1)}};show()</script>""",encoding='utf8')

