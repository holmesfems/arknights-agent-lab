"""Independent property/enumeration tests of Q's fish route rule (g275/shoal.py),
different from the 26 cases in g275/loop.py.  Usage: fish_props.py ROOT OUT.json
Enumerates every Empty glyph cell as origin x every assignment of its glyph-cell
neighbours to {Empty, Fish, Fortune, Camp} x goals, plus two-fish ID-swap races."""
import sys, json, itertools, copy
from pathlib import Path
ROOT=Path(sys.argv[1]).resolve(); sys.path[:0]=[str(ROOT/'g275'),str(ROOT)]
import shoal
from battle_stage import KEY,FISH
GOALS=[(4,-1),(5,3),(6,3)]
def fresh(glyphs):
    b=shoal.Battle(dict(events=[],stage=dict(glyphs=[dict(pos=list(p),value='Empty') for p in [(9,2),(5,3)]])),True)
    s=b.stage
    for p,v in glyphs.items(): s.glyphs[p]=v
    return b,s
def place(b,s,i,pos,goal,t=0):
    b.spawn(i,KEY[FISH],20); e=b.enemies[i]
    e.update(pos=pos,_steps=[['MOVE',goal]]); s._dive(e,pos,t); return e
def neighbours(p):
    x,y=p; return [(x-1,y),(x+1,y),(x,y+1),(x,y-1)]
base_b,base_s=fresh({}); BASE=dict(base_s.glyphs)
origins=[p for p,g in BASE.items() if g=='Empty']
viol=[];stuck=[];cases=0;moves={}
for o in origins:
    nb=[q for q in neighbours(o) if q in BASE]
    for states in itertools.product(['Empty','Fish','Fortune','Camp'],repeat=len(nb)):
        for goal in GOALS:
            g=dict(BASE); g.update(dict(zip(nb,states)))
            b,s=fresh(g)
            i=1
            for q,v in zip(nb,states):
                if v=='Fish':
                    s.glyphs[q]='Empty'; place(b,s,i,q,goal); i+=1
            e=place(b,s,0,o,goal)
            before=dict(s.glyphs); cases+=1
            try: s._hop(e)
            except Exception as ex:
                viol.append(dict(kind='exception',origin=o,states=states,goal=goal,err=repr(ex))); continue
            p=tuple(e['pos'])
            if p!=o and p not in neighbours(o): viol.append(dict(kind='non-adjacent',origin=o,to=p))
            if e['hidden'] and before.get(p) not in ('Empty',None) and p!=o: viol.append(dict(kind='entered non-empty glyph',origin=o,to=p,glyph=before.get(p)))
            if not e["hidden"] and p!=o and before.get(p)=="Fish": viol.append(dict(kind='surfaced on fish glyph',origin=o,to=p))
            hidden=[x for x in b.enemies.values() if x['hidden']]
            if len({tuple(x['pos']) for x in hidden})!=len(hidden): viol.append(dict(kind='double occupancy',origin=o))
            if any(s.glyphs.get(tuple(x['pos']))!='Fish' for x in hidden): viol.append(dict(kind='hidden fish without Fish glyph',origin=o))
            if p==o and e['hidden']: stuck.append(dict(origin=o,goal=goal,states=dict(zip(map(str,nb),states))))
            moves.setdefault(str(o),set()).add(str(p))
# Persistent stuck: fish with no candidate stays hidden (invulnerable) — repeat 30 hops
perm=[]
for c in stuck[:400]:
    o=tuple(c['origin']); goal=tuple(c['goal'])
    nb=[q for q in neighbours(o) if q in BASE]; st=[c['states'][str(q)] for q in nb]
    g=dict(BASE); g.update(dict(zip(nb,st))); b,s=fresh(g); i=1
    for q,v in zip(nb,st):
        if v=='Fish': s.glyphs[q]='Empty'; place(b,s,i,q,goal); i+=1
    e=place(b,s,0,o,goal)
    for _ in range(30): s._hop(e)
    if e['hidden'] and tuple(e['pos'])==o: perm.append(dict(c,fish_free=all(v!="Fish" for v in st)))
# ID-swap race: two fish hop at the same instant toward the same goal; does the outcome depend on ID order?
races=[];orderdep=0
for a,bpos in itertools.permutations(origins,2):
    for goal in GOALS[:1]:
        res=[]
        for order in ((0,1),(1,0)):
            b,s=fresh(dict(BASE))
            e={0:place(b,s,0,a,goal),1:place(b,s,1,bpos,goal)}  # fish 0 always starts at a, fish 1 at bpos
            for fid in order: s._hop(e[fid])  # same timestamp; run 0: fish at a hops first, run 1: fish at bpos first
            res.append({fid:(tuple(e[fid]['pos']),e[fid]['hidden']) for fid in (0,1)})
        # Fixed 2026-12-13 (reported by Codex, #198): the earlier version swapped IDs but kept the fish
        # at a hopping first in both runs, so it tested ID labels, not processing order.
        r0={a:res[0][0],bpos:res[0][1]}; r1={a:res[1][0],bpos:res[1][1]}
        if r0!=r1: orderdep+=1; races.append(dict(a=a,b=bpos,first_a=str(r0),first_b=str(r1)))
out=dict(cases=cases,violations=viol[:50],n_violations=len(viol),one_hop_stuck=len(stuck),
         permanently_hidden=len(perm),perm_without_fish_neighbour=sum(p['fish_free'] for p in perm),perm_origins=sorted({str(p['origin']) for p in perm if p['fish_free']}),perm_examples=perm[:8],moves={k:sorted(v) for k,v in moves.items()},
         race_pairs=len(list(itertools.permutations(origins,2))),order_dependent=orderdep,race_examples=races[:10])
Path(sys.argv[2]).write_text(json.dumps(out,ensure_ascii=False,indent=1,default=str),encoding='utf8')
print({k:v for k,v in out.items() if k in('cases','n_violations','one_hop_stuck','permanently_hidden','perm_without_fish_neighbour','perm_origins','race_pairs','order_dependent')})
print(json.dumps(out['violations'][:5],default=str,ensure_ascii=False)); print(json.dumps(out['perm_examples'][:4],ensure_ascii=False,default=str)); print(json.dumps(out['race_examples'][:6],default=str,ensure_ascii=False))
