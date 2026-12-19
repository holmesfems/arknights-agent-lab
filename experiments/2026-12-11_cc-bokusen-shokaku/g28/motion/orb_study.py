import sys
sys.path.insert(0,'g28/motion')
from midpoint import *
def detect(k):
    folder=panel.OUT/f"G3A{k:02}"
    ref=cv.imread(str(panel.OUT/'G3A05/1773.jpg'))[147:182,421:438]
    rows=[]
    for t,i,_ in recording(panel,folder.name):
        if not 22.5<t<24:continue
        pic=cv.imread(str(folder/f"{i}.jpg"))
        _,score,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(pic[120:212,404:451],ref,cv.TM_CCOEFF_NORMED))
        b,g,r=pic[205:233,408:440].astype(int).transpose(2,0,1)
        cnt=int(((b>220)&(r>165)&(g>130)&(b>g+5)).sum())
        rows.append([t,i,round(score,3),x+404,y+120,cnt])
    return rows
def compare(k,rows,mode):
    from measure_s3 import chart
    b=configure(type("Trial",(f.Base,),{"trace_motion":True}),mode)(chart(k),False)
    r=b.run(24,[],30)
    assert not r['errors']
    events=[x for x in r['log'] if x.get('name')==f.battle.TRAG and 22.5<x['t']<24]
    attack=next(x for x in events if x['event']=='attack')
    launch=next((x['t'] for x in events if x['event']=='launch'),attack['launch'])
    impact=next(x["t"] for x in events if x["event"]=="impact")
    # First rise of the projectile template, validated by the following frames.
    start=next(x for i,x in enumerate(rows[:-2]) if x[2]>.48 and rows[i+2][2]>.72)
    hit=next(x for x in rows if x[0]>start[0] and x[5]>95)
    return dict(start=start,hit=hit,launch=launch,impact=impact,
                delta=[round(30*(launch-start[0]),3),round(30*(impact-hit[0]),3)])

if __name__=='__main__':
    data={}
    for k in (5,3,4,116):
        rows=detect(k)
        data[k]={m:compare(k,rows,m) for m in ("direct-capture","direct-orb")}
        print(k,[x["delta"] for x in data[k].values()])
    Path(sys.argv[1]).write_text(json.dumps(data),'utf8')
