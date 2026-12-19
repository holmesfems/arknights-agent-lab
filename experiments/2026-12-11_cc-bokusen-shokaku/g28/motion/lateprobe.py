import sys
sys.path.insert(0,'g28/motion')
from viewer import *
from modes import configure
from math import dist
def trace(k,mode):
    hist=[]
    class Probe(f.Base):
        trace_motion=True
        def hostile(self,e):
            if e["name"]=="挟潮・来" and self.t>=97:
                hist.append((self.t,e['id'],e['pos'],e['hp'],e['next'],e['block'],e['stun'],e['bind'],e['para'],e['radius'],e.get('stone_slows')))
            super().hostile(e)
    clock={i:t for t,i,_ in recording(panel,f"G3A0{k}")}
    obs=next(x for x in json.loads(Path("g28/ranged/measure.json").read_text("utf8")) if x["label"]=="Writer" and x["run"]==k)
    t=clock[obs["start"]]
    b=configure(Probe,mode)(f.build(k),False)
    r=b.run({3:113.55,4:113.55,5:117.99}[k],[],30)
    return hist,r,t,clock[obs["end"]],obs
if __name__=='__main__':
    for k in [3,4,5]:
        hist,r,t,end,obs=trace(k,'direct-capture')
        print(k,t,end,obs)
        print([x for x in hist if abs(x[0]-t)<.017])
        print([x for x in r['log'] if x['event']=='writer' and x['t']>98][-6:])
