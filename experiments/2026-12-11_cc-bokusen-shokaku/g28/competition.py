"""Check Q and R by processing the same starting cells in opposite orders."""
import itertools,json,sys
from pathlib import Path
out=Path(__file__).resolve().parent
ver=sys.argv[1]
if ver=='Q':sys.path.insert(0,str(out.parent/'g275'))
import shoal
if ver=="S":
    from simultaneous import BatchStage
    shoal.engine.Stage=BatchStage
from battle_stage import KEY,FISH,adjacent

def scenario(states,entries):
    b=shoal.Battle(dict(events=[],stage=dict(glyphs=[dict(pos=list(p),value='Empty') for p in [(9,2),(5,3)]])),True)
    s=b.stage
    s.glyphs.update(states)
    es=[]
    for i,(pos,goal) in enumerate(entries):
        b.spawn(i,KEY[FISH],20)
        e=b.enemies[i]
        e.update(pos=pos,_steps=[['MOVE',goal]])
        s._dive(e,pos,0)
        es.append(e)
    return s,es

def step(s,e):
    before=s.glyphs.copy()
    p=e['pos']
    s._hop(e)
    q=e['pos']
    assert p==q or q in adjacent(p)
    assert p==q or before.get(q) in (None,'Empty')
    assert set(s.swimmers)=={k for k,v in s.glyphs.items() if v=='Fish'}
    assert all(k==v['pos'] and v['hidden'] for k,v in s.swimmers.items())
    assert len({id(x) for x in s.swimmers.values()})==len(s.swimmers)
    assert e['hidden']==(s.swimmers.get(q) is e)

base=scenario({},[])[0].glyphs
origins=[p for p,v in base.items() if v=='Empty']
goals=[(4,-1),(5,3),(6,3)]
n=stuck=permanent=static=0
for p in origins:
    near=[q for q in adjacent(p) if q in base]
    for states in itertools.product(['Empty','Fish','Fortune','Camp'],repeat=len(near)):
        for goal in goals:
            board=dict(zip(near,states))
            s,es=scenario(board,[(p,goal)]+[(q,goal) for q,v in board.items() if v=='Fish'])
            n+=1
            e=es[0]
            step(s,e)
            if e['pos']==p and e['hidden']:
                stuck+=1
                for _ in range(29):
                    step(s,e)
                    if not e['hidden']:break
                if e['pos']==p and e['hidden']:
                    permanent+=1
                    static+=len(es)==1
races=[]
for a,b in itertools.permutations(origins,2):
    runs=[]
    for order in ((0,1),(1,0)):
        s,es=scenario({},[(a,goals[0]),(b,goals[0])])
        for j in order:step(s,es[j])
        runs.append([(e['pos'],e['hidden']) for e in es])
    if runs[0]!=runs[1]:races.append(dict(a=a,b=b,results=runs))
result=dict(version=ver,origins=len(origins),cases=n,stuck=stuck,permanent=permanent,static=static,pairs=len(origins)*(len(origins)-1),order_changes=len(races),examples=races)
(out/f'fish_{ver}.json').write_text(json.dumps(result,indent=2))
print(str(result)[:370])

