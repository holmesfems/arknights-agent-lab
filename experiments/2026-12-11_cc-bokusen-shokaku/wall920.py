"""JP 920 12 ops incl borrowed Trag S2. Calibrate on MuMu, not a clear."""
from cat920 import *
COST[TRAG]=28
def wall():
    p=start()
    p['model']={'trago_potential':6}
    p['events']=[
        dep(0,CLOSURE,2,2),dev(0,'Center',4,2),skill(.2,CLOSURE,2),dep(.45,M,3,3,'up'),
        dep(1.1,INES,7,4),skill(1.25,INES,2),skill(1.6,M,1),
        dep(5,ASH,3,0),skill(5.15,ASH),dep(5.5,BAG,4,3),ret(5.7,BAG),
        dep(8.65,TRAG,5,2,'left'),dev(11.6,'Knife',0,4),
        ret(19,M),dev(19.15,'Highland',4,3)]
    return p
if __name__=='__main__':show(trial(wall()))
