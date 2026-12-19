"""Independent CE-6 annotations, indexed by nominal route and repetition."""
from stage import load,schedule
import csv,statistics,sys
from pathlib import Path

# 0-based movie images, first silhouette. Raw image numbers, never combat inputs.
# Indexed by route; within a route the spawns are chronological.
OBS={
0:[787,970],1:[1336,1517],2:[1821],3:[1820],
4:[2906,3273,3639,4003],5:[3088,3458,3822,4186],6:[3396],
7:[4552],8:[4549],9:[5640],10:[5637],11:[5824],
12:[7030,7154],13:[7091,7216],14:[7397,7521,7646],15:[7460,7584,7707],
17:[7770],18:[7027],19:[8979],20:[8978],21:[8976],
22:[10185],23:[10184],24:[10912],25:[10914],26:[10548],27:[10549]}
# First two were measured at 5s+7 images and 8s+10 images relative to 480.
def rows(data):
    seen={}
    runs={name:list(schedule(data,policy)) for name,policy in
          [('raw','nominal'),('group','group'),('unit','unit'),('fragment','fragment')]}
    reverse={e['index']:e for e in schedule(data,'fragment','reverse')}
    for j,e in enumerate(data["spawns"]):
        r=e["route"]
        idx=seen.get(r,0)
        i=OBS[r][idx]
        seen[r]=idx+1
        # The switch from 2x to 1x was at video frame 532.
        measured=(i-532)/2+(532-506)
        t=e['frame']
        yield dict(route=r,ordinal=idx,video=i,fragment=e["fragment"],nominal=t,
                   observed=measured,reverse_error=reverse[j]['frame']-measured,
                   **{k+'_error':v[j]['frame']-measured for k,v in runs.items()})
    if seen!={r:len(x) for r,x in OBS.items()}:raise ValueError(seen)

def report(records):
    for key in ('raw_error','group_error','unit_error','fragment_error','reverse_error'):
        err=[x[key] for x in records]
        obs=sorted(x['observed'] for x in records)
        pred=sorted(x['observed']+x[key] for x in records)
        diff=[p-o for p,o in zip(pred,obs)]
        print(key,'median_abs',statistics.median(map(abs,err)),'range',min(err),max(err),
              'within_one',sum(abs(v)<=1 for v in err),
              'ordered_intervals_within_one',sum(abs(y-x)<=1 for x,y in zip(diff,diff[1:])))
        for f in sorted(set(x["fragment"] for x in records)):
            a=[x[key] for x in records if x['fragment']==f]
            if key=='fragment_error':print(f,min(a),statistics.median(a),max(a))
if __name__=='__main__':
    records=list(rows(load()))
    report(records)
    with Path(sys.argv[1]).open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=records[0])
        writer.writeheader()
        writer.writerows(records)

