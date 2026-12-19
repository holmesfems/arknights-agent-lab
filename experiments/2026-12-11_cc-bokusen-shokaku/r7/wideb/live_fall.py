"""Find first extra deployment slot in the recorded post-drone run and save evidence."""
from live_compare import *
import sys,cv2,csv,numpy as np
root=HERE.parents[3]
sys.path.insert(0,str(root/'scripts'))
import state_detect
cfg=json.loads((root/'knowledge/profiles/mumu-cn.json').read_text('utf8'))
def read(k):
    folder=FILM/f'G3A{k}'
    t={r['id']:r for r in rows(k)}
    v=cv2.VideoCapture(str(folder/'battle.mp4'))
    with (folder/'battle.frames.csv').open(encoding='utf-8-sig') as f:
        ts=[float(r['elapsed_sec']) for r in csv.DictReader(f)]
    lo=next(i for i,x in enumerate(ts) if x>=t['drone']['wall_s']-.45)
    v.set(1,lo)
    frames={}
    first=fall=None
    for i in range(lo,len(ts)):
        ok,x=v.read()
        if not ok:break
        st=state_detect.detect_state(x[:,:,::-1],cfg,with_cards=False)
        if st['scene']=='battle_running' and first is None:first=i
        if first and st.get('deploy_left')==5 and fall is None:fall=i
        frames[i]=x[80:300,670:1030].copy()
        if fall and i>=fall+9:break
    v.release()
    if fall:
        indices=range(fall-24,fall+9,4)
        cv2.imwrite(str(folder/'fall.jpg'),np.vstack([np.hstack([frames[i] for i in list(indices)[n:n+3]]) for n in (0,3,6)]))
        return first,fall,round(t['flock']['gauge_s']+ts[fall]-ts[first],3)
if __name__=='__main__':
    for k in (60,61):print(k,read(k))
