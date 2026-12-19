"""Test ongoing hostile cooldown rescaling in a standalone process."""
from viewer import f,json,sys,Path
import benchmark

class Dynamic(f.Base):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.cfg=dict(self.cfg,dynamic_speed=True)

if __name__=="__main__":
    f.Base=f.shoal.Battle=f.shoal.engine.Battle=Dynamic
    Path(sys.argv[1]).write_text(json.dumps(benchmark.run("direct-retry"),ensure_ascii=False),"utf8")
