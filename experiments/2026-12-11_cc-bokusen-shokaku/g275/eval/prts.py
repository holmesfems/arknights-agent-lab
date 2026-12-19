"""Open-label P assessment. Reuse the plus input corrections, isolate all output."""
import plus
from plus import ev, HERE, PANELS, digest, paired, intersection, film, title, row, frac, show, metrics
import prts_model as prts
import sys

def assess():
    plus.inscription=prts
    save=ev.save
    start=digest(HERE.parent/'prts_model.py')
    def save_p(name,r):
        assert name.startswith('plus_')
        assert start==digest(HERE.parent/'prts_model.py')
        r.update(engine='P',prts_sha256=start)
        save('P_'+name[5:],r)
    ev.save=save_p
    try:
        plus.assess()
    finally:
        ev.save=save

if __name__=='__main__' and '--report' not in sys.argv:
    assess()
