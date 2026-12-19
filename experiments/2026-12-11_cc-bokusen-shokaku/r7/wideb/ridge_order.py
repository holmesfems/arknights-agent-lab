"""Fixed-input test from 0 DP phase without a mid-stage HUD phase reset."""
from ridge_turn import branch,HERE,json
from six import start,T

def fixed(seed=2712):
    path=HERE/f'ridge_win_{seed}_152.65_189.2.json'
    events=json.loads(path.read_text('utf8'))['accepted']
    assert events[30]['value']=='Fortune' and events[33]['pos']==[9,5]
    changed=[dict(e,t={30:108.51,33:114}.get(i,e['t'])) for i,e in enumerate(events)]
    a=sorted(changed,key=lambda e:e['t'])
    b=start(dict(T,events=a),seed,'launch')
    assert b.rec.phase==0
    assert b.run(500,pause=139)==b
    c=branch(b,21,False)
    result=c.run(500)
    return dict(seed=seed,events=a,branch_at=139,windup=21,finish_step=False,
                outcome=result['outcome'],kills=c.kills,life=c.life,done=c.done,t=c.t,errors=c.errors,leaks=c.leaks)

if __name__=='__main__':
    win=fixed()
    print({k:v for k,v in win.items() if k!='events'})
    assert win['outcome']=='VICTORY' and win['done']==len(win['events']) and win['life']==1 and win['kills']==57
    (HERE/'ridge_order_2712.json').write_text(json.dumps(win,ensure_ascii=False,indent=2),'utf8')
