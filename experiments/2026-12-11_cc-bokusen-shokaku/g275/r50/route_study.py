"""After the player's second Fortune experiment. Reuse only Q's movement policy."""
from model import battle,ROOT
from study import assess,batch
from g275.detectors import detectors
import sys
sys.path.append(str(ROOT/'g275'))
from shoal import Shoal
class Routes(detectors(battle.Stage)):
    _hop=Shoal._hop
    max_cost=1999
    emergency=False
    def __init__(self,options=None):
        super().__init__(options)
        self.cfg.update(fish_contention='reserve',dive_radius=.71)
        self.choices=[]
battle.Stage=Routes
if __name__=='__main__':
    print(assess('C',27597,detail='Q_collapse',surface=False)['leak'])
    batch([(tag,'C',seeds,dict(surface=False,**opts)) for tag,seeds,opts in [
        ('common',range(2000,2256),{}),('fresh',range(27500,27628),{}),
        ('hz5',range(27500,27516),dict(hz=5)),('hz20',range(27500,27516),dict(hz=20)),
        ('jitter',range(27500,27516),dict(radius=.1))]],'routes')
