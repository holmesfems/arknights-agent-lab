"""Compare turning at checkpoint centres vs inside an approach radius."""
from ridge8_replay import *
from math import dist
class Turning(WaitStone):
    reach=0
    def spawn(self,i,key,route,*,wave=False):
        super().spawn(i,key,route,wave=wave)
        e=self.enemies[i]
        if not self.reach or e['air'] or e['_steps'][:3]!=[['MOVE',[6,5]],['MOVE',[6,3]],['MOVE',[5,3]]]:return
        prev=e['pos']
        left=0
        for j in reversed(range(len(e['_path']))):
            kind,pos,done=e['_path'][j]
            assert kind=='MOVE'
            length=dist(prev,pos)
            if done in (0,1,2) and length>self.reach:
                pos=tuple(x+(y-x)*self.reach/length for x,y in zip(pos,prev))
                e['_path'][j]=(kind,pos,done)
            left+=dist(prev,pos)
            prev=pos
        e['remaining']=left

def run_turn(k):
    events=recorded_actions([x for x in align_ready(rows(k))[0] if x['game_t']<80])
    real=observed(k)
    out=[]
    for reach in [0,.1,.2,.3,.4,.5]:
        cfg=dict(ines_s2_dp='launch',ines_s2_windup_f=9,nerve_splash=1.3,trago_s3_impact_f=1)
        b=Turning(dict(T,events=events,seed=3106,model=cfg))
        b.reach=reach
        b.run(500,pause=79)
        hits=[r['t'] for r in b.log if r['event']=='hit' and r.get('target')==8]
        bursts=[r['t'] for r in b.log if r['event']=='burst' and r.get('id')==8]
        pred=[round(x,3) for x in hits[:1]+bursts[:2]]
        err=round(mean(abs(x-y) for x,y in zip(real,pred)),3) if len(pred)==3 and None not in real else None
        out.append(dict(k=k,reach=reach,seen=real,pred=pred,mae=err,errors=b.errors))
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(run_turn,[74,76,79,81,82,83,84,85,86,87,88,89]),[])
    (HERE/'ridge8_turn.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
    for i in range(6):
        sub=data[i::6]
        valid=[x['mae'] for x in sub if x['mae'] is not None]
        print(i,len(valid),round(mean(valid),3) if valid else None,[x['mae'] for x in sub])
