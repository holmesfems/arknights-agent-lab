"""Run alternating, untraced trials, excluding imports and profile selection."""
import time,statistics
from viewer import f,Path,sys,json
from modes import configure
p=f.build(5)
modes=tuple(sys.argv[2:]) or ('old','direct-capture','direct-tangent','direct-contact')
d={k:[] for k in modes}
for i in range(6):
    for k in modes[::1-2*(i%2)]:
        cls=configure(type('Trial',(f.Base,),{}),k)
        start=time.perf_counter()
        result=cls(p,False).run(117.99,[],30)
        d[k].append(time.perf_counter()-start)
        assert not result['errors']
print({k:statistics.median(v) for k,v in d.items()})
Path(sys.argv[1]).write_text(json.dumps(d),'utf8')
