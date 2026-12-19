from guidance_audit import PRE_MOVE,references
from volley_audit import assess,run_chart
from pathlib import Path
import json,csv,sys
FACING=dict(PRE_MOVE,height_planar=1.,horn_offset=.73,s2_offset=.72,s2_forward=True)
def predict(settings,skip):
    result=run_chart(settings,22,skip)
    log=[e for e in result['log'] if e.get('name')=='horn']
    a=[e['frame'] for e in log if e['event']=='launch']
    b=[e['frame'] for e in log if e['event'] in ('impact','ground_impact')]
    return list(zip(a,b,strict=True))

SNAPSHOT=dict(FACING,snapshot_range=True)
# Reviewed images on recording four. All readings are measurement inputs only.
# S2 consumption; ordinary shots use first light. #50 is a melee hit.
START=[1084,1169,1254,1339,1424,1509,1594,1679,1764,
       1838,2142,2250,2335,2420,2454,2508,2594,2678,2764,2848,2933,3018,3103,
       3188,3273,3508,3593,3678,3763,4203,4318,4488,4658,4827,4998,5051,
       6101,6244,6386,6529,6671,7304,7946,8089,8272,8415,8556,8699,8841,9151,9292,9366,9509]
END=[1104,1179,1264,1349,1435,1520,1604,1694,1775,1850,2162,2269,2354,2440,
     2464,2528,2604,2689,2774,2859,2944,3037,3115,3199,3284,3530,3609,3690,3775,
     4223,4344,4509,4681,4851,5021,5076,6147,6280,6411,6550,6690,7350,7981,
     8112,8319,8453,8601,8731,8862,9152,9329,9396,9529]

def fourth(out):
    with (out/'edges.csv').open() as f:
        edges={(int(r['image']),r['kind']) for r in csv.DictReader(f)}
    for n,(i,j) in enumerate(zip(START,END,strict=True),1):
        kind='ammo' if 10<=n<=15 or 30<=n<=36 or 42<=n<=51 else 'light'
        end='lower' if n==36 else 'strong' if n==50 else 'blast'
        if (i,kind) not in edges or (j,end) not in edges:raise ValueError((n,i,j))
        # Before the speed change, between speed change and pause, after pause.
        offset,step=(917,1) if n<=30 else (-2424,2) if n<=42 else (-1923,2)
        yield 4,n,(i-offset)/step,(j-offset)/step

def run(folder,out):
    observations=[*references(folder),*fourth(out)]
    path=out/'frozen.json'
    # Optional comparison against an existing pre-measurement forecast.
    frozen=json.loads(path.read_text()) if path.exists() else dict(settings=FACING,shots={})
    if frozen['settings']!=json.loads(json.dumps(FACING)):raise ValueError('settings mismatch')
    results={}
    with (out/'events.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['model','clip','shot','release','impact','pred_release','pred_impact',
                         'release_error','impact_error','duration_error'])
        for name,opts in [('prior',PRE_MOVE),('facing',FACING),('snapshot',SNAPSHOT),
                          ('normal_only',dict(PRE_MOVE,horn_offset=.73)),
                          ('tilt30',dict(SNAPSHOT,height_planar=3**.5/2)),
                          ('normal_low',dict(SNAPSHOT,horn_offset=.725)),
                          ('normal_high',dict(SNAPSHOT,horn_offset=.735)),
                          ('skill_low',dict(SNAPSHOT,s2_offset=.715)),
                          ('skill_high',dict(SNAPSHOT,s2_offset=.725))]:
            report,_=assess(opts,folder,22)
            shots={k:predict(opts,k) for k in (0,1,3)}
            if name in frozen['shots'] and list(map(list,shots[3]))!=frozen['shots'][name]:
                raise ValueError('changed prediction')
            errors={v:[] for v in range(1,5)}
            for v,n,a,b in observations:
                seq=shots[{1:0,2:0,3:1,4:3}[v]]
                if n>len(seq):
                    writer.writerow([name,v,n,a,b,None,None,None,None,None])
                    continue
                p,q=seq[n-1]
                d=(p-a,q-b,q-p-b+a)
                writer.writerow([name,v,n,a,b,p,q,*d])
                errors[v].append((n,*d))
            report['outside']={v:[x for x in rows if max(map(abs,x[1:]))>1] for v,rows in errors.items()}
            report['counts']={k:len(s) for k,s in shots.items()}
            results[name]=report
            print(name,report['counts'],[len(x) for x in report['outside'].values()])
            if name=='snapshot':print(report['outside'])
    (out/'metrics.json').write_text(json.dumps(results,indent=1),'utf8')

if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))

