"""Summarize the matched simulation runs. No simulator imports needed."""
from collections import Counter
from pathlib import Path
from math import comb, sqrt
import json
root = Path(__file__).parent
rows = [json.loads(line) for start in (30000,30100)
        for line in (root/f'ethan145_{start}.jsonl').read_text(encoding='utf8').splitlines(keepends=True)
        if line.endswith('\n')]
assert len({r[0] for r in rows}) == len(rows)
pairs = [(a,b) for _,a,b in rows if a is not None]
n = len(pairs)
print('trials, Kal2', len(rows), n)
for t in (238.6,249,264.5,290,320,None):
 def passes(r):
  return r[0]>=t if t else r[1]
 x,y,both = (sum(f(passes(a),passes(b)) for a,b in pairs)
             for f in (lambda a,b:a, lambda a,b:b, lambda a,b:a and b))
 k = x+y-2*both
 delta = (x-y)/n
 radius = 1.96*sqrt((k/n-delta**2)/(n-1))
 p = min(1,2*sum(comb(k,i) for i in range(min(x,y)-both+1))/2**k)
 print(t or '57/57',x,y,'both',both,'diff %+.2f pp CI [%.2f, %.2f] p=%.4f'%(delta*100,(delta-radius)*100,(delta+radius)*100,p))
def loss(r):
 if r[1]: return 'win'
 if r[2]: return r[2][0]['id']
 if r[3]: return r[3][0]['reason']
 return 'timeout'
for t,group in zip((219,225),zip(*pairs)):
 print(t,'early',Counter(loss(r) for r in group if r[0]<238.6),'late',Counter(loss(r) for r in group if r[0]>=238.6))
 print('activation',Counter(tuple(r[4]) for r in group))
for i in (0,1):
 print('only this side at 238.6',i,Counter(loss(pair[i]) for pair in pairs if pair[i][0]>=238.6>pair[1-i][0]))
print('both at 238.6', Counter((a[1],b[1]) for a,b in pairs if min(a[0],b[0])>=238.6))

for i in (0,1):
 print('249 to 264.5',i,Counter(loss(pair[i]) for pair in pairs if 249<=pair[i][0]<264.5))
 print('final %',100*sum(pair[i][1] for pair in pairs)/n)
print('excluded', [r for r in rows if r[1] is None][:5])
