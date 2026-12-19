"""Goal 5 / Run50. One row per actual step and per scheduled kill, no state repairs."""
import csv,json,argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from run50_block import Trial,squad
from run50 import SOURCE,SEEDS,OUT
DEST=OUT/'goal5'
FIELDS=('kills','dp','slots')
def read(path):return json.loads(path.read_text('utf-8-sig'))
def observations():
    obs=read(SOURCE/'observed.json')['observations']
    plan=squad.inputs()['events']
    with (SOURCE/'steps.csv').open(encoding='utf-8-sig',newline='') as f:
        steps=list(csv.DictReader(f))
    rows=[];index=0
    for s,(t,key,*values) in zip(steps,obs,strict=True):
        assert key==s['step'] and t==float(s['logged_game_s'])
        action=s['event_index']!=''
        if action:
            assert index==int(s['event_index']) and plan[index]==json.loads(s['replay'])
        rows.append(dict(t=t,key=key,index=index,action=action,observed=dict(zip(FIELDS,values))))
        index+=int(action)
    assert index==len(plan)
    return rows

class Monitor(Trial):
    def action(self,a):
        before=self.frame(self.t)
        try:
            super().action(a)
        except (ValueError,KeyError,TypeError,IndexError) as err:
            self.calls.append((before,None,str(err)))
            raise
        self.calls.append((before,self.frame(self.t),None))

def gaps(rows,key):
    out=[];current=None
    for i,row in enumerate(rows):
        delta=row['delta'].get(key)
        if delta is None:continue
        if delta:
            if current is None:
                current=dict(first=i,t=row['t'],peak=delta,recovery=None)
                out.append(current)
            if abs(delta)>abs(current['peak']):current['peak']=delta
        elif current is not None:
            current['recovery']=row['t']
            current=None
    return out

def align(obs,b):
    frames={x['t']:x for x in b.frames}
    rows=[];states=[]
    for o in obs:
        i=o['index'];t=o['t'];error=None
        if o['action']:
            _,x,error=b.calls[i] if i<len(b.calls) else (None,None,None)
        elif i<len(b.calls) and b.calls[i][0]['t']==t:
            x=b.calls[i][0]
        else:
            x=frames.get(t)
        pred={k:int(x[k]) for k in FIELDS} if x else {}
        delta={k:v-o['observed'][k] for k,v in pred.items() if o['observed'][k] is not None}
        rows.append(dict(o,pred=pred,delta=delta,error=error,as_of=x['as_of'] if x else None))
        states.append(x)
    return rows,states

def compare_kills(b,hud):
    kills=[x for x in b.log if x['event']=='kill' and x['id']<len(squad.DATA['spawns'])]
    assert len(kills)==b.kills
    out=[]
    for h in hud:
        k=kills[h['n']-1] if len(kills)>=h['n'] else None
        # Distance to the nearest edge, signed. No midpoint interpolation.
        d=round(k['t']-min(max(k['t'],h['lo']),h['hi']),4) if k else None
        out.append(dict(h,pred=k,delta=d))
    return out

def replay(task):
    mode,seed,diagnostic,details,*extra=task
    offset=extra[0] if extra else 0
    obs=observations();hud=read(DEST/'hud.json')
    plan=squad.inputs()
    if len(extra)>1:
        plan['model']=dict(plan.get('model',{}),**extra[1])
    if offset:
        for o in obs:
            if o['key'] in ('s302_retreat_exusiai','s307_deploy_ines'):
                plan['events'][o['index']]['t']=round(o['t']+offset/30,7)
    b=Monitor(dict(plan,seed=seed),diagnostic)
    b.mode=mode;b.fish_cost=2;b.calls=[]
    result=b.run(330,samples=[x['t'] for x in obs])
    rows,states=align(obs,b)
    edges=compare_kills(b,hud)
    score=dict(soldier_wait_f=b.soldier_wait_f,ash_line=b.ash_line,defense_order=b.defense_order,enemy_stack=b.enemy_stack,offset=offset,mode=mode,seed=seed,diagnostic=diagnostic,outcome=result['outcome'],
               victory=bool(result['valid'] and result['outcome']=='VICTORY' and b.life==1 and b.kills==57 and b.done==71),
               stop=b.t,done=b.done,kills=b.kills,leaks=b.leaks,errors=b.errors,
               observed=sum(bool(x['pred']) for x in rows),
               exact={k:sum(x['delta'].get(k)==0 for x in rows) for k in FIELDS},
               gaps={k:gaps(rows,k) for k in FIELDS},
               within=sum(x['delta']==0 for x in edges),near=sum(x['delta'] is not None and abs(x['delta'])<=.5 for x in edges))
    if details:
        events=sorted(b.log+[dict(x,event='stage') for x in b.stage.events],key=lambda x:x['t'])
        return dict(score=score,rows=rows,edges=edges,states=states,events=events)
    return dict(score=score,steps=[x['delta'] for x in rows],edges=[x['delta'] for x in edges])

def dump(name,data):
    (DEST/name).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False),'utf8')
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--seed',type=int,default=0)
    p.add_argument('--panel',action='store_true')
    args=p.parse_args()
    detail=[replay((m,args.seed,d,True)) for m,d in [('deployment',False),('floor',False),('floor',True)]]
    # Previously published winning sensitivity case, separate from fixed-input trials.
    detail.append(replay(('floor',2003,False,True,-2)))
    detail.append(replay(('floor',2003,False,True,-2,dict(soldier_wait_f=0,ash_line=False,defense_order='percent_first'))))
    detail.append(replay(('floor',0,False,True,0,dict(enemy_stack='multiply'))))
    for r in detail:
        s=r['score']
        print(s['mode'],s['diagnostic'],s['outcome'],s['stop'],s['done'],s['kills'],s['observed'],s['exact'],s['within'],s['near'],s['leaks'][:1])
    dump('timeline.json',detail)
    template=OUT/'goal5_view.html'
    if template.exists():
        data=(DEST/'timeline.json').read_text('utf8').replace('</','<\\/')
        (DEST/'index.html').write_text(template.read_text('utf-8-sig').replace('__DATA__',data),'utf8')
    if args.panel:
        with ProcessPoolExecutor(max_workers=5) as pool:
            panel=list(pool.map(replay,[(m,s,False,False) for m in ['deployment','floor'] for s in [50002,*SEEDS]]))
        dump('panel.json',panel)
        for mode in ['deployment','floor']:
            subset=[x for x in panel if x['score']['mode']==mode]
            print(mode,Counter(x['score']['outcome'] for x in subset))
            for k in FIELDS:
                print(k,next((i for i in range(120) if all(x['steps'][i].get(k) not in (None,0) for x in subset)),None))
if __name__=='__main__':main()
