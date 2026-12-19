"""Compare the HUD natural DP bar with simulation, no correction from future samples."""
from live_fall import *
def gauge(x):
    bar=x[676:680,1449:1600].min(axis=2).mean(axis=0)>180
    if np.sum(bar[1:] & ~bar[:-1])>1:return None
    return round(800*int(bar.sum())/len(bar))
def measure(k):
    obs,changes=align_ready(rows(k))
    folder=FILM/f'G3A{k}'
    v=cv2.VideoCapture(str(folder/'battle.mp4'))
    with (folder/'battle.frames.csv').open(encoding='utf-8-sig') as f:
        ts=np.array([float(r['elapsed_sec']) for r in csv.DictReader(f)])
    actions=recorded_actions(obs)
    b=start(dict(T,events=actions),1791,'launch')
    out=[]
    for r in obs:
        if r['op'] not in ('run','until') or r['id'].startswith('budget'):continue
        if b.run(500,pause=r['game_t']+.001)!=b:break
        i=int(np.searchsorted(ts,r['wall_s']-.04))
        v.set(1,i)
        ok,x=v.read()
        if not ok:break
        g=gauge(x)
        if g is None:continue
        out.append([r['id'],r['game_t'],r['cost'],b.dp,g,b.rec.phase,(g-b.rec.phase+400)%800-400])
    v.release()
    (HERE/f'live_gauge_{k}.json').write_text(json.dumps(out,indent=2),'utf8')
    return out
if __name__=='__main__':
    for k in map(int,sys.argv[1:]):
        data=measure(k)
        print(k,[(r[0],r[4],r[5],r[-1]) for r in data])
