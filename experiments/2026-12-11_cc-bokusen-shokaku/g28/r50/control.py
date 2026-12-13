"""Separate interpreter per engine. Same Run50 operator logic with Q and R defaults."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from collections import Counter
import hashlib,json,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
branch=sys.argv[1]
folder=ROOT/{'Q':'g275','R':'g28'}[branch]
sys.path[:0]=[str(folder),str(ROOT)]
import shoal,battle
from squad import Run50,inputs
assert Path(battle.__file__).resolve().parent==folder
assert Run50.run is shoal.Battle.run
def run(seed):
    b=Run50(dict(inputs(),seed=seed))
    r=b.run(330,[],10)
    return dict(seed=seed,strict=r['outcome'],complete=r['complete'],end=b.t,kills=b.kills,errors=b.errors,
                leaks=b.leaks,trag=[e['t'] for e in b.deaths if e['name']==battle.TRAG],
                write=[e['t'] for e in b.stage.events if e['op']=='write' and 'id' in e and e['t']<60])
if __name__=='__main__':
    seeds=[*range(2000,2256),*range(27500,27628),*range(280100,280164)]
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [*folder.glob('battle*.py'),*folder.glob('battle*.json'),folder/'shoal.py',HERE/'squad.py']}
    with ProcessPoolExecutor(4) as pool:
        rows=list(pool.map(run,seeds,chunksize=5))
    print(branch,Counter((v['strict'],v['end'],v['kills']) for v in rows))
    (HERE/f'control_{branch}.json').write_text(json.dumps(dict(hashes=hashes,trials=rows),ensure_ascii=False),encoding='utf8')
