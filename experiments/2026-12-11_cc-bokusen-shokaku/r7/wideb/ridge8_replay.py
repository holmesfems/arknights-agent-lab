"""Compare bar observations before the 100s stamp to individual Tragoedia profiles."""
from live_fall import FILM
from six import rows,recorded_actions,align_ready,T,HERE,WaitStone,json,ProcessPoolExecutor
from statistics import mean

def observed(k):
    a=json.loads((FILM/f'G3A{k}/bar8.json').read_text())
    return [next((r[0] for r in a if lo<r[0]<hi and mn<=r[2]<=mx and 239<=r[4]<=248),None)
            for lo,hi,mn,mx in [(38,46,80,90),(42,49,58,69),(52,59,38,48)]]

def run(k):
    events=recorded_actions([x for x in align_ready(rows(k))[0] if x['game_t']<80])
    real=observed(k)
    out=[]
    for delay,radius in [(None,1.6),(1,1.6),(None,1.3),(1,1.3)]:
        cfg=dict(ines_s2_dp='launch',ines_s2_windup_f=9,nerve_splash=radius,trago_s3_impact_f=delay)
        b=WaitStone(dict(T,events=events,seed=3106,model=cfg))
        b.run(500,pause=79)
        hits=[r['t'] for r in b.log if r['event']=='hit' and r.get('target')==8]
        bursts=[r['t'] for r in b.log if r['event']=='burst' and r.get('id')==8]
        pred=[round(x,3) for x in hits[:1]+bursts[:2]]
        err=round(mean(abs(x-y) for x,y in zip(real,pred)),3) if len(pred)==3 and None not in real else None
        out.append(dict(k=k,delay=delay,radius=radius,seen=real,pred=pred,mae=err,errors=b.errors))
    return out

if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=sum(pool.map(run,[74,76,79,81,82,83,84,85,86,87,88,89]),[])
    (HERE/'ridge8_replay.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
    for i in range(4):
        sub=data[i::4]
        valid=[x['mae'] for x in sub if x['mae'] is not None]
        print(i,len(valid),round(mean(valid),3) if valid else None,[(x['k'],x['mae']) for x in sub])
