from pathlib import Path
import csv,sys,json,cv2,numpy as np
base=Path(__file__).resolve().parent
def scan(id):
 root=base.parents[2]/"tmp/cc/film"/id
 log={x['id']:x for x in map(json.loads,(root/'index.jsonl').read_text().splitlines())}
 def ix(k):return round(log[k]['wall_s']*60)
 ts=[float(x['elapsed_sec']) for x in csv.DictReader((root/'battle.frames.csv').open(encoding='utf-8-sig'))]
 v=cv2.VideoCapture(str(root/"battle.mp4"))
 lo=ix("contact")-112
 v.set(1,lo)
 rows=[]
 for i in range(lo,ix('release')+210):
  ok,a=v.read()
  assert ok
  dp=int(np.sum(a[677,1450:1600].min(1)>175))
  b,g,r=a[244:250,1010:1270].mean(axis=0).T
  mask=(r>125)&(r>g*1.45)&(g>b*1.28)&(g>55)
  seg=[k for k in np.split(np.flatnonzero(mask),np.where(np.diff(np.flatnonzero(mask))>1)[0]+1) if len(k)>8]
  x=int(seg[0][0])+1010 if seg else None
  b,g,r=a[18:75,1150:1270].astype(float).transpose(2,0,1)
  hit=int(((r>140)&(g<r*.56)&(b<70)).sum())
  rows.append([i,ts[i],dp,x,hit])
 v.release()
 with (base/(id+'_motion.csv')).open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['frame','elapsed','dp_px','bar_left','orange']);w.writerows(rows)
 print(id,ix("contact"),ix("release"))
 for i,t,d,x,h in rows:
  if (i-ix("contact"))%4==0 and ix("contact")-52<i<ix("release")+80:print(i,d,x,h)
for id in sys.argv[1:]:scan(id)
