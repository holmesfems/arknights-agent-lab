"""Stop and damage timing from opposing HP bars in four CE-6 recordings."""
import csv,sys
from pathlib import Path
import cv2 as cv,numpy as np
from contact_poll import edges
BANDS=[(1645,1690,2),(1730,1825,1),(1825,1920,2),(1910,2000,1)]
def measure(path,scale,offset):
    v=cv.VideoCapture(str(path))
    try:
        if (v.get(3),v.get(4),v.get(5))!=(1920,1080,60):raise ValueError("expected 1080p60")
        for start,end,lane in BANDS:
            y=416 if lane==1 else 546
            v.set(1,scale*start+offset)
            obs=[]
            for i in range((end-start)*scale):
                ok,m=v.read()
                if not ok:raise EOFError(i)
                b,g,r=m[y-1:y+2,970:1110].astype(np.int16).transpose(2,0,1)
                n=int(np.median(((b>r+40)&(b>153)&(g>r+22)).sum(axis=1)))
                obs.append((start+i/scale,edges(m)[lane-1],n))
            stops=[t for j,(t,x,hp) in enumerate(obs) if 1070<x<1120 and j+scale*6<len(obs) and
                all(abs(q[1]-x)<=1 for q in obs[j:j+scale*6])]
            yield stops[:1],obs
    finally:v.release()

def run(folder,paths):
    from combat import CE
    opts=dict(block_poll=True,poll_window=True,contact_wait=True,defer_block_target=True)
    logs=[CE(**o).run_frames()['log'] for o in ({},opts)]
    rows=[]
    for vid,(path,clock) in enumerate(zip(paths,[(2,480),(1,891),(2,343),(1,917)],strict=True),1):
        for (start,end,lane),(stops,obs) in zip(BANDS,measure(path,*clock),strict=True):
            stop,=stops
            # Reviewed single-pixel losses. Reject compression noise and
            # isolated flicker by requiring at least three stable samples.
            marks=[]
            for i in range(3,len(obs)-2):
                t,x,n=obs[i]
                if (t>stop and (not marks or n<marks[-1][1]) and n<obs[i-1][2] and max(r[2] for r in obs[i:i+3])<
                    min(r[2] for r in obs[i-3:i])):marks.append((t,n))
            name=f'soul1@(4, {lane})'
            def events(log):
                block,=[e for e in log if e['event']=='block' and e['name']==name and start<=e['frame']<end]
                hits=[e['frame'] for e in log if e['event']=='damage' and e['source']==block['id'] and e['target']==name]
                return block['frame'],hits
            (b0,d0),(b1,d1)=map(events,logs)
            if len(marks)!=len(d0):raise ValueError((vid,start,stop,marks,d0))
            for j,((f,n),p0,p1) in enumerate(zip(marks,d0,d1,strict=True),1):
                rows.append([vid,lane,j,stop,b0,b1,f,n,p0,p0-f,p1,p1-f,f-stop,p1-b1])
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/'hound.csv').open('w',newline='',encoding='utf-8-sig') as fp:
        csv.writer(fp).writerows([['video','lane','hit','visible_stop','block_v8','block_poll',
            'hp_F','blue_px','damage_v8','error_v8','damage_poll','error_poll','visible_elapsed','elapsed_poll'],*rows])
    for v in range(1,5):
        subset=[r for r in rows if r[0]==v]
        print(v,[r[6] for r in subset],[(sum(abs(r[i])<=1 for r in subset),max(abs(r[i]) for r in subset)) for i in (9,11)])
if __name__=='__main__':run(Path(sys.argv[1]),sys.argv[2:])
