"""Check the top-lane orange numbers without conflating the boss bar or thief wake."""
from live_fall import FILM,cv2,csv,np,json
def measure(k,step='middle167'):
    folder=FILM/f'G3A{k}'
    log=[json.loads(r) for r in (folder/'index.jsonl').read_text('utf8').splitlines()]
    j=next(i for i,e in enumerate(log) if e['id']==step and not e.get('error'))
    e=log[j]
    t=log[j+1]['gauge_s']
    start=e['wall_s']
    with (folder/'battle.frames.csv').open(encoding='utf-8-sig') as f:
        ts=np.array([float(r['elapsed_sec']) for r in csv.DictReader(f)])
    v=cv2.VideoCapture(str(folder/'battle.mp4'))
    first=int(np.searchsorted(ts,start));v.set(1,first)
    values=[]
    try:
        for elapsed in ts[first:]:
            if elapsed>start+4:break
            ok,img=v.read()
            if not ok:break
            blue,green,red=cv2.split(img[52:144,584:722].astype('int16'))
            mask=(red>145)&(red-green>95)&(green<108)&(green-blue>14)
            mask[30:57]=False
            values.append([round(elapsed-start,3),int(mask.sum())])
    finally:
        v.release()
    return dict(game=t,peak=max(values,key=lambda x:x[1]),above=[x for x in values if x[1]>350])
if __name__=='__main__':
    import sys
    for k in sys.argv[1:]:
        a=measure(k)
        print(k,a['game'],a['peak'],len(a['above']),a['above'][:3])
