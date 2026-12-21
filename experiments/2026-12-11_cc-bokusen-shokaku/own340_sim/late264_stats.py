from pathlib import Path
from collections import Counter
import json,sys
from statistics import mean
for path in Path("own340_sim").glob("late264_*_*.jsonl"):
 rows=[json.loads(l) for l in path.read_text(encoding="utf8").splitlines(True) if l.endswith('\n')]
 print(path)
 for k in dict.fromkeys(a[0] for a in rows):
  g=[a for a in rows if a[0]==k]
  print(k,len(g),[sum(a[2]>=t for a in g) for t in (290,320,342.9)],sum(a[3] for a in g),Counter((a[4] or str(a[5])[:17]) for a in g if not a[3]).most_common(3),sum(any(n=='トラゴーディア' for t,n in a[6]) for a in g),sum(len(a[7])==3 and max(t for t,j in a[7])<=276 for a in g),sum(bool(a[8])for a in g),round(mean([max(t for t,j in a[7])for a in g if len(a[7])==3] or [0]),2))
