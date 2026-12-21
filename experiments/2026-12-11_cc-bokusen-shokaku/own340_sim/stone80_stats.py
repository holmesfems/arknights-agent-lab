from pathlib import Path
from collections import Counter
from statistics import mean
from math import sqrt
import json
rows=[json.loads(l) for l in Path(__file__).with_name('stone80_141.jsonl').read_text(encoding='utf8').splitlines(True) if l.endswith('\n')]
pairs=list(zip(rows[::2],rows[1::2]))
assert all(a[0]==b[0] and a[1]==0 and b[1]==1 for a,b in pairs)
print('pairs',len(pairs))
for x,group in enumerate(zip(*pairs)):
 g=[a for a in group if a[3]]
 print(x,'kal',len(g),Counter(a[4][:65] for a in group if not a[3]).most_common(3))
 print('dp186',Counter(a[2]['dp186'] for a in group).most_common(5),'slows',Counter(len(a[2]['slow']) for a in group).most_common(4))
 print('at 163.8',[(j,len(v),round(mean(v),3)) for j in ('60','19','26','28','31','66') if (v:=[a[2]['pos'][j][0] for a in group if j in a[2]['pos']])])
 print('x>=5.5 at 193',sum(bool(a[2]['fish']) and a[2]['fish'][0]>=5.5 for a in g))
 for k in (3,4):
  d=[a[k] for a in g]
  print(k,[sum(a[0]>=t for a in d) for t in (218.9,238.6,249,264.5,290,320)],'win',sum(a[1] for a in d),Counter(a[2][0]['id'] if a[2] else 'err' if a[3] else 'win' if a[1] else 'other' for a in d).most_common(7))
def compare(v):
 n=len(v)
 if n<2:return
 m=mean(v)
 r=1.96*sqrt((mean(i*i for i in v)-m*m)/(n-1))
 print(n,Counter(v),'diff,CI',*[round(z*100,2) for z in (m,m-r,m+r)])
for k in (3,4):
 compare([int(b[k][1])-int(a[k][1]) for a,b in pairs if a[3] and b[3]])
compare([int(b[3][1])-int(b[4][1]) for a,b in pairs if b[3]])
