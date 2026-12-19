"""Transfer the 1-7 relative timing rule without the story/start offset to CC."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import compare as c
from unittest.mock import patch

def offsets():
    level=c.read(c.FILM.parent/'jp-stage.json')
    wave,=level['waves']
    start=wave['preDelay']
    previews=[];groups={}
    for g,fragment in enumerate(wave['fragments']):
        start+=fragment['preDelay']
        end=start
        for a in fragment['actions']:
            assert a['actionType']=='SPAWN'
            if a['hiddenGroup'] and a['hiddenGroup'] not in c.seven_stage.GROUPS: continue
            at=start+a['preDelay']
            if a['autoPreviewRoute']: previews.append(at-3)
            for i in range(a['count']):
                t=at+i*a['interval']
                groups[t,a['routeIndex']]=g
                end=max(end,t)
        start=end
    items=[]
    n=0
    for s in c.DATA['spawns']:
        t=s['t']
        g=groups[t,s['route']]
        p=2*sum(v<t for v in previews)+previews.count(t)
        items.append((s,n+g+p))
        n+=int(s['origin']!='fish')
    return items

def trial(name):
    plan,log=c.archive(name)
    assert log['parts']==c.read(c.OUT/(name+'.source.json'))['parts']
    data=c.load(name)
    out={}
    for wait in (0,.3):
        alt=[dict(s,t=round(s['t']+d/30,7)) for s,d in offsets()]
        with patch.object(c,'revised',return_value=alt),patch.dict(c.OPTIONS,transfer=dict(gate_delay=wait)):
            r=c.score(plan,data,'transfer')
        out[str(wait)]=r
        print(name,wait,[e['dx'] for e in r['passes']],r['strict_error'],r['strict_leak'],r['glyphs'])
    return out

if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    names=['G3A14','G3A15','G3A16','G3A18']
    print([(s['t'],d) for s,d in offsets() if s['origin']=='fish'])
    with ProcessPoolExecutor(max_workers=3) as pool:
        out=dict(zip(names,pool.map(trial,names)))
    c.save('transfer_17.json',out)

