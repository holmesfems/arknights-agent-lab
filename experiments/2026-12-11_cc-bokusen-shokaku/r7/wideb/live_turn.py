"""Extract rider positions at pauses and just before the mountain is printed."""
from live_fall import *
def panel(k):
    folder=FILM/f'G3A{k}'
    d={r['id']:r for r in rows(k)}
    v=cv2.VideoCapture(str(folder/'battle.mp4'))
    with (folder/'battle.frames.csv').open(encoding='utf-8-sig') as f:
        ts=np.array([float(r['elapsed_sec']) for r in csv.DictReader(f)])
    tiles=[]
    for name in ['mag_s1','mantra','mountain','charge_mantra','check95','to107','to_trago','to_cut2']:
        s=d[name]
        idx=np.searchsorted(ts,s['wall_s']-.08)
        v.set(1,int(idx))
        ok,x=v.read()
        tile=x[70:480,950:1170].copy()
        cv2.putText(tile,str(s['game_t']),(5,25),0,.7,(0,255,255),2)
        tiles.append(tile)
    v.release()
    cv2.imwrite(str(folder/'turn.jpg'),np.vstack([np.hstack(tiles[:4]),np.hstack(tiles[4:])]))
if __name__=='__main__':
    for k in map(int,sys.argv[1:]):panel(k)
