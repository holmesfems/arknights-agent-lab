"""C+ after two supplemental images. Keep the sealed C import intact."""
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
from detectors import detectors
spec=spec_from_file_location('inscribed_engine',Path(__file__).with_name('battle.py'))
engine=module_from_spec(spec)
spec.loader.exec_module(engine)
engine.Stage=detectors(engine.Stage)
# Decimal tile offsets such as 4.2-4 must stay on the closed 0.2 boundary.
from math import dist as _dist
def tile_distance(a,b):
    d=_dist(a,b)
    return .2 if abs(d-.2)<1e-12 else d
engine.dist=tile_distance
def __getattr__(name):
    return getattr(engine,name)
simulate, Battle, load = engine.simulate,engine.Battle,engine.load
if __name__=='__main__':
    raise SystemExit(engine.main())

