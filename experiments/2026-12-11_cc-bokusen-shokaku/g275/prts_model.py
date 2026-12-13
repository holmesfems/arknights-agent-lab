"""Post-seal P. Only explicit deltas from C+; retain air residual unless disabled."""
import inscription
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
spec=spec_from_file_location('prts_engine',Path(__file__).with_name('battle.py'))
engine=module_from_spec(spec)
spec.loader.exec_module(engine)
engine.dist=inscription.tile_distance
engine.MODEL.update(base_transfer=False,dive_radius=.71)
class PrintedStage(inscription.engine.Stage):
    def __init__(self,options=None):
        # reserve disables the retry on an unchanged tile and permits detours.
        super().__init__(dict(dict(swim_rule='reachable',fish_contention='reserve',
                                   adjacent_vacancy=False),**(options or {})))
    def move(self,e,t,dt,factor):
        written=e.get('_written')
        result=super().move(e,t,dt,factor)
        if not written and e.get('_written'):
            e.pop('swing',None)
        return result
engine.Stage=PrintedStage
def __getattr__(name):
    return getattr(engine,name)
simulate,Battle,load=engine.simulate,engine.Battle,engine.load
if __name__=='__main__':raise SystemExit(engine.main())
