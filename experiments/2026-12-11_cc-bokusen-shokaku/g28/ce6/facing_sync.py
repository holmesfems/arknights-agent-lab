"""Check clock transfer without using the simulation to align images."""
from late_sync import motion,compare,audit
from facing_audit import SNAPSHOT
from pathlib import Path
import sys,csv

def verify(out,p1,p2,p3,p4):
    roi=(550,200,1500,620)
    with (out/'clock.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['reference','game_F','step','origin4','residual_images'])
        for path,reference,offset,base,step,starts in [
                (p2,2,891,917,1,[810,1350,1870,2590,3120]),
                (p1,1,480,-2424,2,[3410,3700,4240,4380,4490,4820])]:
            for t in starts:
                x=motion(path,offset+t*step,60,roi)
                y=motion(p4,base+t*step-5,70,roi)
                shift,_=compare(x,y)
                w.writerow([reference,t,step,base,shift])
                if shift:raise ValueError((reference,t,shift))
    audit(out,[p1,p3,p4],SNAPSHOT)
if __name__=='__main__':verify(*map(Path,sys.argv[1:]))

