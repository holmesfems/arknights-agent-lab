"""Run50 soldier HP-bar tracking. Annotations select image regions, never combat state."""
from align import OUT,cv as c,read_fill
import numpy as np
import json,sys
DEST=OUT/'goal5'

def detect(f):
 b,g,r=f[440:865,1160:1660].astype(np.int16).transpose(2,0,1)
 mask=(r-b>74)&(r>144)&(g>48)&(g<146)
 # horizontal runs
 m=c.morphologyEx(mask.astype('uint8'),c.MORPH_OPEN,np.ones((3,19),'uint8'))
 return [(x+1160,y+440,w,h) for x,y,w,h,a in c.connectedComponentsWithStats(m)[2][1:].tolist() if h>=4 and h<=10 and w<=115]

# Manually reviewed bar left/top anchors for association on this recording.
A=[(4194,1472,494),(4240,1482,532),(4340,1498,598),(4440,1510,668),(4480,1522,706),
   (4700,1524,718),(4720,1529,740)]
B=[(4194,1476,484),(4240,1482,510),(4340,1498,582),(4440,1512,648),(4480,1520,680),
   (4700,1524,692),(4784,1542,780),(4820,1510,794),(4980,1333,828),(5020,1320,786),(5070,1296,736)]
def tile(x,y):
    dy=(y-596)/(115.2+.044*(y-596))
    return [round(4.5+(x+52-960)*(1-.044*dy)/132,4),round(3+dy,4)]

def pick(j,regions,anchors):
    if not anchors[0][0]<=j<=anchors[-1][0]:return
    t,x,y=np.array(anchors).T
    u,v=np.interp(j,t,x),np.interp(j,t,y)
    candidates=[(a,b,w) for a,b,w,h in regions if abs(a-u)<=9 and abs(b-v)<=7 and w>=26]
    if candidates:
        a,b,w=min(candidates,key=lambda p:abs(p[0]-u)+abs(p[1]-v))
        return dict(bar=[a,b,w],xy=tile(a,b))

def extract(path):
    v=c.VideoCapture(path)
    assert abs(v.get(5)-60)<.01
    tiles=[]
    rows=[]
    for start,end in [(4118,4480),(4700,5070)]:
        v.set(1,start)
        for j in range(start,end+1):
            ok,f=v.read()
            assert ok and f.shape[:2]==(1080,1920)
            g=float(read_fill(c.resize(f,(1600,900))[:,:,::-1],4))-120 if j>=4182 else None
            r=detect(f)
            rows.append(dict(j=j,gauge=g,A=pick(j,r,A),B=pick(j,r,B)))
            if j in (4123,4125,4139,4143,4188,4198,4208,4240,4350,4700,4784,4825,4900,4980,5020,5070):
                x,y=(1370,260) if j<4300 else (1370,398) if j<4500 else (1350,520) if j<4900 else (1160,532)
                im=f[y:y+340,x:x+380].copy()
                for key,color in [('A',(30,255,255)),('B',(255,255,0))]:
                    hit=rows[-1][key]
                    if hit:
                        a,b,w=hit['bar']
                        c.circle(im,(a-x-6,b-y+3),4,color,-1)
                c.putText(im,str(j),(7,24),0,.7,(0,255,255),2)
                tiles.append(c.resize(im,(285,255)))
    v.release()
    assert c.imwrite(str(DEST/'soldier_route.jpg'),np.vstack([np.hstack(tiles[i:i+4]) for i in range(0,16,4)]))
    offsets=[]
    for lo,hi in [(4182,4480),(4700,5070)]:
        z=[p['gauge']-p['j']/60 for p in rows if lo<=p['j']<=hi]
        offsets.append(float(np.median(z)))
    for p in rows:
        p['t']=round(p['j']/60+offsets[int(p['j']>=4700)],4)
    return rows,offsets

def fit(rows):
    result={}
    for key,y0,lo,hi in [('A',492,4194,4230),('B',484,4208,4246)]:
        a=np.array([[p['j'],p[key]['bar'][1]] for p in rows if lo<=p['j']<=hi and p[key]])
        slope,intercept=np.polyfit(*a.T,1)
        first=(y0-intercept)/slope
        result[key]=dict(count=len(a),first=round(first,2),px_per_frame=round(slope,3))
    for key in ('A','B'):
        for lo,hi in [(4230,4440),(4700,4780),(4796,4976),(4988,5070)]:
            pts=np.array([[p['t'],*p[key]['xy']] for p in rows if lo<=p['j']<=hi and p[key]])
            if len(pts)<25:continue
            velocity=np.polyfit(pts[:,0],pts[:,1:],1)[0]
            result[key+str(lo)]=[len(pts),*np.round(velocity,4).tolist(),round(float(np.linalg.norm(velocity)),4)]
    lines=[]
    for lo,hi in [(4700,4780),(4796,4976),(4988,5070)]:
        pts=np.array([[p['t'],*p['B']['xy']] for p in rows if lo<=p['j']<=hi and p['B']])
        lines.append(np.polyfit(pts[:,0],pts[:,1:],1))
    for i,(a,b) in enumerate(zip(lines,lines[1:])):
        d=a[0]-b[0]
        t=float(d@(b[1]-a[1])/(d@d))
        result['turn'+str(i+1)]=[round(t,3),*np.round((a[0]*t+a[1]+b[0]*t+b[1])/2,3).tolist()]
    return result

def plot(rows):
    def pt(x,y):return f'{90+160*(x-7):.1f},{85+160*(y-2):.1f}'
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="580" height="665" font-family="sans-serif" fill="#16334a">',
           '<rect width="100%" height="100%" fill="#f8fafc"/>',
           '<text x="28" y="30" font-size="19">Run50  ·  操戈 B の推定軌跡</text>']
    for i in range(4):
        for j in range(3):
            x,y=90+160*j,85+160*i
            parts.append(f'<circle cx="{x}" cy="{y}" r="3" fill="#9aaaba"/><text x="{x+10}" y="{y-10}" font-size="14">({7+j},{2+i})</text>')
    parts.append('<path d="M410 85 V565 H90 V405" fill="none" stroke="#cc7131" stroke-dasharray="8 5" stroke-width="4"/>')
    points=' '.join(pt(*p['B']['xy']) for p in rows if p['B'])
    parts.append(f'<polyline points="{points}" fill="none" stroke="#007e86" stroke-width="3"/>')
    for j,dx,dy in [(4340,-72,0),(4700,-72,0),(4786,12,3),(4980,0,-15),(5070,-84,0)]:
        p=next(p for p in rows if p['j']==j)
        x,y=pt(*p['B']['xy']).split(',')
        parts.append(f'<circle cx="{x}" cy="{y}" r="5"/><text x="{float(x)+dx}" y="{float(y)+dy}" font-size="15">{p["t"]:.2f}s</text>')
    parts.append('<text x="28" y="624" fill="#007e86">実測推定（欠測は直線補間）</text><text x="335" y="624" fill="#cc7131">R7 格子経路</text></svg>')
    (DEST/'soldier_route.svg').write_text(''.join(parts),'utf8')

if __name__=='__main__':
    rows,offsets=extract(sys.argv[1] if len(sys.argv)>1 else 'F:/home/videos/2026-12-11 19-09-12.mp4')
    plot(rows)
    data=dict(offsets=offsets,fit=fit(rows),rows=rows)
    print(offsets,data['fit'])
    (DEST/'soldier_route.json').write_text(json.dumps(data,allow_nan=False,separators=(',',':')),'utf8')

