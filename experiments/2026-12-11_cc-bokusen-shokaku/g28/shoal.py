"""Goal 2.8 CLI and single engine import."""
import battle as engine
from battle import Battle, load, simulate, Stage
Shoal=Stage

def __getattr__(name):
    return getattr(engine,name)
if __name__=='__main__':
    raise SystemExit(engine.main())
