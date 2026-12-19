"""Early last bends only on uninterrupted routes with an implicit turn before goal."""
from ridge8_replay import *
from upper_corner import turn
class Bends(WaitStone):
    early=.25
    def spawn(self,i,key,route,*,wave=False):
        super().spawn(i,key,route,wave=wave)
        e=self.enemies[i]
        path=e['_path']
        if len(path)>=4 and path[2][1]==(3,0) and path[3][1]!=(3,1):return
        turn(e,self.early)

def measure(k):
    events=recorded_actions([x for x in align_ready(rows(k))[0] if x['game_t']<80])
    real=observed(k)
    out=[]
    for early in [0,.25,.5]:
        cfg=dict(ines_s2_dp='launch',ines_s2_windup_f=9,nerve_splash=1.3,trago_s3_impact_f=1)
        b=Bends(dict(T,events=events,seed=3106,model=cfg))
        b.early=early
        b.run(500,pause=79)
        hits=[r['t'] for r in b.log if r['event']=='hit' and r.get('target')==8]
        bursts=[r['t'] for r in b.log if r['event']=='burst' and r.get('id')==8]
        pred=[round(x,3) for x in hits[:1]+bursts[:2]]
        err=round(mean(abs(x-y) for x,y in zip(real,pred)),3) if len(pred)==3 and None not in real else None
        out.append(dict(k=k,early=early,seen=real,pred=pred,mae=err,errors=b.errors))
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(measure,[74,76,79,81,82,83,84,85,86,87,88,89]),[])
    (HERE/'ridge8_bends.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
    for i in range(3):
        sub=data[i::3]
        valid=[x['mae'] for x in sub if x['mae'] is not None]
        print(i,len(valid),round(mean(valid),3) if valid else None,[x['mae'] for x in sub])
