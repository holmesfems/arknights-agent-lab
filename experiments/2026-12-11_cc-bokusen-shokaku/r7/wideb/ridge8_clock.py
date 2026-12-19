"""Sample the upper Breaker's HP bar from an uncut G3A recording."""
from live_fall import FILM,cv2,np,csv,json

def clock(k):
    folder=FILM/f'G3A{k}'
    rows=[json.loads(l) for l in (folder/'index.jsonl').read_text('utf8').splitlines()]
    with (folder/'battle.frames.csv').open(encoding='utf-8-sig') as f:
        times=np.array([float(r['elapsed_sec']) for r in csv.DictReader(f)])
    v=cv2.VideoCapture(str(folder/'battle.mp4'))
    out=[]
    for prev,r in zip(rows,rows[1:]):
        if r['op'] not in ('run','until') or not 41<r['game_t']<100:continue
        end=r['wall_s']-.23
        start=end-(r['game_t']-prev['game_t'])
        lo,hi=np.searchsorted(times,[start,end])
        if hi<=lo:continue
        v.set(1,int(lo))
        for i in range(lo,hi):
            ok,x=v.read()
            if not ok:break
            crop=x[224:257,883:1080].astype('int16')
            b,g,red=cv2.split(crop)
            mask=(red>135)&(red>g*1.65)&(g>b*1.4)&(g>58)
            best=(0,0,0)
            for y in range(len(mask)-2):
                m=(mask[y:y+3].sum(axis=0)>=2)
                edges=np.flatnonzero(np.diff(np.r_[False,m,False]))
                for l,h in zip(edges[::2],edges[1::2]):
                    if l<100 and h-l>best[0]:best=(int(h-l),883+int(l),224+y)
            out.append([round(r['game_t']+times[i]-end,3),round(times[i],3),*best])
    v.release()
    return out
if __name__=='__main__':
    import sys
    for k in map(int,sys.argv[1:]):
        a=clock(k)
        (FILM/f'G3A{k}/bar8.json').write_text(json.dumps(a),'utf8')
        print(k,[next((float(r[0]) for r in a if lo<r[0]<hi and mn<=r[2]<=mx),None) for lo,hi,mn,mx in [(38,46,80,90),(42,49,58,69),(52,59,38,48)]])
