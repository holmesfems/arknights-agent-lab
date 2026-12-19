"""Archive video frame numbers are independent of simulation time."""
from pathlib import Path
import json
import cv2 as cv
import numpy as np

OUT=Path(__file__).resolve().parent

def panels():
    links,stats=[],[]
    for n in (14,15,16,18,19,20,21,22,23):
        p=OUT.parents[2]/'tmp/cc/film'/f'G3A{n}'
        rows=[json.loads(line) for line in (p/'index.jsonl').read_text('utf8').splitlines()]
        v=cv.VideoCapture(str(p/'battle.mp4'))
        try:
            for key,delta in [('wave2a',18),('release_middle',-20)]:
                if key=='release_middle' and n==14:
                    continue
                frame=round(next(o['wall_s'] for o in rows if o['id']==key)*30)+delta
                v.set(cv.CAP_PROP_POS_FRAMES,frame)
                ok,im=v.read()
                if not ok:
                    raise ValueError((n,frame))
                if key=='wave2a':
                    tile=im[443:688,1082:1425].copy()
                    links.append(tile)
                else:
                    tile=np.hstack((im[345:444,:115],im[345:444,404:589]))
                    stats.append(tile)
                cv.putText(tile,f'A{n} f{frame}',(6 if key=='wave2a' else 128,24),0,.52,(255,255,255),1)
        finally:
            v.release()
    for name,tiles,width in [('stone9',links,3),('blk',stats,2)]:
        grid=np.vstack([np.hstack(tiles[i:i+width]) for i in range(0,len(tiles),width)])
        if not cv.imwrite(str(OUT/(name+'.jpg')),grid):
            raise IOError(name)

if __name__=='__main__':
    panels()

