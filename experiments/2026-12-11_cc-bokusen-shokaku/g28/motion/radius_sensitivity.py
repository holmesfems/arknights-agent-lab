"""Offline only. Model overlap with the estimated enemy disk."""
import sys
sys.path.insert(0,'g28/motion')
import modes,benchmark,prefix,json
from pathlib import Path
base=modes.configure
def setup(cls,m):
    base(cls,m)
    if m=='direct-orb':
        init=cls.__init__
        def overlap(self,p,*args,**kw):
            init(self,p,*args,**kw)
            if "cage_radius" not in p.get("model",{}):
                self.cfg["cage_radius"]+=self.cfg["reach"]
        cls.__init__=overlap
    return cls
if __name__=='__main__':
    modes.configure=setup
    prefix.configure=setup
    run={'prefix':prefix.audit,'benchmark':benchmark.run}[sys.argv[1]]
    Path(sys.argv[2]).write_text(json.dumps(run("direct-orb"),ensure_ascii=False),'utf8')
