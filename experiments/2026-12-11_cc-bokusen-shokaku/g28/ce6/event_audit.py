"""Compare individual visual events by ordinal. A missing impact stays missing."""
import csv,json,sys
from pathlib import Path
from statistics import median
from math import ceil
from combat import CE
import flash

# Three sequences between waves (game frames). Ling staff flashes on the left.
# No interpolation for the isolated first shot or the cluttered S2 stop.
LING=[
 (2600,3100,[2690.5,2738.5,2787,2835,2883,2930.5]),
 (3200,3600,[3292,3340,3388,3435.5,3483.5,3532]),
 (4200,4900,[4267,4314.5,4362.5,4411,4459,4507,4554.5,4602.5,4651,4699,4740,4772.5,4804.5,4837]),
 (5000,5200,[5047,5079,5111,5142.5,5174.5])]
# Blue HP bar edges in measurement.py. Match by recipient and order;
# exclude deployment, manual withdrawal and the end of a flash occlusion.
HURT={'soul1@(4, 1)':[4442.5,4491],'soul1@(4, 2)':[4446,4494],
      'soul1@(5, 4)':[4437.5,4544,4649.5],'ling':[4827],
      'soul1@(6, 1)':[4907,4954.5,5015,5074.5],'baslin':[5154.5,5202.5]}
def samples(**opts):
    yield from samples_from_log(CE(**opts).run_frames()['log'])

def samples_from_log(log):
    shots=[]
    for e in log:
        if e.get('name')!='horn':continue
        kind=e['event']
        if kind=='launch':
            shots.append([e['frame'],None,e['target'],e['rounds'],None])
        elif kind in ('impact','ground_impact','miss'):
            shot=next(s for s in shots if s[2]==e['target'] and s[-1] is None)
            shot[-1]=kind
            if kind!='miss':shot[1]=e['frame']
    obs=flash.observations()
    # An altered shot count would make ordinal pairing unsafe.
    if len(shots)!=len(obs):raise ValueError(('Horn shot count',len(shots),len(obs)))
    for i,((group,start,end),(a,b,target,n,kind)) in enumerate(zip(obs,shots),1):
        for event,f,pred in [('horn_launch',start,a),('horn_impact',end,b)]:
            yield (event,i,group,f,pred,target,n,kind)
    for start,end,observed in LING:
        events=[e for e in log if e.get('name')=='ling' and e['event']=='launch' and start<=e['frame']<end]
        for i,f in enumerate(observed,1):
            e=events[i-1] if i<=len(events) else {}
            yield ('ling_launch',i,str(start),f,e.get('frame'),e.get('target'),1,'')
    for y,f in [(1,4491),(2,4494)]:
        name='soul1@(4, '+str(y)+')'
        actual=next((e['frame'] for e in log if e['event']=='death' and e['name']==name),None)
        yield ('summon_hp_empty',y,name,f,actual,None,None,'')
    for name,measured in HURT.items():
        hits=[x for x in log if x['event']=='damage' and x['target']==name and 4390<=x['frame']<=5219]
        for i,f in enumerate(measured):
            pred=hits[i]['frame'] if i<len(hits) else None
            yield ('ally_damage',i+1,name,f,pred,name,None,'')

def summary(rows):
    out={}
    for key in sorted({row[0] for row in rows}):
        seq=[x for x in rows if x[0]==key]
        errors=sorted(abs(r[4]-r[3]) for r in seq if r[4] is not None)
        out[key]=dict(total=len(seq),matched=len(errors),within1=sum(x<=1 for x in errors),
            within5=sum(x<=5 for x in errors),median=median(errors) if errors else None,
            p90=errors[ceil(len(errors)*.9)-1] if errors else None,
            maximum=max(errors,default=None))
    return out

if __name__=='__main__':
    old=list(samples(horn_cycle=False))
    new=list(samples())
    report=dict(previous=summary(list(samples(motion=False))),before_tracking=summary(list(samples(tracking=False))),
                before_summon_scan=summary(list(samples(summon_scan=False,horn_cycle=False))),
                v5=summary(old),current=summary(new))
    for period in range(1,6):
        try:report[f'scan_{period}']=summary(list(samples(scan_period=period)))
        except ValueError as exc:
            if not isinstance(exc.args[0],tuple) or exc.args[0][0]!='Horn shot count':raise
            report[f'scan_{period}']=dict(mismatch=exc.args[0])
    print(json.dumps(report,indent=1))
    if len(sys.argv)>1:
        root=Path(sys.argv[1])
        root.mkdir(exist_ok=True,parents=True)
        report['before_contact']=summary(list(samples(contact_model=False)))
        (root/'CE6-events.json').write_text(json.dumps(report,indent=1),'utf8')
        with (root/'CE6-events.csv').open('w',encoding='utf-8-sig',newline='') as fp:
            writer=csv.writer(fp)
            writer.writerow(['イベント','群内番号','区分','録画フレーム','実測F','前回F','前回誤差','今回F','今回誤差','予測標的','予測弾数','予測結果'])
            for a,b in zip(old,new,strict=True):
                assert a[:4]==b[:4]
                writer.writerow([*b[:3],int(2*b[3]+480),b[3],a[4],None if a[4] is None else a[4]-a[3],
                                 b[4],None if b[4] is None else b[4]-b[3],*b[5:]])
