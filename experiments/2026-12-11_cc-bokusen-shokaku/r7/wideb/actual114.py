"""Replay observed openings, including the delayed Fortune of A109b."""
from width114 import *
from six import WaitStone,start,T
from ridge_turn import branch
from coin_window import trial
from live_compare import rows,align_ready,recorded_actions
def recorded(k):
    a=align_ready(rows(k))[0]
    if k==109:a.extend(dict(x,game_t=round(x['game_t']+106.38,2) if x['game_t']<80 else x['game_t']) for x in rows('109b'))
    r=recorded_actions([x for x in a if x['game_t']<=154.15 and x['id']!='ahead154'])
    assert len(r)==45
    if k in (115,116):
        q=[dict(e,t={166.5:165.5,174.65:173.59}.get(e["t"],e["t"])) for e in times(174.65,188,191.7)]
        return r+q[45:]
    q={102:inputs((7,0)),109:keep(154.15),113:times(174.65,188,191.7),114:[dict(e,t=164.6) if e["t"]==166.5 else e for e in times(174.65,188,191.7)]}[k]
    return r+q[45:]
def open_run(k,seed,fix=False):
    q=recorded(k)
    b=WaitStone(start(dict(T,events=q),seed,'launch').plan);b.interval_f=9;b.shape='tile'
    if b.run(500,pause=104.811)!=b:return b
    if fix:b.dp=16;b.rec.phase=461
    if b.run(500,pause=139)!=b:return b
    b=branch(b,21,False)
    if b.run(500,pause=147)!=b:return b
    return trial(b,q[41]['t'],q[42]['t'],3.97,.6,0,.18,1.13 if k in (113,114) else 1.07,resume=True,return_failure=True)
if __name__=='__main__':
    for k in (102,109,113):
        for fix in (False,True):
            b=open_run(k,3180,fix)
            if not b:print(k,fix,'no coin');continue
            print(k,fix,b.t,b.dp,b.kills,b.errors,b.leaks,[(e['t'],e['target']) for e in b.log if e['event']=='coin'])
