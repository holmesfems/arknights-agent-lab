"""Compare two stamp cycles using only the original Run 50 frames."""
from pathlib import Path
import sys,cv2,numpy as np,json,base64
d=Path(__file__).resolve().parent
sys.path.insert(0,str(d.parents[1]))
from g25_run50.rebuild import VIDEO
import gauge
c=cv2.VideoCapture(str(VIDEO)); assert c.get(5)==4
panels={}; data=[]
for start,cycle in [(1114,5),(1872,8)]:
    c.set(1,start)
    series=[]
    for i in range(start,start+29):
        ok,f=c.read()
        assert ok
        p=d/f'f{i}.png'
        cv2.imwrite(str(p),f)
        t=gauge.read_fill(f[:,:,::-1],cycle)
        label=f'f{i}   '+(f'~{t:.1f}s' if i<1896 else 'END')
        series.append([label,base64.b64encode(p.read_bytes()).decode()])
        if i in (1118,1120,1124,1132,1876,1878,1882,1890,1891,1892,1894,1898):
            q=cv2.resize(f[164:364,365:711],(415,240))
            if i>=1891:
                q=np.vstack([cv2.resize(f[:37,225:525],(415,51)),q])
            a=cv2.copyMakeBorder(q,36,4,4,4,cv2.BORDER_CONSTANT,value=(33,24,17))
            cv2.putText(a,label,(12,24),0,.65,(255,255,255),1,cv2.LINE_AA)
            panels[i]=a
    data.append(series)
c.release()
for name,ids in [('compare',[[1118,1120,1124,1132],[1876,1878,1882,1890]]),('end',[[1891,1892],[1894,1898]])]:
    cv2.imwrite(str(d/(name+'.png')),np.vstack([np.hstack([panels[i] for i in row]) for row in ids]))
(d/'viewer.html').write_text("""<!doctype html><html lang=ja><meta charset=utf-8><title>Run 50 / 下側の赤門</title>
<style>body{margin:16px;background:#101925;color:white;font:16px sans-serif}main{display:flex;gap:1%}section{width:49%}img,canvas{width:100%}button{font-size:18px}input{width:42%}</style>
<p>Run 50　左は180秒の押印後、右は300秒の押印後。約0.5秒の差があるため表示時刻を参照。下は同一フレームの拡大。</p>
<button onclick="step(-1)">◀</button> <button id="btn">½速再生</button> <button onclick="step(1)">▶</button> <input type=range min=0 max=28 value=8>
<main><section><p></p><img><canvas width=692 height=400></canvas></section><section><p></p><img><canvas width=692 height=400></canvas></section></main>
<script>const data="""+json.dumps(data)+""",s=document.querySelector("input");let tm;
function show(){document.querySelectorAll('section').forEach((e,i)=>{let [label,p]=data[i][s.value],a=e.querySelector('img');e.querySelector('p').textContent=label;a.onload=()=>e.querySelector('canvas').getContext('2d').drawImage(a,365,164,346,200,0,0,692,400);a.src='data:image/png;base64,'+p})}
function step(n){s.value=(+s.value+n+29)%29;show()}s.oninput=show;btn.onclick=()=>{if(tm){clearInterval(tm);tm=null;btn.textContent="½速再生"}else{tm=setInterval(()=>step(1),500);btn.textContent="停止"}};show()</script></html>""",encoding='utf8')
