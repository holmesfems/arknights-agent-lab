"""Rebuild local replay data after trace.py and sync.py."""
from pathlib import Path
import json
here=Path(__file__).resolve().parent
def read(p):return json.loads((here/p).read_text(encoding='utf8'))
data={}
for lab in ['D02','water8']:
    item=data[lab]=dict(clock=read('sync/'+lab+'.json'))
    for v in ['G2','A','B','C','plus','P','Q','F']:
        trace=read(f'{lab}-{v}.js.json')
        events=read(f'{lab}-{v}-events.json')
        assert len(trace)==901 and all(abs(t[0]-n/5)<1e-6 for n,t in enumerate(trace))
        first=next((e for e in events['log'] if e['event']=='leak'),None)
        item[v]=dict(frames=trace,error=next(iter(events['actions']),None),leak=first,
            stamps=[x for x in events['stage'] if x['op'] in ('steal','write','swim','dive','surface','theft_end')])
    assert all((here/f'sync/{lab}-{n}.jpg').exists() for n,t in item['clock'])
(here/'replay.js').write_text('const archive='+json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf8')

