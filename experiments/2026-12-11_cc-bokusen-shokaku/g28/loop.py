"""Matched local states, separate from the scores. No recordings loaded."""
from pathlib import Path
import json
import shoal
from battle_stage import KEY,FISH
def trial(origin,up,diagonal,fortune,rescue,double=False):
    opts=dict(fortune_exit=rescue,glyphs=[dict(pos=[3,1],value='Fortune' if fortune else 'Empty')])
    if double:opts["glyphs"].append(dict(pos=[4,2],value="Fortune"))
    b=shoal.Battle(dict(events=[],stage=opts),True)
    s=b.stage
    for i,pos in enumerate([origin]+([(4,2)] if up else [])+([(3,2)] if diagonal else [])):
        b.spawn(i,KEY[FISH],20)
        e=b.enemies[i]
        e.update(pos=pos,_steps=[['MOVE',(4,-1)]])
        s._dive(e,pos,0)
    e=b.enemies[0]
    for _ in range(5):
        s._hop(e)
        assert len(s.swimmers)==sum(x['hidden'] for x in b.enemies.values())
        if not e['hidden']:break
    assert s.glyphs[3,1]=='Fortune' if fortune else True
    return dict(double=double,origin=origin,up=up,diagonal=diagonal,fortune=fortune,rescue=rescue,
                path=[a['pos'] for a in s.events if a['id']==0],hidden=e['hidden'],why=s.choices)
def main():
    rows=[]
    for f in (False,True):
        for u in (False,True):
            for d in (False,True):
                for r in (False,True):
                    x=trial((4,3),u,d,f,r)
                    assert x['path'][1]==((3,3) if u else (4,2))
                    rows.append(x)
            for r in (False,True):
                x=trial((3,2),u,False,f,r)
                if not f:assert x['path'][1]==(3,1)
                elif not u:assert x['path']==[(3,2),(4,2)]*3 and x['hidden']
                else:assert x['path'][1]==((3,1) if r else (3,3)) and not x['hidden']
                rows.append(x)
    for r in (False,True):
        x=trial((3,2),False,False,True,r,True)
        assert x['path']==[(3,2),(3,3)] and not x['hidden']
        rows.append(x)
    # Two later human checks outrank W8-06. A different swimmer is not
    # evidence for entering Fortune. F remains a falsified control only.
    for double in (False,True):
        final=trial((3,2),not double,False,True,False,double)
        assert final['path']==[(3,2),(3,3)] and not final['hidden']
    Path(__file__).with_suffix('.json').write_text(json.dumps(rows,indent=1))
    print(len(rows),'local scenarios OK')
if __name__=='__main__':main()


