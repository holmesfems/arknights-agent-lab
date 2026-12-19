"""Measure the first two skill kills using the video counter, independently of simulation."""
import sys
sys.path.insert(0,'g28/motion')
from midpoint import digits, recording, panel, cv, np, f, json, Path, configure

def observe(k):
    name=f'G3A{k:02}'
    refs=np.stack([digits(cv.imread(str(panel.OUT/'G3A05'/f'{i}.jpg'))) for i in (2250,2354,2515)])
    run=[]
    changes=[]
    bars=[]
    for t,i,_ in recording(panel,name):
        if not 33<t<41:continue
        im=cv.imread(str(panel.OUT/name/f'{i}.jpg'))
        errors=np.abs(refs-digits(im)).mean(axis=(1,2))
        label=int(errors.argmin())+1
        if not run or run[-1][2]!=label or i!=run[-1][1]+1:run=[]
        run.append([t,i,label,round(float(errors.min()),2)])
        if len(run)==3 and (not changes or changes[-1][2]!=label):changes.append(run[0])
        b,g,r=im[194,360:389].astype(int).T
        blue=int(((b>155)&(b>r+40)&(g>r+30)).sum())
        if not bars or bars[-1][2]!= (blue>=8):bars.append([t,i,blue>=8])
    return dict(hud=changes,bar=bars)

def predict(k,mode,video):
    import measure_s3
    plan=measure_s3.chart(k)
    b=configure(type('Trial',(f.Base,),{'trace_motion':True}),mode)(plan,False)
    r=b.run(44,[],30)
    assert not r["errors"]
    kills=[x["t"] for x in r["log"] if x["event"]=="kill" and x["id"]<len(f.battle.DATA["spawns"])]
    hits=[x["t"] for x in r["log"] if x["event"]=="hit" and str(x["target"]).startswith("彷徨の檻") and 33<x["t"]<41]
    assert [x[2] for x in video["hud"]]==[1,2,3]
    assert [x[2] for x in video["bar"]]==[False,True,False]
    def errors(times,rows):
        return [round((t-x[0])*30,3) for t,x in zip(times,rows[1:])]
    seq=measure_s3.trial(plan,mode)
    return dict(kills=kills[1:3],hits=hits,kill_delta=errors(kills[1:3],video["hud"]),
                bar_delta=errors(hits,video["bar"]),upper=[abs(x["position"][1])<.5
                if "position" in x else None for x in seq],
                captures=[x for x in r["log"] if x["event"]=="capture" and x["t"]<41])

if __name__=='__main__':
    data={}
    for k in (3,4,5,116):
        video=observe(k)
        row=data[k]=dict(video=video)
        for m in ('direct-retry','direct-entry','direct-capture'):
            p=row[m]=predict(k,m,video)
            print(k,m,p["kill_delta"],p["bar_delta"],p["upper"])
    Path(sys.argv[1]).write_text(json.dumps(data,ensure_ascii=False,indent=1),'utf8')

