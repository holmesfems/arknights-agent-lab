import json,collections
from pathlib import Path
def read(s):return [json.loads(l)for l in (Path(__file__).parent/s).open(encoding='utf8') if l.endswith('\n')]
a=read("up_direction.jsonl")
for b,start in [(30178,46000),(30202,47000)]:
 right={r[1]:r for r in read(f'trag289_{b}_{start}.jsonl') if r[0]==252.3}
 pairs=[(right[i],x)for board,i,x in a if board==b]
 print(b,len(pairs),collections.Counter((r[4],u[4])for r,u in pairs))
 for g in zip(*pairs):
  print([sum(x[2]>=t for x in g)for t in (280,290,300,320)],sum(bool(x[7])for x in g),collections.Counter(x[5][0]['name'] if x[5] else 'win'if x[4]else 'error'for x in g),collections.Counter(x[5][0]['id']for x in g if x[5]))
for g in zip(*(x for board,i,x in a if not board)):
 print(len(g),[sum(x[0]>=t for x in g) for t in (181,193,220,238.6)],collections.Counter(x[2][0]['name'] if x[2] else 'ok'if x[0]>=238.6 else 'err'for x in g),sum(bool(x[4])for x in g))
