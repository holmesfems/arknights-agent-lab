"""Measure READY -> resume -> orange SP UI for Mantra at (2,1). Archived JP 1600x900 only."""
from align import cv,OUT,FILM,r6,sys,json,read_fill
from model import Model
from copy import deepcopy
import numpy as np
import csv

def signs(im):
    b,g,r=im[552:600,970:1115].transpose(2,0,1)
    ready=((g>170)&(r>100)&(b<120)&(g>=r)).mean()>=.3
    running=im[79:106,445:1155,2].max()>190
    b,g,r=im[94:167,505:572].transpose(2,0,1)
    icon=((g>137)&(r>180)&(b<75)).sum()>180
    b,g,r=im[298:304,501:584].astype(float).transpose(2,0,1)
    orange=((r-g>40)&(r>170)&(b<65)).mean()>.8
    return tuple(map(bool,(ready,running,icon,orange)))

def window(record):
    part,end=record['frames'][1]
    with (FILM/part/'battle.frames.csv').open(encoding='utf-8-sig') as f:
        stamps={int(r['frame']):float(r['elapsed_sec']) for r in csv.DictReader(f)}
    cap=cv.VideoCapture(str(FILM/part/'battle.mp4'))
    pics={}; states={}
    try:
        first=end-45
        cap.set(1,first)
        for i in range(first,end+25):
            ok,im=cap.read()
            if not ok: raise ValueError((part,i))
            pics[i]=im
            states[i]=signs(im)
    finally: cap.release()
    ready=next(i for i,s in states.items() if s[0])
    close=next(i for i,s in states.items() if i>ready and not s[0])
    resume=next(i for i,s in states.items() if i>=close and s[1] and s[2])
    onset=next(i for i,s in states.items() if i>resume and s[1] and s[3])
    assert all(states[i][1:] == (True,True,False) for i in range(resume,onset))
    assert states[onset][2]==False and states[onset+1][3]
    cycle=int((record['raw'][1]+18)//40)
    frames=[ready,close,resume,onset-1,onset]
    gauges=[round(float(read_fill(pics[i][:,:,::-1],cycle)),4) for i in frames]
    tiles=[]
    for i,label in zip(frames,['READY','panel off','resume','last green','orange']):
        crop=pics[i][414:643,938:1148] if i==ready else pics[i][87:316,439:649]
        band=np.zeros((23,210,3),np.uint8)
        cv.putText(band,f'{part} {i} {label}',(4,17),0,.45,(255,255,255),1,cv.LINE_AA)
        tiles.append(np.vstack((band,crop)))
    return dict(ready=ready,panel_off=close,resume=resume,orange=onset,gauges=gauges,
                video_frames=onset-resume,elapsed_s=round(stamps[onset]-stamps[resume],4)),np.hstack(tiles)

def shift(plan,index,frames):
    q=deepcopy(plan)
    a=q['events'][index]
    a['t']=round(a['t']+frames/30,7)
    if index+1<len(q['events']) and a['t']>q['events'][index+1]['t']:raise ValueError('order changed')
    return q

def experiment(plan,index):
    # Only a timing sensitivity test. No implied permission to press an unready skill.
    cut=plan['events'][index]['t']-.001
    base=Model(plan)
    assert base.run(175,pause=cut) is base
    rows={}
    for f in (0,9,10):
        b=base.fork(shift(plan,index,f))
        r=b.run(175,[117.27,119.44,140.12])
        rows[f]=dict(outcome=r['outcome'],through=b.t,error=b.errors[:1],leak=b.leaks[:1],
                     captures=[(e['t'],e['pos'],e['ids']) for e in b.log if e['event']=='capture' and 105<=e['t']<120],
                     checkpoints=[(s['t'],s['dp'],s['kills'],s['units'].get('彷徨の檻@6,3',{}).get('hp')) for s in r['frames']])
    return rows

if __name__=='__main__':
    results={};sheets=[]
    for p in sorted((OUT/'observed').glob('G3A??.json')):
        record=r6.read(p.with_suffix('.audit.json'))['audit'][0]
        data,img=window(record)
        sheets.append(img)
        print(p.stem,data)
        data['strict']=experiment(r6.read(p),record['indices'][1])
        print([(k,v['through'],v['checkpoints'][0][-1]) for k,v in data['strict'].items()])
        results[p.stem]=data
    (OUT/'activation.json').write_text(json.dumps(results,ensure_ascii=False,indent=1)+'\n','utf8')
    assert cv.imwrite(str(OUT/'activation.jpg'),np.vstack(sheets))

