"""Small first-divergence summaries plus optional detailed evidence. Uses only logged actions."""
from engine import *
from statistics import mean
from convert import FILM
import re

FIELDS=('kills','dp','slots','life','stock','hand','sp','card_count')
def audit(name,mode,detail=True):
    plan=read(HERE/'inputs'/f'{name}.json')
    raw=read(HERE/'logs'/f'{name}.json')
    stream=raw['stream']
    end=stream[-1]['t']
    b=Model(plan,variant=mode,trace=True)
    samples=sorted({o['t'] for o in stream}|{t for t in range(0,int(end)+1)}|{end})
    r=b.run(end,samples)
    frames={f['t']:f for f in r['frames']}
    first=None;last=None;delta={};errs=defaultdict(list);points=[]
    count=0
    for o in stream:
        t=o['t'];idx=o.get('event')
        if t>b.t:break
        f=frames.get(t)
        if idx is not None and idx>=len(b.obs):
            delta['action']=dict(t=t,expected=o['id'],error=b.errors[:1])
            break
        if idx is not None:
            pred=b.obs[idx]
            count=idx+1
        elif count<len(b.before) and b.before[count]['t']==t:
            pred=b.before[count]
        elif f:
            pred=f['state']
        else:continue
        if o.get("error") and o.get("card_count") is None:continue
        prev=b.before[idx] if idx is not None else pred
        point=dict(part=o['part'],at=o['id'],t=t,frame=o['frame'])
        diff={}
        for key in FIELDS:
            actual=o.get(key)
            value=pred.get(key)
            if key=='life':value=f.get('life') if f else None
            if key=='sp':
                unit=(o.get('intended') or {}).get('name')
                value=prev['ready'].get(unit)
            if value is None or actual is None:continue
            errs[key].append(int(value!=actual) if key=='hand' else abs(value-actual))
            if value!=actual:
                diff[key]=[value,actual]
                delta.setdefault(key,dict(**point,pair=diff[key]))
        if diff and not first:
            first=dict(**point,previous=last,delta=diff,
                       causes=[{'dp':'income/refund clock or HUD','slots':'deploy/death/display',
                                'kills':'attack, printing or movement','sp':'SP clock'}.get(k,k) for k in diff])
        if not diff:last=point
        points.append([o['part'],o['id'],t,pred['dp'],pred['kills'],pred['slots'],pred['stock'],pred['hand'],pred['reserve'],diff])
    if first is None and delta.get('action'):first=delta['action']
    failed=[o for o in stream if o['error']]
    attempts=[]
    for o in failed:
        if not o.get('intended'):
            if o.get('condition'):
                f=frames.get(o['t'])
                attempts.append(dict(id=o['id'],t=o['t'],condition=o['condition'],actual=o.get('observed'),
                                     dp_model=f['dp'] if f else None,model_ok=None))
            continue
        if o['t']>b.t:
            attempts.append(dict(id=o['id'],t=o['t'],error=o['error'],model_ok=None))
            continue
        p=deepcopy(plan)
        p['events']=[plan['events'][x['event']] for x in stream[:stream.index(o)] if 'event' in x]+[o['intended']]
        trial=Model(p,variant=mode)
        trial.run(o['t'])
        attempts.append(dict(id=o['id'],t=o['t'],error=o['error'],model_ok=trial.done==len(p['events']),
                             reason=trial.errors[:1],check=trial.checks[-1] if trial.checks and trial.checks[-1]['t']==o['t'] else None))
    if first is None and attempts and attempts[0]['model_ok']:
        first=dict(attempt=attempts[0]['id'],t=attempts[0]['t'],previous=last)
    hits=[x for x in b.log if x['event']=='hit']
    leak=None
    if b.leaks:
        leak=dict(b.leaks[0])
        taken=[x for x in hits if x['target']==leak['id']]
        leak.update(first=taken[0]['t'] if taken else None,last=taken[-1]['t'] if taken else None)
    wounds=[x for x in hits if isinstance(x['target'],str)]
    deaths=[]
    for d in b.deaths:
        taken=next((x for x in reversed(wounds) if x['target']==d['name'] and x['t']==d['t']),None)
        deaths.append(dict(**d,source=taken['source'] if taken else None))
    brief=dict(first_prediction_delta=first,through=b.t,status=r['outcome'],error=b.errors[:1],leak=leak,
               lost=[x for x in deaths if x['name'] in b.load],
               attempts=attempts,metrics={k:[len(v),round(mean(v),5)] for k,v in errs.items()},
               card_errors=[(o['part'],o['t'],o['expected_cards'],o['card_count']) for o in stream if o['card_count'] is not None],
               actual_trago_exit_frames=raw['death_frames'],last_observed_s=end)
    if detail:

        history=[x for x in b.log if x['event'] in ('lock','coin','coin_miss','impact_attempt','death','cancel') or
                 x['event']=='hit' and isinstance(x['target'],str)]
        save(f'evidence/{name}_{mode}.json',dict(first_by_field=delta,stones=b.checks,combat=history,
             positions={t:f['enemies'] for t,f in frames.items() if t>=100 or t%5==0},
             stage=b.stage.events,points=points,
             skill=[(t,f['state']['sp']) for t,f in frames.items() if t in {o['t'] for o in stream}]))
    save(f'brief/{name}_{mode}.json',brief)
    return brief

if __name__=='__main__':
    for n in sys.argv[1:] or [p.stem for p in sorted((HERE/'inputs').glob('*.json'))]:
        for m in ('r5','field'):
            q=audit(n,m)
            print(n,m,round(q['through'],2),q['status'],(q['first_prediction_delta'] or {}).get('t'),flush=True)

