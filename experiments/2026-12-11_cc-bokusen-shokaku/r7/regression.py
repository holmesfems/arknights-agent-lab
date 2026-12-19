"""Recheck completed archives; no device or archived video required."""
from model import Model,OUT,r6,sys,json

def run(pair):
    name,p=pair
    result={}
    for key,cls in [('R6',r6.Model),('R7-legacy3',Model),('R7',Model)]:
        m=cls({**p,'model':{**p.get('model',{}),'trago_potential':3}} if key=='R7-legacy3' else p)
        r=m.run(210)
        result[key]=dict(outcome=r['outcome'],t=round(m.t,4),kills=m.kills,done=m.done,
                         error=m.errors[:1],leak=m.leaks[:1])
    return name,result

if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    plans={p.stem:r6.read(p) for p in sorted((r6.HERE/'inputs').glob('*.json'))}
    plans['bridge']=r6.read(r6.HERE/'plans/bridge.json')
    for path in sorted((OUT/'inputs').glob('*.json')):
        plans[path.stem]=r6.read(path)
    with ProcessPoolExecutor(max_workers=3) as pool:
        results=dict(pool.map(run,plans.items()))
    (OUT/'regression_p2.json').write_text(json.dumps(results,ensure_ascii=False,indent=1)+'\n','utf8')
    for n,row in results.items():
        print(n,[(v['outcome'],v['t'],v['done'],v['error'][0]['reason'] if v['error'] else '') for v in row.values()])

