"""Measure HUD card return following the first Knife with the same detector as play.py."""
from gauge_a18 import FILM,HERE,cv2,json
import sys,csv
root=HERE.parents[3]
sys.path.insert(0,str(root/'scripts'))
import state_detect
cfg=json.loads((root/'knowledge/profiles/mumu-cn.json').read_text('utf8'))
def read(n):
    folder=FILM/f'G3A{n}'
    times={r['id']:r for r in map(json.loads,(folder/'index.jsonl').read_text('utf8').splitlines())}
    if 'harvest' not in times:return n,None
    end=times['harvest']['wall_s']
    start=times['knife']['wall_s']
    v=cv2.VideoCapture(str(folder/'battle.mp4'))
    with (folder/'battle.frames.csv').open(encoding='utf-8-sig') as f:
        ts=[float(r['elapsed_sec']) for r in csv.DictReader(f)]
    lo=next(i for i,t in enumerate(ts) if t>start-.85)
    v.set(1,lo)
    rows=[]
    for i in range(lo,len(ts)):
        if ts[i]>end:break
        ok,x=v.read()
        if not ok:break
        st=state_detect.detect_state(x[:,:,::-1],cfg,with_cards=True)
        state=st['scene'],len(st.get('cards',[]))
        if not rows or state!=rows[-1][1]:rows.append((round(ts[i]-start,3),state))
    v.release()
    return n,rows
if __name__=='__main__':
    for n in [18,53,54,56,57]:
        print(read(n))
